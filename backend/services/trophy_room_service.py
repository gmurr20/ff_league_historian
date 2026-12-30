"""backend/services/trophy_room_service.py - Yearly Trophy Room & League Accolades Service.

Purpose:
    Computes fun, transparent, season-level Trophy Room superlatives and awards using
    a consistent weighting model aligned with the 3-Pillar Trade Model (without modifying
    trade evaluation logic):
      - Starter points: 1.0x
      - Playoff starter bonus (WINNERS_BRACKET): +0.5x (1.5x total)
      - Bench points: 0.30x (where bench depth applies)

    Accolades computed per season:
      1. Lamar Jackson MVP (most weekly bounties won)
      2. Best Waiver Pickup (starter points + playoff bonus)
      3. Least Active Manager (weighted trades, waivers, FA adds, and FAAB left)
      4. Biggest Fleece (worst trade grade gap, tie-broken by total points involved)
      5. Positional MVPs (Best QB, RB, WR, TE, D/ST, K with playoff bonus)
      6. Worst Manager Week (lowest starter % vs optimal lineup, with full lineup breakdown)
      7. Best Bench Warmer (most bench points scored)
      8. Best Keeper (top keeper by starter & total points + playoff bonus)
      9. Biggest Upset (largest pre-game projection deficit won by the underdog)
"""

from __future__ import annotations

import re
from collections import defaultdict
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from backend.models.draft import DraftPick
from backend.models.earnings import EarningsLedger
from backend.models.lineup import WeeklyLineup
from backend.models.manager import Manager
from backend.models.matchup import Matchup
from backend.models.player import Player
from backend.models.season import Season
from backend.models.team import Team
from backend.models.trade import Trade
from backend.models.transaction import Transaction, TransactionItem
from backend.services.trades_service import get_trades_trends

STARTER_WEIGHT = 1.0
BENCH_WEIGHT = 0.30
PLAYOFF_BONUS_RATE = 0.50  # +50% on WINNERS_BRACKET starter points (1.5x total)

POSITIONAL_ORDER = ("QB", "RB", "WR", "TE", "D/ST", "K")

SLOT_SORT_ORDER: dict[str, int] = {
    "QB": 0,
    "RB": 1,
    "WR": 2,
    "TE": 3,
    "FLEX": 4,
    "OP": 5,
    "D/ST": 6,
    "DST": 6,
    "K": 7,
    "BE": 8,
    "IR": 9,
}

GRADE_RANK_MAP: dict[str, int] = {
    "A+": 13,
    "A": 12,
    "A-": 11,
    "B+": 10,
    "B": 9,
    "B-": 8,
    "C+": 7,
    "C": 6,
    "C-": 5,
    "D+": 4,
    "D": 3,
    "D-": 2,
    "F": 1,
    "INC": 0,
}


def _norm_pos(pos: str | None) -> str:
    cleaned = (pos or "").strip().upper()
    if cleaned in ("DST", "DEF", "D/ST"):
        return "D/ST"
    return cleaned or "FLEX"


def _get_slot_count(slots: dict[str, Any], *keys: Any, default: int = 0) -> int:
    for key in keys:
        if key in slots:
            try:
                return int(slots[key])
            except (TypeError, ValueError):
                pass
        str_key = str(key)
        if str_key in slots:
            try:
                return int(slots[str_key])
            except (TypeError, ValueError):
                pass
    return default


def _compute_optimal_lineup(
    lineup_entries: list[WeeklyLineup],
    roster_slots: dict[str, Any] | None,
    player_map: dict[int, Player],
) -> tuple[float, set[int]]:
    """Compute optimal lineup score and exact set of optimal starter player_ids."""
    slots = roster_slots or {}
    qb_count = _get_slot_count(slots, "QB", 0, default=1)
    rb_count = _get_slot_count(slots, "RB", 2, default=2)
    wr_count = _get_slot_count(slots, "WR", 4, default=2)
    te_count = _get_slot_count(slots, "TE", 6, default=1)
    flex_count = _get_slot_count(slots, "FLEX", 23, default=1)
    dst_count = _get_slot_count(slots, "D/ST", "DST", 16, default=1)
    k_count = _get_slot_count(slots, "K", 17, default=1)
    superflex_count = _get_slot_count(slots, "OP", "SUPERFLEX", 7, default=0)

    actual_starter_pts = Decimal("0.00")
    actual_starter_ids: set[int] = set()
    candidates: list[dict[str, Any]] = []

    for wl in lineup_entries:
        pts = Decimal(str(wl.actual_points or 0.0))
        if wl.is_starter:
            actual_starter_pts += pts
            actual_starter_ids.add(wl.player_id)
        if wl.slot_position != "IR":
            player = player_map.get(wl.player_id)
            pos = _norm_pos(player.default_position if player else wl.slot_position)
            candidates.append(
                {
                    "player_id": wl.player_id,
                    "position": pos,
                    "actual_points": pts,
                    "is_starter": bool(wl.is_starter),
                }
            )

    def _sort_key(c: dict[str, Any]) -> tuple[Decimal, int, int]:
        return (c["actual_points"], 1 if c["is_starter"] else 0, -c["player_id"])

    qbs = sorted([c for c in candidates if c["position"] == "QB"], key=_sort_key, reverse=True)
    rbs = sorted([c for c in candidates if c["position"] == "RB"], key=_sort_key, reverse=True)
    wrs = sorted([c for c in candidates if c["position"] == "WR"], key=_sort_key, reverse=True)
    tes = sorted([c for c in candidates if c["position"] == "TE"], key=_sort_key, reverse=True)
    dsts = sorted([c for c in candidates if c["position"] == "D/ST"], key=_sort_key, reverse=True)
    ks = sorted([c for c in candidates if c["position"] == "K"], key=_sort_key, reverse=True)

    selected: list[dict[str, Any]] = []
    selected.extend(qbs[:qb_count])
    selected.extend(rbs[:rb_count])
    selected.extend(wrs[:wr_count])
    selected.extend(tes[:te_count])
    selected.extend(dsts[:dst_count])
    selected.extend(ks[:k_count])

    remaining_flex = rbs[rb_count:] + wrs[wr_count:] + tes[te_count:]
    remaining_flex.sort(key=_sort_key, reverse=True)
    selected.extend(remaining_flex[:flex_count])

    if superflex_count > 0:
        remaining_sf = qbs[qb_count:] + remaining_flex[flex_count:]
        remaining_sf.sort(key=_sort_key, reverse=True)
        selected.extend(remaining_sf[:superflex_count])

    optimal_calc = sum((c["actual_points"] for c in selected), Decimal("0.00"))
    if optimal_calc < actual_starter_pts:
        return round(float(actual_starter_pts), 2), actual_starter_ids

    return round(float(optimal_calc), 2), {int(c["player_id"]) for c in selected}


def _dedupe_player_lineups_by_week(rows: list[WeeklyLineup]) -> list[WeeklyLineup]:
    """Deduplicate a player's weekly lineup rows so mid-week trades never double-count."""
    by_wk: dict[int, WeeklyLineup] = {}
    for wl in rows:
        if wl.week < 1:
            continue
        prev = by_wk.get(wl.week)
        if prev is None:
            by_wk[wl.week] = wl
        else:
            curr_k = (
                1 if wl.is_starter else 0,
                float(wl.actual_points or 0.0),
                float(wl.projected_points or 0.0),
                wl.id or 0,
            )
            prev_k = (
                1 if prev.is_starter else 0,
                float(prev.actual_points or 0.0),
                float(prev.projected_points or 0.0),
                prev.id or 0,
            )
            if curr_k > prev_k:
                by_wk[wl.week] = wl
    return [by_wk[w] for w in sorted(by_wk.keys())]


def _extract_points_from_desc(desc: str | None) -> float:
    if not desc:
        return 0.0
    m = re.search(r"\(([\d\.]+)\s*pts\)", desc)
    return float(m.group(1)) if m else 0.0


def _team_logo(team: Team | None, mgr_map: dict[int, Manager]) -> str | None:
    if not team:
        return None
    if team.logo_url:
        return team.logo_url
    mgr = mgr_map.get(team.manager_id)
    return mgr.avatar_url if mgr else None


def _compute_lamar_jackson_mvp(
    season: Season,
    teams: list[Team],
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    matchups: list[Matchup],
    earnings: list[EarningsLedger],
) -> dict[str, Any] | None:
    """Crown the Lamar Jackson MVP: manager who collected the most weekly bounties."""
    if not teams:
        return None

    # Regular season points leader for badge callout
    max_pf = max((float(t.points_for or 0.0) for t in teams), default=0.0)
    points_leader_team_ids: set[int] = {
        e.team_id for e in earnings if e.entry_type == "REGULAR_SEASON_MOST_POINTS"
    }
    if not points_leader_team_ids and max_pf > 0:
        points_leader_team_ids = {
            t.id for t in teams if round(float(t.points_for or 0.0), 2) == round(max_pf, 2)
        }

    bounty_entries = [
        e
        for e in earnings
        if e.entry_type in ("WEEKLY_HIGH_SCORE", "WEEKLY_HIGH_SCORE_LOSS") and e.week is not None
    ]

    receipts_by_team: dict[int, list[dict[str, Any]]] = defaultdict(list)

    if bounty_entries:
        for e in bounty_entries:
            pts = _extract_points_from_desc(e.description)
            receipts_by_team[e.team_id].append(
                {
                    "week": int(e.week or 0),
                    "entry_type": e.entry_type,
                    "points": round(pts, 2),
                    "amount": round(float(e.amount or 0.0), 2),
                }
            )
    else:
        # Fallback: compute weekly high score & high-score loss directly from regular matchups
        reg_by_week: dict[int, list[Matchup]] = defaultdict(list)
        for m in matchups:
            if m.matchup_type == "REGULAR" and m.is_completed and m.away_team_id is not None:
                reg_by_week[m.week].append(m)

        hs_amt = float(season.weekly_high_score_payout or 10.0)
        hl_amt = float(season.weekly_high_score_loss_payout or 10.0)

        for wk, wk_matches in sorted(reg_by_week.items()):
            all_scores: list[tuple[int, float]] = []
            loser_scores: list[tuple[int, float]] = []
            for m in wk_matches:
                h_pts = float(m.home_score or 0.0)
                a_pts = float(m.away_score or 0.0)
                all_scores.append((m.home_team_id, h_pts))
                if m.away_team_id is not None:
                    all_scores.append((m.away_team_id, a_pts))
                    if not m.is_tie:
                        if h_pts < a_pts:
                            loser_scores.append((m.home_team_id, h_pts))
                        elif a_pts < h_pts:
                            loser_scores.append((m.away_team_id, a_pts))

            if all_scores:
                top_score = max(s for _, s in all_scores)
                if top_score > 0:
                    winners = [tid for tid, s in all_scores if s == top_score]
                    for tid in winners:
                        receipts_by_team[tid].append(
                            {
                                "week": wk,
                                "entry_type": "WEEKLY_HIGH_SCORE",
                                "points": round(top_score, 2),
                                "amount": round(hs_amt / len(winners), 2),
                            }
                        )
            if loser_scores:
                top_loser = max(s for _, s in loser_scores)
                if top_loser > 0:
                    losers = [tid for tid, s in loser_scores if s == top_loser]
                    for tid in losers:
                        receipts_by_team[tid].append(
                            {
                                "week": wk,
                                "entry_type": "WEEKLY_HIGH_SCORE_LOSS",
                                "points": round(top_loser, 2),
                                "amount": round(hl_amt / len(losers), 2),
                            }
                        )

    if not receipts_by_team:
        return None

    candidates: list[dict[str, Any]] = []
    for tid, receipts in receipts_by_team.items():
        team = team_map.get(tid)
        if not team:
            continue
        mgr = mgr_map.get(team.manager_id)
        hs_count = sum(1 for r in receipts if r["entry_type"] == "WEEKLY_HIGH_SCORE")
        hl_count = sum(1 for r in receipts if r["entry_type"] == "WEEKLY_HIGH_SCORE_LOSS")
        total_bounties = len(receipts)
        total_cash = round(sum(r["amount"] for r in receipts), 2)
        receipts_sorted = sorted(receipts, key=lambda r: (r["week"], r["entry_type"]))

        candidates.append(
            {
                "manager_id": team.manager_id,
                "manager_name": mgr.display_name if mgr else team.team_name,
                "team_id": team.id,
                "team_name": team.team_name,
                "logo_url": _team_logo(team, mgr_map),
                "total_bounties": total_bounties,
                "high_score_bounties": hs_count,
                "high_score_loss_bounties": hl_count,
                "total_bounty_cash": total_cash,
                "points_for": round(float(team.points_for or 0.0), 2),
                "is_regular_season_points_leader": team.id in points_leader_team_ids,
                "bounty_receipts": receipts_sorted,
            }
        )

    if not candidates:
        return None

    candidates.sort(
        key=lambda c: (
            -c["total_bounties"],
            -c["high_score_bounties"],
            -c["total_bounty_cash"],
            -c["points_for"],
            c["team_id"],
        )
    )
    return candidates[0]


def _compute_best_waiver_pickup(
    season: Season,
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    lineups: list[WeeklyLineup],
    transactions: list[Transaction],
    tx_items_by_tx: dict[int, list[TransactionItem]],
    playoff_team_weeks: set[tuple[int, int]],
    draft_picks: list[DraftPick],
) -> dict[str, Any] | None:
    """Identify best waiver/free-agent pickup by starter points + playoff bonus."""
    # Map (team_id, player_id) -> earliest acquisition metadata
    acquisitions: dict[tuple[int, int], dict[str, Any]] = {}

    for tx in transactions:
        if tx.status != "EXECUTED" or tx.transaction_type not in ("WAIVER", "FREE_AGENT"):
            continue
        claim_week = int(tx.week or tx.scoring_period or 1)
        if claim_week < 1:
            claim_week = 1
        for item in tx_items_by_tx.get(tx.id, []):
            if item.item_type != "ADD":
                continue
            target_tid = item.to_team_id or tx.team_id
            if not target_tid or target_tid not in team_map:
                continue
            key = (target_tid, item.player_id)
            prev = acquisitions.get(key)
            if prev is None or claim_week < prev["week"]:
                acquisitions[key] = {
                    "week": claim_week,
                    "type": tx.transaction_type,
                    "bid_amount": int(tx.bid_amount or 0),
                }

    # Fallback: check WeeklyLineup.acquisition_type == ADD/WAIVER/FREE_AGENT or undrafted players
    if not acquisitions:
        drafted_player_ids = {dp.player_id for dp in draft_picks}
        for wl in sorted(lineups, key=lambda r: (r.week, r.id or 0)):
            if wl.week < 1 or wl.team_id not in team_map:
                continue
            acq = (wl.acquisition_type or "").upper()
            is_add = acq in ("ADD", "WAIVER", "FREE_AGENT", "FREEAGENT")
            is_undrafted = bool(drafted_player_ids) and wl.player_id not in drafted_player_ids
            if is_add or is_undrafted:
                key = (wl.team_id, wl.player_id)
                if key not in acquisitions:
                    acquisitions[key] = {
                        "week": wl.week,
                        "type": "WAIVER" if acq == "WAIVER" else "FREE_AGENT",
                        "bid_amount": 0,
                    }

    if not acquisitions:
        return None

    # Index lineups by (team_id, player_id)
    by_team_player: dict[tuple[int, int], list[WeeklyLineup]] = defaultdict(list)
    for wl in lineups:
        if wl.week >= 1:
            by_team_player[(wl.team_id, wl.player_id)].append(wl)

    best: dict[str, Any] | None = None
    best_sort_key: tuple[float, float, float, int] | None = None

    for (tid, pid), acq in acquisitions.items():
        claim_wk = acq["week"]
        rows = [wl for wl in by_team_player.get((tid, pid), []) if wl.week >= claim_wk]
        if not rows:
            continue

        starter_pts = 0.0
        playoff_starter_pts = 0.0
        bench_pts = 0.0
        weeks_started = 0

        for wl in rows:
            pts = float(wl.actual_points or 0.0)
            if wl.is_starter:
                starter_pts += pts
                weeks_started += 1
                if (wl.week, tid) in playoff_team_weeks:
                    playoff_starter_pts += pts
            else:
                bench_pts += pts

        if starter_pts <= 0.0:
            continue

        playoff_bonus = round(playoff_starter_pts * PLAYOFF_BONUS_RATE, 2)
        weighted_score = round(starter_pts + playoff_bonus, 2)

        sort_key = (weighted_score, playoff_starter_pts, starter_pts, weeks_started)
        if best_sort_key is None or sort_key > best_sort_key:
            team = team_map[tid]
            mgr = mgr_map.get(team.manager_id)
            player = player_map.get(pid)
            best_sort_key = sort_key
            best = {
                "player_id": pid,
                "full_name": player.full_name if player else f"Player {pid}",
                "default_position": _norm_pos(player.default_position if player else None),
                "pro_team": player.pro_team if player else "FA",
                "headshot_url": player.headshot_url if player else None,
                "team_id": team.id,
                "team_name": team.team_name,
                "manager_id": team.manager_id,
                "manager_name": mgr.display_name if mgr else team.team_name,
                "team_logo_url": _team_logo(team, mgr_map),
                "acquisition_type": acq["type"],
                "acquisition_week": claim_wk,
                "faab_spent": acq["bid_amount"],
                "starter_points": round(starter_pts, 2),
                "playoff_starter_points": round(playoff_starter_pts, 2),
                "playoff_bonus_points": playoff_bonus,
                "bench_points": round(bench_pts, 2),
                "weighted_score": weighted_score,
                "weeks_started": weeks_started,
                "ppg_started": round(starter_pts / weeks_started, 2) if weeks_started > 0 else 0.0,
            }

    return best


def _compute_least_active_manager(
    season: Season,
    teams: list[Team],
    mgr_map: dict[int, Manager],
    transactions: list[Transaction],
    trades: list[Trade],
) -> dict[str, Any] | None:
    """Identify the least active manager using a simple weighted activity score.

    Formula:
      Activity Score = (Trades * 5) + (Waiver Claims * 2) + (FA Adds * 1)
                       + ((FAAB Spent / FAAB Budget) * 10)
    """
    if not teams:
        return None

    faab_budget = max(int(season.faab_budget or 100), 1)
    has_tx_rows = any(
        tx.status == "EXECUTED" and tx.transaction_type in ("WAIVER", "FREE_AGENT")
        for tx in transactions
    )

    trades_by_team: dict[int, int] = defaultdict(int)
    for tr in trades:
        if tr.proposing_team_id:
            trades_by_team[tr.proposing_team_id] += 1
        if tr.accepting_team_id:
            trades_by_team[tr.accepting_team_id] += 1

    waivers_by_team: dict[int, int] = defaultdict(int)
    fa_by_team: dict[int, int] = defaultdict(int)
    for tx in transactions:
        if tx.status != "EXECUTED" or not tx.team_id:
            continue
        if tx.transaction_type == "WAIVER":
            waivers_by_team[tx.team_id] += 1
        elif tx.transaction_type == "FREE_AGENT":
            fa_by_team[tx.team_id] += 1

    scored_teams: list[dict[str, Any]] = []
    for team in teams:
        mgr = mgr_map.get(team.manager_id)
        if trades:
            t_count = trades_by_team.get(team.id, 0)
        else:
            t_count = max(int(team.trades or 0), 0)

        if has_tx_rows:
            w_count = waivers_by_team.get(team.id, 0)
            fa_count = fa_by_team.get(team.id, 0)
        else:
            # Fallback to ESPN franchise summary counters on legacy seasons
            w_count = 0
            fa_count = max(int(team.acquisitions or 0), 0)

        faab_rem = max(0, min(faab_budget, int(team.faab_remaining or 0)))
        faab_spent = max(0, faab_budget - faab_rem)
        faab_score = (faab_spent / faab_budget) * 10.0

        activity_score = round((t_count * 5.0) + (w_count * 2.0) + (fa_count * 1.0) + faab_score, 1)

        scored_teams.append(
            {
                "manager_id": team.manager_id,
                "manager_name": mgr.display_name if mgr else team.team_name,
                "team_id": team.id,
                "team_name": team.team_name,
                "logo_url": _team_logo(team, mgr_map),
                "trades_count": t_count,
                "waiver_pickups": w_count,
                "free_agent_pickups": fa_count,
                "total_moves": t_count + w_count + fa_count,
                "faab_budget": faab_budget,
                "faab_spent": faab_spent,
                "faab_remaining": faab_rem,
                "activity_score": activity_score,
                "_pf": float(team.points_for or 0.0),
            }
        )

    avg_score = round(
        sum(s["activity_score"] for s in scored_teams) / len(scored_teams), 1
    )

    scored_teams.sort(
        key=lambda s: (
            s["activity_score"],
            s["trades_count"],
            -s["faab_remaining"],
            s["total_moves"],
            s["_pf"],
            s["team_id"],
        )
    )
    winner = dict(scored_teams[0])
    winner.pop("_pf", None)
    winner["league_avg_activity_score"] = avg_score
    winner["formula_note"] = "5×Trade + 2×Waiver + 1×FA + (FAAB Spent % × 10)"
    return winner


def _compute_biggest_fleece(
    session: Session,
    season_year: int,
) -> dict[str, Any] | None:
    """Identify the biggest trade fleece of the season using existing trade grades.

    Selection rule:
      1. Largest letter-grade gap (e.g. A+ vs F beats A+ vs D beats A vs C)
      2. Tie-breaker: Trade involving MORE total points (starter points across both sides,
         then total trade score volume, then score differential).
    """
    try:
        trades_data = get_trades_trends(session, season_filter=season_year)
    except Exception:
        return None

    season_trades = trades_data.get("trades") or []
    if not season_trades:
        return None

    candidates: list[tuple[tuple[int, float, float, float], dict[str, Any]]] = []

    for tr in season_trades:
        if tr.get("is_projected"):
            continue
        sides = tr.get("sides") or []
        if len(sides) < 2:
            continue

        s0, s1 = sides[0], sides[1]
        g0 = str(s0.get("grade") or "")
        g1 = str(s1.get("grade") or "")
        if g0.upper() == "INC" or g1.upper() == "INC":
            continue

        r0 = GRADE_RANK_MAP.get(g0.upper(), 0)
        r1 = GRADE_RANK_MAP.get(g1.upper(), 0)
        sc0 = float(s0.get("total_trade_score") or 0.0)
        sc1 = float(s1.get("total_trade_score") or 0.0)

        if sc0 > sc1 or (sc0 == sc1 and r0 >= r1):
            win_s, lose_s = s0, s1
            win_r, lose_r = r0, r1
        else:
            win_s, lose_s = s1, s0
            win_r, lose_r = r1, r0

        score_diff = round(
            abs(float(win_s.get("total_trade_score") or 0.0) - float(lose_s.get("total_trade_score") or 0.0)),
            2,
        )
        if score_diff < 1.0:
            continue

        grade_gap = max(0, win_r - lose_r)
        win_starter = float(win_s.get("total_starter_points_gained") or 0.0)
        lose_starter = float(lose_s.get("total_starter_points_gained") or 0.0)
        total_pts_involved = round(win_starter + lose_starter, 2)
        total_score_vol = round(
            float(win_s.get("total_trade_score") or 0.0) + float(lose_s.get("total_trade_score") or 0.0),
            2,
        )
        point_diff = round(abs(win_starter - lose_starter), 2)

        def _fmt_assets(side: dict[str, Any]) -> list[dict[str, Any]]:
            formatted: list[dict[str, Any]] = []
            for a in side.get("assets_received") or []:
                formatted.append(
                    {
                        "player_id": int(a.get("player_id") or 0),
                        "full_name": str(a.get("full_name") or "Asset"),
                        "default_position": _norm_pos(a.get("default_position")),
                        "headshot_url": a.get("headshot_url"),
                        "asset_type": str(a.get("asset_type") or "PLAYER"),
                        "starter_points": round(float(a.get("post_trade_starter_points") or 0.0), 2),
                        "trade_score": round(float(a.get("trade_score") or 0.0), 2),
                    }
                )
            return formatted

        fleece_obj = {
            "trade_id": int(tr.get("trade_id") or 0),
            "week": tr.get("week"),
            "winner_team_id": int(win_s.get("team_id") or 0),
            "winner_team_name": str(win_s.get("team_name") or ""),
            "winner_manager_id": int(win_s.get("manager_id") or 0),
            "winner_manager_name": str(win_s.get("manager_name") or ""),
            "winner_logo_url": win_s.get("logo_url"),
            "winner_grade": str(win_s.get("grade") or "A"),
            "winner_score": round(float(win_s.get("total_trade_score") or 0.0), 2),
            "winner_starter_points": round(win_starter, 2),
            "winner_assets": _fmt_assets(win_s),
            "loser_team_id": int(lose_s.get("team_id") or 0),
            "loser_team_name": str(lose_s.get("team_name") or ""),
            "loser_manager_id": int(lose_s.get("manager_id") or 0),
            "loser_manager_name": str(lose_s.get("manager_name") or ""),
            "loser_logo_url": lose_s.get("logo_url"),
            "loser_grade": str(lose_s.get("grade") or "D"),
            "loser_score": round(float(lose_s.get("total_trade_score") or 0.0), 2),
            "loser_starter_points": round(lose_starter, 2),
            "loser_assets": _fmt_assets(lose_s),
            "score_differential": score_diff,
            "point_differential": point_diff,
            "total_points_involved": total_pts_involved,
            "verdict_label": str(tr.get("verdict_label") or "Lopsided Deal"),
        }

        rank_key = (grade_gap, total_pts_involved, total_score_vol, score_diff)
        candidates.append((rank_key, fleece_obj))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


def _compute_positional_mvps(
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    lineups: list[WeeklyLineup],
    playoff_team_weeks: set[tuple[int, int]],
) -> list[dict[str, Any]]:
    """Compute All-League First Team Positional MVPs (QB, RB, WR, TE, D/ST, K).

    Consistent weighting:
      weighted_score = starter_points * 1.0
                     + playoff_starter_points * 0.50 (total 1.5x in WINNERS_BRACKET)
                     + bench_points * 0.30
    """
    rows_by_player: dict[int, list[WeeklyLineup]] = defaultdict(list)
    for wl in lineups:
        if wl.week >= 1:
            rows_by_player[wl.player_id].append(wl)

    best_by_pos: dict[str, tuple[tuple[float, float, float], dict[str, Any]]] = {}

    for pid, raw_rows in rows_by_player.items():
        player = player_map.get(pid)
        if not player:
            continue
        pos = _norm_pos(player.default_position)
        if pos not in POSITIONAL_ORDER:
            continue

        deduped = _dedupe_player_lineups_by_week(raw_rows)
        if not deduped:
            continue

        total_pts = 0.0
        starter_pts = 0.0
        playoff_starter_pts = 0.0
        bench_pts = 0.0
        weeks_started = 0
        games_played = 0
        team_start_pts: dict[int, float] = defaultdict(float)
        team_weeks: dict[int, int] = defaultdict(int)

        for wl in deduped:
            pts = float(wl.actual_points or 0.0)
            total_pts += pts
            if pts != 0.0 or wl.is_starter:
                games_played += 1
            team_weeks[wl.team_id] += 1
            if wl.is_starter:
                starter_pts += pts
                weeks_started += 1
                team_start_pts[wl.team_id] += pts
                if (wl.week, wl.team_id) in playoff_team_weeks:
                    playoff_starter_pts += pts
            else:
                bench_pts += pts

        if total_pts <= 0.0:
            continue

        playoff_bonus = round(playoff_starter_pts * PLAYOFF_BONUS_RATE, 2)
        weighted_score = round(
            (starter_pts * STARTER_WEIGHT) + playoff_bonus + (bench_pts * BENCH_WEIGHT),
            2,
        )

        # Resolve primary owner (most starter points, fallback most weeks rostered)
        primary_tid: int | None = None
        if team_start_pts:
            primary_tid = max(team_start_pts.items(), key=lambda kv: (kv[1], team_weeks[kv[0]]))[0]
        elif team_weeks:
            primary_tid = max(team_weeks.items(), key=lambda kv: kv[1])[0]

        p_team = team_map.get(primary_tid) if primary_tid else None
        p_mgr = mgr_map.get(p_team.manager_id) if p_team else None

        card = {
            "position": pos,
            "player_id": pid,
            "full_name": player.full_name,
            "pro_team": player.pro_team or "FA",
            "headshot_url": player.headshot_url,
            "primary_team_id": p_team.id if p_team else None,
            "primary_team_name": p_team.team_name if p_team else "Free Agent",
            "primary_manager_name": p_mgr.display_name if p_mgr else (p_team.team_name if p_team else ""),
            "primary_team_logo_url": _team_logo(p_team, mgr_map),
            "weighted_score": weighted_score,
            "total_points": round(total_pts, 2),
            "starter_points": round(starter_pts, 2),
            "playoff_starter_points": round(playoff_starter_pts, 2),
            "playoff_bonus_points": playoff_bonus,
            "bench_points": round(bench_pts, 2),
            "games_played": games_played,
            "weeks_started": weeks_started,
            "ppg": round(total_pts / games_played, 2) if games_played > 0 else 0.0,
        }

        rank_key = (weighted_score, total_pts, playoff_starter_pts)
        prev = best_by_pos.get(pos)
        if prev is None or rank_key > prev[0]:
            best_by_pos[pos] = (rank_key, card)

    return [best_by_pos[p][1] for p in POSITIONAL_ORDER if p in best_by_pos]


def _compute_worst_manager_week(
    season: Season,
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    matchups: list[Matchup],
    lineups: list[WeeklyLineup],
) -> dict[str, Any] | None:
    """Find the single worst lineup-efficiency week (lowest starter %) and return its full lineup."""
    lineups_by_week_team: dict[tuple[int, int], list[WeeklyLineup]] = defaultdict(list)
    for wl in lineups:
        if wl.week >= 1:
            lineups_by_week_team[(wl.week, wl.team_id)].append(wl)

    best_fumble: dict[str, Any] | None = None
    best_sort_key: tuple[float, float, int, int] | None = None

    for m in matchups:
        if (
            not m.is_completed
            or m.away_team_id is None
            or m.matchup_type not in ("REGULAR", "WINNERS_BRACKET")
        ):
            continue

        sides = [
            (m.home_team_id, m.away_team_id, float(m.home_score or 0.0), float(m.away_score or 0.0), m.home_optimal_score),
            (m.away_team_id, m.home_team_id, float(m.away_score or 0.0), float(m.home_score or 0.0), m.away_optimal_score),
        ]

        for tid, opp_tid, _m_score, opp_score, stored_opt in sides:
            team = team_map.get(tid)
            opp_team = team_map.get(opp_tid)
            if not team:
                continue

            entries = lineups_by_week_team.get((m.week, tid), [])
            starters_raw = [wl for wl in entries if wl.is_starter]
            bench_raw = [wl for wl in entries if not wl.is_starter]
            if not starters_raw or not bench_raw:
                continue

            actual_starter_sum = round(
                sum(float(wl.actual_points or 0.0) for wl in starters_raw), 2
            )
            calc_opt, opt_ids = _compute_optimal_lineup(entries, season.roster_slots, player_map)
            stored_opt_val = float(stored_opt) if stored_opt is not None else 0.0
            optimal_score = round(max(calc_opt, stored_opt_val, actual_starter_sum), 2)

            # Guard against empty/corrupted weeks with trivial optimal scores
            if optimal_score < 40.0:
                continue

            starter_pct = round(min(100.0, max(0.0, (actual_starter_sum / optimal_score) * 100.0)), 1)
            pts_left = round(max(0.0, optimal_score - actual_starter_sum), 2)
            did_lose = bool(m.winner_team_id == opp_tid)
            would_have_won = bool(did_lose and optimal_score > opp_score)

            # Lowest starter_pct wins; tie-break by most points left on bench, then whether they lost
            sort_key = (starter_pct, -pts_left, 0 if did_lose else 1, m.week)
            if best_sort_key is None or sort_key < best_sort_key:
                mgr = mgr_map.get(team.manager_id)

                def _fmt_player(
                    wl: WeeklyLineup, optimal_set: set[int]
                ) -> dict[str, Any]:
                    p = player_map.get(wl.player_id)
                    return {
                        "player_id": wl.player_id,
                        "full_name": p.full_name if p else f"Player {wl.player_id}",
                        "default_position": _norm_pos(p.default_position if p else wl.slot_position),
                        "pro_team": p.pro_team if p else "FA",
                        "headshot_url": p.headshot_url if p else None,
                        "slot_position": wl.slot_position,
                        "actual_points": round(float(wl.actual_points or 0.0), 2),
                        "projected_points": round(float(wl.projected_points or 0.0), 2),
                        "is_optimal": wl.player_id in optimal_set,
                    }

                formatted_starters = sorted(
                    [_fmt_player(wl, opt_ids) for wl in starters_raw],
                    key=lambda x: (SLOT_SORT_ORDER.get(x["slot_position"], 99), -x["actual_points"]),
                )
                formatted_bench = sorted(
                    [_fmt_player(wl, opt_ids) for wl in bench_raw],
                    key=lambda x: (-x["actual_points"], SLOT_SORT_ORDER.get(x["default_position"], 99)),
                )

                best_sort_key = sort_key
                best_fumble = {
                    "week": m.week,
                    "is_playoff": m.matchup_type == "WINNERS_BRACKET",
                    "team_id": team.id,
                    "team_name": team.team_name,
                    "manager_id": team.manager_id,
                    "manager_name": mgr.display_name if mgr else team.team_name,
                    "logo_url": _team_logo(team, mgr_map),
                    "actual_score": actual_starter_sum,
                    "optimal_score": optimal_score,
                    "starter_pct": starter_pct,
                    "points_left_on_bench": pts_left,
                    "opponent_team_name": opp_team.team_name if opp_team else "Opponent",
                    "opponent_score": round(opp_score, 2),
                    "did_lose": did_lose,
                    "would_have_won": would_have_won,
                    "starters": formatted_starters,
                    "bench": formatted_bench,
                }

    return best_fumble


def _compute_best_bench_warmer(
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    lineups: list[WeeklyLineup],
) -> dict[str, Any] | None:
    """Identify the player who accumulated the most bench points all season."""
    rows_by_player: dict[int, list[WeeklyLineup]] = defaultdict(list)
    for wl in lineups:
        if wl.week >= 1:
            rows_by_player[wl.player_id].append(wl)

    best: dict[str, Any] | None = None
    best_key: tuple[float, int, float] | None = None

    for pid, raw_rows in rows_by_player.items():
        deduped = _dedupe_player_lineups_by_week(raw_rows)
        bench_pts = 0.0
        starter_pts = 0.0
        bench_weeks = 0
        best_wk = 0
        best_wk_pts = -999.0
        bench_pts_by_team: dict[int, float] = defaultdict(float)

        for wl in deduped:
            pts = float(wl.actual_points or 0.0)
            if wl.is_starter:
                starter_pts += pts
            elif wl.slot_position != "IR":
                bench_pts += pts
                bench_weeks += 1
                bench_pts_by_team[wl.team_id] += pts
                if pts > best_wk_pts:
                    best_wk_pts = pts
                    best_wk = wl.week

        if bench_pts <= 0.0:
            continue

        key = (round(bench_pts, 2), bench_weeks, round(best_wk_pts, 2))
        if best_key is None or key > best_key:
            player = player_map.get(pid)
            primary_tid = (
                max(bench_pts_by_team.items(), key=lambda kv: kv[1])[0]
                if bench_pts_by_team
                else None
            )
            p_team = team_map.get(primary_tid) if primary_tid else None
            p_mgr = mgr_map.get(p_team.manager_id) if p_team else None

            best_key = key
            best = {
                "player_id": pid,
                "full_name": player.full_name if player else f"Player {pid}",
                "default_position": _norm_pos(player.default_position if player else None),
                "pro_team": player.pro_team if player else "FA",
                "headshot_url": player.headshot_url if player else None,
                "primary_team_id": p_team.id if p_team else None,
                "primary_team_name": p_team.team_name if p_team else "League Bench",
                "primary_manager_name": p_mgr.display_name if p_mgr else (p_team.team_name if p_team else ""),
                "primary_team_logo_url": _team_logo(p_team, mgr_map),
                "bench_points": round(bench_pts, 2),
                "starter_points": round(starter_pts, 2),
                "bench_weeks": bench_weeks,
                "best_bench_week": best_wk,
                "best_bench_week_points": round(max(0.0, best_wk_pts), 2),
            }

    return best


def _compute_best_keeper(
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    lineups: list[WeeklyLineup],
    draft_picks: list[DraftPick],
    playoff_team_weeks: set[tuple[int, int]],
) -> dict[str, Any] | None:
    """Identify the best keeper of the season by starter points, total points, and playoff bonus."""
    keepers = [dp for dp in draft_picks if dp.is_keeper]
    if not keepers:
        return None

    rows_by_player: dict[int, list[WeeklyLineup]] = defaultdict(list)
    for wl in lineups:
        if wl.week >= 1:
            rows_by_player[wl.player_id].append(wl)

    best: dict[str, Any] | None = None
    best_key: tuple[float, float, float, int] | None = None

    for dp in keepers:
        team = team_map.get(dp.team_id)
        if not team:
            continue
        deduped = _dedupe_player_lineups_by_week(rows_by_player.get(dp.player_id, []))
        if not deduped:
            continue

        total_pts = 0.0
        starter_pts = 0.0
        playoff_starter_pts = 0.0
        bench_pts = 0.0
        weeks_started = 0
        games_played = 0

        for wl in deduped:
            pts = float(wl.actual_points or 0.0)
            total_pts += pts
            if pts != 0.0 or wl.is_starter:
                games_played += 1
            if wl.is_starter:
                starter_pts += pts
                weeks_started += 1
                if (wl.week, wl.team_id) in playoff_team_weeks:
                    playoff_starter_pts += pts
            else:
                bench_pts += pts

        if total_pts <= 0.0:
            continue

        playoff_bonus = round(playoff_starter_pts * PLAYOFF_BONUS_RATE, 2)
        weighted_score = round(
            (starter_pts * STARTER_WEIGHT) + playoff_bonus + (bench_pts * BENCH_WEIGHT),
            2,
        )

        key = (weighted_score, round(starter_pts, 2), round(total_pts, 2), dp.round)
        if best_key is None or key > best_key:
            player = player_map.get(dp.player_id)
            mgr = mgr_map.get(team.manager_id)
            best_key = key
            best = {
                "player_id": dp.player_id,
                "full_name": player.full_name if player else f"Player {dp.player_id}",
                "default_position": _norm_pos(player.default_position if player else None),
                "pro_team": player.pro_team if player else "FA",
                "headshot_url": player.headshot_url if player else None,
                "team_id": team.id,
                "team_name": team.team_name,
                "manager_id": team.manager_id,
                "manager_name": mgr.display_name if mgr else team.team_name,
                "team_logo_url": _team_logo(team, mgr_map),
                "kept_round": dp.round,
                "kept_overall_pick": dp.overall_pick,
                "total_points": round(total_pts, 2),
                "starter_points": round(starter_pts, 2),
                "playoff_starter_points": round(playoff_starter_pts, 2),
                "playoff_bonus_points": playoff_bonus,
                "weighted_score": weighted_score,
                "weeks_started": weeks_started,
                "ppg": round(total_pts / games_played, 2) if games_played > 0 else 0.0,
            }

    return best


def _compute_biggest_upset(
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    matchups: list[Matchup],
    lineups: list[WeeklyLineup],
) -> dict[str, Any] | None:
    """Identify the biggest upset: largest pre-game projection deficit where the underdog won."""
    starter_proj_by_wk_team: dict[tuple[int, int], float] = defaultdict(float)
    starters_by_wk_team: dict[tuple[int, int], list[WeeklyLineup]] = defaultdict(list)

    for wl in lineups:
        if wl.week >= 1 and wl.is_starter:
            starter_proj_by_wk_team[(wl.week, wl.team_id)] += float(wl.projected_points or 0.0)
            starters_by_wk_team[(wl.week, wl.team_id)].append(wl)

    best: dict[str, Any] | None = None
    best_key: tuple[float, int, float] | None = None

    for m in matchups:
        if (
            not m.is_completed
            or m.is_tie
            or m.away_team_id is None
            or m.winner_team_id is None
            or m.matchup_type not in ("REGULAR", "WINNERS_BRACKET")
        ):
            continue

        h_id = m.home_team_id
        a_id = m.away_team_id
        h_actual = float(m.home_score or 0.0)
        a_actual = float(m.away_score or 0.0)

        # Prefer pre-game starter projection sum (immune to ESPN live projection convergence)
        h_wl_proj = starter_proj_by_wk_team.get((m.week, h_id), 0.0)
        a_wl_proj = starter_proj_by_wk_team.get((m.week, a_id), 0.0)

        if h_wl_proj > 0.0 and a_wl_proj > 0.0:
            h_proj = round(h_wl_proj, 2)
            a_proj = round(a_wl_proj, 2)
        elif (
            m.home_projected is not None
            and m.away_projected is not None
            and float(m.home_projected) > 0.0
            and float(m.away_projected) > 0.0
            and (
                abs(float(m.home_projected) - h_actual) > 0.01
                or abs(float(m.away_projected) - a_actual) > 0.01
            )
        ):
            h_proj = round(float(m.home_projected), 2)
            a_proj = round(float(m.away_projected), 2)
        else:
            continue

        if m.winner_team_id == h_id:
            dog_id, fav_id = h_id, a_id
            dog_proj, fav_proj = h_proj, a_proj
            dog_actual, fav_actual = h_actual, a_actual
        elif m.winner_team_id == a_id:
            dog_id, fav_id = a_id, h_id
            dog_proj, fav_proj = a_proj, h_proj
            dog_actual, fav_actual = a_actual, h_actual
        else:
            continue

        deficit = round(fav_proj - dog_proj, 2)
        if deficit <= 0.0:
            continue

        actual_margin = round(dog_actual - fav_actual, 2)
        total_swing = round(deficit + actual_margin, 2)
        is_playoff = m.matchup_type == "WINNERS_BRACKET"

        key = (deficit, 1 if is_playoff else 0, actual_margin)
        if best_key is None or key > best_key:
            dog_team = team_map.get(dog_id)
            fav_team = team_map.get(fav_id)
            if not dog_team or not fav_team:
                continue
            dog_mgr = mgr_map.get(dog_team.manager_id)
            fav_mgr = mgr_map.get(fav_team.manager_id)

            # Find top scoring hero on the underdog's lineup
            dog_starters = starters_by_wk_team.get((m.week, dog_id), [])
            top_hero_wl = (
                max(dog_starters, key=lambda wl: float(wl.actual_points or 0.0))
                if dog_starters
                else None
            )
            top_hero_player = player_map.get(top_hero_wl.player_id) if top_hero_wl else None

            best_key = key
            best = {
                "week": m.week,
                "is_playoff": is_playoff,
                "matchup_type": m.matchup_type,
                "underdog_team_id": dog_team.id,
                "underdog_team_name": dog_team.team_name,
                "underdog_manager_id": dog_team.manager_id,
                "underdog_manager_name": dog_mgr.display_name if dog_mgr else dog_team.team_name,
                "underdog_logo_url": _team_logo(dog_team, mgr_map),
                "underdog_projected": dog_proj,
                "underdog_actual": round(dog_actual, 2),
                "favorite_team_id": fav_team.id,
                "favorite_team_name": fav_team.team_name,
                "favorite_manager_id": fav_team.manager_id,
                "favorite_manager_name": fav_mgr.display_name if fav_mgr else fav_team.team_name,
                "favorite_logo_url": _team_logo(fav_team, mgr_map),
                "favorite_projected": fav_proj,
                "favorite_actual": round(fav_actual, 2),
                "projection_deficit": deficit,
                "actual_margin": actual_margin,
                "total_swing": total_swing,
                "top_hero_name": top_hero_player.full_name if top_hero_player else None,
                "top_hero_position": _norm_pos(top_hero_player.default_position) if top_hero_player else None,
                "top_hero_points": round(float(top_hero_wl.actual_points or 0.0), 2) if top_hero_wl else None,
                "top_hero_headshot_url": top_hero_player.headshot_url if top_hero_player else None,
            }

    return best


def compute_season_accolades(
    session: Session,
    season_year: int,
) -> dict[str, Any] | None:
    """Compute the full Trophy Room accolades showcase for a given season."""
    season = session.query(Season).filter(Season.season_year == season_year).first()
    if not season:
        return None

    teams = session.query(Team).filter(Team.season_year == season_year).all()
    team_map = {t.id: t for t in teams}

    managers = session.query(Manager).all()
    mgr_map = {m.id: m for m in managers}

    matchups = (
        session.query(Matchup)
        .filter(Matchup.season_year == season_year)
        .all()
    )
    lineups = (
        session.query(WeeklyLineup)
        .filter(WeeklyLineup.season_year == season_year, WeeklyLineup.week >= 1)
        .all()
    )
    earnings = (
        session.query(EarningsLedger)
        .filter(EarningsLedger.season_year == season_year)
        .all()
    )
    transactions = (
        session.query(Transaction)
        .filter(Transaction.season_year == season_year)
        .all()
    )
    tx_ids = [tx.id for tx in transactions]
    tx_items_by_tx: dict[int, list[TransactionItem]] = defaultdict(list)
    if tx_ids:
        for item in (
            session.query(TransactionItem)
            .filter(TransactionItem.transaction_id.in_(tx_ids))
            .all()
        ):
            tx_items_by_tx[item.transaction_id].append(item)

    trades = (
        session.query(Trade)
        .filter(Trade.season_year == season_year)
        .all()
    )
    draft_picks = (
        session.query(DraftPick)
        .filter(DraftPick.season_year == season_year)
        .all()
    )

    # Fetch all referenced players in one batch
    player_ids: set[int] = {wl.player_id for wl in lineups}
    player_ids.update(dp.player_id for dp in draft_picks)
    for items in tx_items_by_tx.values():
        for it in items:
            player_ids.add(it.player_id)

    player_map: dict[int, Player] = {}
    if player_ids:
        for p in session.query(Player).filter(Player.espn_player_id.in_(player_ids)).all():
            player_map[p.espn_player_id] = p

    # Winners bracket playoff (week, team_id) pairs for +50% playoff clutch weighting
    playoff_team_weeks: set[tuple[int, int]] = set()
    for m in matchups:
        if m.matchup_type == "WINNERS_BRACKET":
            playoff_team_weeks.add((m.week, m.home_team_id))
            if m.away_team_id is not None:
                playoff_team_weeks.add((m.week, m.away_team_id))

    return {
        "season_year": season_year,
        "is_in_progress": bool(season.is_active and not season.is_completed),
        "lamar_jackson_mvp": _compute_lamar_jackson_mvp(
            season=season,
            teams=teams,
            team_map=team_map,
            mgr_map=mgr_map,
            matchups=matchups,
            earnings=earnings,
        ),
        "best_waiver_pickup": _compute_best_waiver_pickup(
            season=season,
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            lineups=lineups,
            transactions=transactions,
            tx_items_by_tx=tx_items_by_tx,
            playoff_team_weeks=playoff_team_weeks,
            draft_picks=draft_picks,
        ),
        "least_active_manager": _compute_least_active_manager(
            season=season,
            teams=teams,
            mgr_map=mgr_map,
            transactions=transactions,
            trades=trades,
        ),
        "biggest_fleece": _compute_biggest_fleece(
            session=session,
            season_year=season_year,
        ),
        "positional_mvps": _compute_positional_mvps(
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            lineups=lineups,
            playoff_team_weeks=playoff_team_weeks,
        ),
        "worst_manager_week": _compute_worst_manager_week(
            season=season,
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            matchups=matchups,
            lineups=lineups,
        ),
        "best_bench_warmer": _compute_best_bench_warmer(
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            lineups=lineups,
        ),
        "best_keeper": _compute_best_keeper(
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            lineups=lineups,
            draft_picks=draft_picks,
            playoff_team_weeks=playoff_team_weeks,
        ),
        "biggest_upset": _compute_biggest_upset(
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            matchups=matchups,
            lineups=lineups,
        ),
    }
