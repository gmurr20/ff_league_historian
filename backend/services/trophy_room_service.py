"""backend/services/trophy_room_service.py - Yearly Trophy Room & League Accolades Service.

Purpose:
    Computes season-level Trophy Room awards and rich drilldown payloads:
      1. Most Bounties (weekly high score & high-score-loss bounty champion + receipts)
      2. Most Points For (regular-season scoring champion + weekly scoring log w/ league ranks)
      3. Best Waiver Pickup & Best Non-QB Waiver Pickup (with full player weekly game log)
      4. Least Active Manager (weighted trade/waiver/FA/FAAB activity score)
      5. Biggest Fleece (3-pillar trade grade gap + embedded full TradeDetail for in-place drawer)
      6. Positional MVPs (QB, RB, WR, TE, D/ST, K with 1.5x WINNERS_BRACKET bonus & game logs)
      7. Worst Manager Week (lowest starter % vs optimal lineup + full starters/bench)
      8. Best Bench Warmer & Best Non-QB Bench Warmer (with full player weekly game log)
      9. Best Keeper (with full player weekly game log)
      10. Biggest Upset (largest pre-game projection deficit won + both teams' full lineups)

    Active seasons are strictly gated to Championship Week (`effective_week >= final_start_week`)
    so no premature accolades appear mid-season.
"""

from __future__ import annotations

import math
import re
import statistics
from collections import Counter, defaultdict
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from backend.models.draft import DraftPick
from backend.models.earnings import EarningsLedger
from backend.models.lineup import WeeklyLineup
from backend.models.manager import Manager
from backend.models.matchup import Matchup
from backend.models.player import Player
from backend.models.raw_snapshot import RawEspnSnapshot
from backend.models.season import Season
from backend.models.team import Team
from backend.models.trade import Trade
from backend.models.transaction import Transaction, TransactionItem
from backend.services.trades.rankings import (
    STANDARD_POSITIONS,
    _dedupe_lineups_by_week,
    infer_player_position,
)
from backend.services.trades.service import _extract_matchup_scoring_periods
from backend.services.trades_service import get_trades_trends

STARTER_WEIGHT = 1.0
BENCH_WEIGHT = 0.30
PLAYOFF_BONUS_RATE = 0.50  # +50% on WINNERS_BRACKET starter points (1.5x total)
LEADERBOARD_LIMIT = 12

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

# Exact 10-tier symmetric 3-pillar grade scale
GRADE_RANK_MAP: dict[str, int] = {
    "A+": 10,
    "A": 9,
    "A-": 8,
    "B+": 7,
    "B": 6,
    "B-": 5,
    "C+": 4,
    "C": 3,
    "D": 2,
    "F": 1,
    "INC": 0,
}


def is_season_eligible_for_trophy_room(
    season: Season,
    max_winners_bracket_week: int = 0,
) -> bool:
    """Return True if a season should appear in the Trophy Room.

    - Completed seasons (`is_completed = True`): always eligible.
    - Active uncompleted seasons (`is_active = True`): eligible ONLY once the season
      reaches Championship Week (`effective_week >= final_start_week`), anchored using
      the same playoff-bracket math as `standings_service._build_playoff_bracket`.
    """
    if season.is_completed:
        return True
    if not season.is_active:
        return False

    playoff_rounds = 1
    if season.playoff_team_count and season.playoff_team_count > 1:
        playoff_rounds = math.ceil(math.log2(season.playoff_team_count))
    final_length = int(season.playoff_matchup_length or 1)
    expected_final_week = (
        int(season.regular_season_weeks or 14) + playoff_rounds + final_length - 1
    )
    final_start_week = expected_final_week - final_length + 1
    effective_week = max(int(season.current_week or 0), int(max_winners_bracket_week or 0))
    return effective_week >= final_start_week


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


def _format_lineup_player(
    wl: WeeklyLineup,
    player_map: dict[int, Player],
    inferred_pos_map: dict[int, str],
    optimal_set: set[int] | None = None,
) -> dict[str, Any]:
    """Serialize a WeeklyLineup row into a canonical TrophyLineupPlayer."""
    p = player_map.get(wl.player_id)
    pos = inferred_pos_map.get(wl.player_id) or _norm_pos(
        p.default_position if p else wl.slot_position
    )
    row: dict[str, Any] = {
        "player_id": wl.player_id,
        "full_name": p.full_name if p else f"Player {wl.player_id}",
        "default_position": pos,
        "pro_team": (p.pro_team if p and p.pro_team else "FA"),
        "headshot_url": p.headshot_url if p else None,
        "slot_position": str(wl.slot_position or ("FLEX" if wl.is_starter else "BE")),
        "is_starter": bool(wl.is_starter),
        "actual_points": round(float(wl.actual_points or 0.0), 2),
        "projected_points": round(float(wl.projected_points or 0.0), 2),
    }
    if optimal_set is not None:
        row["is_optimal"] = wl.player_id in optimal_set
    return row


def _build_player_weekly_log(
    rows: list[WeeklyLineup],
    team_map: dict[int, Team],
    playoff_team_weeks: set[tuple[int, int]],
    acquisition_week: int | None = None,
) -> tuple[list[dict[str, Any]], int, int, int, float]:
    """Build a canonical week-by-week PlayerWeeklyLogEntry list and summary stats.

    Returns `(weekly_log, weeks_started, bench_weeks, high_week, high_week_points)`.
    """
    deduped = _dedupe_lineups_by_week([wl for wl in rows if wl.week >= 1])
    log: list[dict[str, Any]] = []
    weeks_started = 0
    bench_weeks = 0
    high_week = 0
    high_week_points = 0.0
    has_high = False

    for wl in deduped:
        pts = round(float(wl.actual_points or 0.0), 2)
        proj = round(float(wl.projected_points or 0.0), 2)
        slot = str(wl.slot_position or ("FLEX" if wl.is_starter else "BE")).upper()
        stats = wl.weekly_stats if isinstance(wl.weekly_stats, dict) else {}
        is_inj = bool(stats.get("injured")) or stats.get("injury_status") in (
            "INJURY_RESERVE",
            "OUT",
            "DOUBTFUL",
            "SUSPENSION",
        )

        if slot == "IR":
            status = "IR"
        elif wl.is_starter:
            status = "START"
            weeks_started += 1
        elif pts == 0.0 and proj < 0.5 and not is_inj:
            status = "BYE"
        else:
            status = "BENCH"
            bench_weeks += 1

        if not has_high or pts > high_week_points:
            has_high = True
            high_week = wl.week
            high_week_points = pts

        team = team_map.get(wl.team_id)
        log.append(
            {
                "week": wl.week,
                "team_id": wl.team_id,
                "team_name": team.team_name if team else f"Team {wl.team_id}",
                "slot_position": slot,
                "status": status,
                "is_starter": bool(wl.is_starter),
                "is_playoff": (wl.week, wl.team_id) in playoff_team_weeks,
                "actual_points": pts,
                "projected_points": proj,
                "is_acquisition_week": bool(
                    acquisition_week is not None and wl.week == acquisition_week
                ),
            }
        )

    return log, weeks_started, bench_weeks, high_week, round(high_week_points, 2)


def _build_leaderboard_entry(
    *,
    rank: int,
    player_id: int,
    full_name: str,
    default_position: str,
    pro_team: str,
    headshot_url: str | None,
    manager_id: int | None,
    manager_name: str,
    team_id: int | None,
    team_name: str,
    logo_url: str | None,
    primary_value: float,
    primary_label: str,
    secondary_label: str,
    starter_points: float,
    bench_points: float,
    total_points: float,
    weeks_started: int,
    bench_weeks: int,
    playoff_points: float,
    high_week: int,
    high_week_points: float,
    acquisition_label: str | None,
    weekly_log: list[dict[str, Any]],
) -> dict[str, Any]:
    """Serialize a canonical AccoladeLeaderboardEntry."""
    return {
        "rank": rank,
        "player_id": player_id,
        "full_name": full_name,
        "default_position": default_position,
        "pro_team": pro_team,
        "headshot_url": headshot_url,
        "manager_id": manager_id,
        "manager_name": manager_name,
        "team_id": team_id,
        "team_name": team_name,
        "logo_url": logo_url,
        "primary_value": round(primary_value, 2),
        "primary_label": primary_label,
        "secondary_label": secondary_label,
        "starter_points": round(starter_points, 2),
        "bench_points": round(bench_points, 2),
        "total_points": round(total_points, 2),
        "weeks_started": weeks_started,
        "bench_weeks": bench_weeks,
        "playoff_points": round(playoff_points, 2),
        "high_week": high_week,
        "high_week_points": round(high_week_points, 2),
        "acquisition_label": acquisition_label,
        "weekly_log": weekly_log,
    }


def _playoff_round_label(season: Season, week: int, matchup_type: str) -> str:
    """Compute human-readable playoff round label anchored to the season's championship week."""
    playoff_rounds = 1
    if season.playoff_team_count and season.playoff_team_count > 1:
        playoff_rounds = math.ceil(math.log2(season.playoff_team_count))
    final_length = int(season.playoff_matchup_length or 1)
    reg_weeks = int(season.regular_season_weeks or 14)
    expected_final_week = reg_weeks + playoff_rounds + final_length - 1
    final_start_week = expected_final_week - final_length + 1

    if matchup_type == "WINNERS_CONSOLATION_LADDER":
        return "Consolation Final" if week >= final_start_week else "Playoff Consolation"

    dist = final_start_week - week
    if dist <= 0:
        return "Championship"
    if dist == 1:
        return "Semifinals"
    if dist == 2:
        return "Quarterfinals"
    return f"Playoff Round {max(1, week - reg_weeks)}"


def _compute_optimal_lineup(
    lineup_entries: list[WeeklyLineup],
    roster_slots: dict[str, Any] | None,
    player_map: dict[int, Player],
    inferred_pos_map: dict[int, str],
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
            pos = inferred_pos_map.get(wl.player_id) or _norm_pos(
                player.default_position if player else wl.slot_position
            )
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


def _matchup_context_by_week_team(
    matchups: list[Matchup], team_map: dict[int, Team]
) -> dict[tuple[int, int], tuple[str | None, str | None]]:
    """Map `(week, team_id)` -> `(opponent_team_name, result)` for receipt enrichment."""
    lookup: dict[tuple[int, int], tuple[str | None, str | None]] = {}
    for m in matchups:
        if not m.is_completed:
            continue
        if m.away_team_id is None:
            lookup[(m.week, m.home_team_id)] = (None, None)
            continue
        h_team = team_map.get(m.home_team_id)
        a_team = team_map.get(m.away_team_id)
        if m.is_tie:
            h_res: str | None = "TIE"
            a_res: str | None = "TIE"
        elif m.winner_team_id == m.home_team_id:
            h_res, a_res = "WIN", "LOSS"
        elif m.winner_team_id == m.away_team_id:
            h_res, a_res = "LOSS", "WIN"
        else:
            h_res, a_res = None, None
        lookup[(m.week, m.home_team_id)] = (a_team.team_name if a_team else None, h_res)
        lookup[(m.week, m.away_team_id)] = (h_team.team_name if h_team else None, a_res)
    return lookup


def _compute_most_bounties(
    season: Season,
    teams: list[Team],
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    matchups: list[Matchup],
    earnings: list[EarningsLedger],
) -> dict[str, Any] | None:
    """Crown the Most Bounties winner (weekly high score & high-score-loss bounties)."""
    if not teams:
        return None

    matchup_ctx = _matchup_context_by_week_team(matchups, team_map)
    bounty_entries = [
        e
        for e in earnings
        if e.entry_type in ("WEEKLY_HIGH_SCORE", "WEEKLY_HIGH_SCORE_LOSS") and e.week is not None
    ]

    receipts_by_team: dict[int, list[dict[str, Any]]] = defaultdict(list)

    if bounty_entries:
        for e in bounty_entries:
            wk = int(e.week or 0)
            pts = _extract_points_from_desc(e.description)
            opp_name, res_str = matchup_ctx.get((wk, e.team_id), (None, None))
            receipts_by_team[e.team_id].append(
                {
                    "week": wk,
                    "entry_type": e.entry_type,
                    "points": round(pts, 2),
                    "amount": round(float(e.amount or 0.0), 2),
                    "opponent_team_name": opp_name,
                    "result": res_str,
                }
            )
    else:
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
                        opp_name, res_str = matchup_ctx.get((wk, tid), (None, None))
                        receipts_by_team[tid].append(
                            {
                                "week": wk,
                                "entry_type": "WEEKLY_HIGH_SCORE",
                                "points": round(top_score, 2),
                                "amount": round(hs_amt / len(winners), 2),
                                "opponent_team_name": opp_name,
                                "result": res_str,
                            }
                        )
            if loser_scores:
                top_loser = max(s for _, s in loser_scores)
                if top_loser > 0:
                    losers = [tid for tid, s in loser_scores if s == top_loser]
                    for tid in losers:
                        opp_name, res_str = matchup_ctx.get((wk, tid), (None, None))
                        receipts_by_team[tid].append(
                            {
                                "week": wk,
                                "entry_type": "WEEKLY_HIGH_SCORE_LOSS",
                                "points": round(top_loser, 2),
                                "amount": round(hl_amt / len(losers), 2),
                                "opponent_team_name": opp_name,
                                "result": res_str,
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


def _compute_most_points_for(
    season: Season,
    teams: list[Team],
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    matchups: list[Matchup],
    earnings: list[EarningsLedger],
) -> dict[str, Any] | None:
    """Crown the separate Most Points For (Scoring Champion) accolade with weekly scoring log."""
    if not teams:
        return None

    # Compute weekly scores across the league for competition league_rank per week
    scores_by_week: dict[int, list[tuple[int, float]]] = defaultdict(list)
    reg_points_by_team: dict[int, float] = defaultdict(float)
    reg_weeks_by_team: dict[int, int] = defaultdict(int)
    team_matchups_by_tid: dict[int, list[dict[str, Any]]] = defaultdict(list)

    for m in matchups:
        if not m.is_completed:
            continue
        is_playoff = m.matchup_type != "REGULAR"
        h_pts = round(float(m.home_score or 0.0), 2)
        scores_by_week[m.week].append((m.home_team_id, h_pts))
        if not is_playoff:
            reg_points_by_team[m.home_team_id] += h_pts
            reg_weeks_by_team[m.home_team_id] += 1

        if m.away_team_id is None:
            team_matchups_by_tid[m.home_team_id].append(
                {
                    "week": m.week,
                    "points": h_pts,
                    "opponent_team_name": None,
                    "opponent_points": None,
                    "result": "BYE",
                    "is_playoff": is_playoff,
                }
            )
            continue

        a_pts = round(float(m.away_score or 0.0), 2)
        scores_by_week[m.week].append((m.away_team_id, a_pts))
        if not is_playoff:
            reg_points_by_team[m.away_team_id] += a_pts
            reg_weeks_by_team[m.away_team_id] += 1

        h_team = team_map.get(m.home_team_id)
        a_team = team_map.get(m.away_team_id)
        if m.is_tie:
            h_res, a_res = "TIE", "TIE"
        elif m.winner_team_id == m.home_team_id:
            h_res, a_res = "WIN", "LOSS"
        elif m.winner_team_id == m.away_team_id:
            h_res, a_res = "LOSS", "WIN"
        else:
            h_res = "WIN" if h_pts > a_pts else ("LOSS" if h_pts < a_pts else "TIE")
            a_res = "WIN" if a_pts > h_pts else ("LOSS" if a_pts < h_pts else "TIE")

        team_matchups_by_tid[m.home_team_id].append(
            {
                "week": m.week,
                "points": h_pts,
                "opponent_team_name": a_team.team_name if a_team else None,
                "opponent_points": a_pts,
                "result": h_res,
                "is_playoff": is_playoff,
            }
        )
        team_matchups_by_tid[m.away_team_id].append(
            {
                "week": m.week,
                "points": a_pts,
                "opponent_team_name": h_team.team_name if h_team else None,
                "opponent_points": h_pts,
                "result": a_res,
                "is_playoff": is_playoff,
            }
        )

    # Compute competition league_rank per (week, team_id)
    week_rank_map: dict[tuple[int, int], int] = {}
    for wk, entries in scores_by_week.items():
        # Deduplicate per team in case of duplicate rows
        by_tid: dict[int, float] = {}
        for tid, pts in entries:
            if tid not in by_tid or pts > by_tid[tid]:
                by_tid[tid] = pts
        ordered = sorted(by_tid.items(), key=lambda kv: (-kv[1], kv[0]))
        prev_pts: float | None = None
        curr_rank = 0
        for idx, (tid, pts) in enumerate(ordered, start=1):
            if prev_pts is None or pts != prev_pts:
                curr_rank = idx
                prev_pts = pts
            week_rank_map[(wk, tid)] = curr_rank

    # Identify winner: honor REGULAR_SEASON_MOST_POINTS earnings ledger if present, else max PF
    payout_by_tid: dict[int, float] = {}
    for e in earnings:
        if e.entry_type == "REGULAR_SEASON_MOST_POINTS":
            payout_by_tid[e.team_id] = payout_by_tid.get(e.team_id, 0.0) + float(e.amount or 0.0)

    def _effective_pf(team: Team) -> float:
        team_pf = float(team.points_for or 0.0)
        if team_pf > 0.0:
            return round(team_pf, 2)
        return round(reg_points_by_team.get(team.id, 0.0), 2)

    if payout_by_tid:
        winner_tid = max(
            (tid for tid in payout_by_tid if tid in team_map),
            key=lambda tid: (_effective_pf(team_map[tid]), payout_by_tid[tid], -tid),
            default=None,
        )
        winner_team = team_map.get(winner_tid) if winner_tid is not None else None
    else:
        winner_team = max(
            teams,
            key=lambda t: (_effective_pf(t), t.wins, -t.id),
            default=None,
        )

    if not winner_team or _effective_pf(winner_team) <= 0.0:
        return None

    pf_total = _effective_pf(winner_team)
    mgr = mgr_map.get(winner_team.manager_id)

    raw_weekly = sorted(team_matchups_by_tid.get(winner_team.id, []), key=lambda r: r["week"])
    weekly_scores: list[dict[str, Any]] = []
    for row in raw_weekly:
        wk = row["week"]
        l_rank = week_rank_map.get((wk, winner_team.id), 1)
        weekly_scores.append(
            {
                "week": wk,
                "points": row["points"],
                "league_rank": l_rank,
                "opponent_team_name": row["opponent_team_name"],
                "opponent_points": row["opponent_points"],
                "result": row["result"],
                "is_playoff": row["is_playoff"],
                "was_weekly_high_score": bool(l_rank == 1 and not row["is_playoff"]),
            }
        )

    reg_rows = [r for r in weekly_scores if not r["is_playoff"]]
    stat_rows = reg_rows if reg_rows else weekly_scores
    weeks_played = (
        len(reg_rows)
        if reg_rows
        else max(1, winner_team.wins + winner_team.losses + winner_team.ties)
    )
    high_entry = max(stat_rows, key=lambda r: r["points"]) if stat_rows else None
    low_entry = min(stat_rows, key=lambda r: r["points"]) if stat_rows else None
    payout_amt = round(
        payout_by_tid.get(
            winner_team.id,
            float(season.regular_season_most_points_payout or 0.0) if season.is_completed else 0.0,
        ),
        2,
    )

    return {
        "manager_id": winner_team.manager_id,
        "manager_name": mgr.display_name if mgr else winner_team.team_name,
        "team_id": winner_team.id,
        "team_name": winner_team.team_name,
        "logo_url": _team_logo(winner_team, mgr_map),
        "points_for": pf_total,
        "ppg": round(pf_total / weeks_played, 2) if weeks_played > 0 else 0.0,
        "weeks_played": weeks_played,
        "wins": int(winner_team.wins or 0),
        "losses": int(winner_team.losses or 0),
        "ties": int(winner_team.ties or 0),
        "final_standing": winner_team.final_standing,
        "high_week": high_entry["week"] if high_entry else 0,
        "high_week_points": high_entry["points"] if high_entry else 0.0,
        "low_week": low_entry["week"] if low_entry else 0,
        "low_week_points": low_entry["points"] if low_entry else 0.0,
        "payout_amount": payout_amt,
        "weekly_scores": weekly_scores,
    }


def _compute_best_waiver_pickup(
    *,
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    inferred_pos_map: dict[int, str],
    lineups: list[WeeklyLineup],
    week_zero_team_players: set[tuple[int, int]],
    transactions: list[Transaction],
    tx_items_by_tx: dict[int, list[TransactionItem]],
    playoff_team_weeks: set[tuple[int, int]],
    draft_picks: list[DraftPick],
    exclude_qb: bool = False,
) -> dict[str, Any] | None:
    """Identify best in-season waiver/free-agent pickup by starter points + playoff bonus.

    Excludes preseason/keeper/draft-day roster loads (`week <= 0` / `scoring_period <= 0`)
    and guards against drafted/Week-0 players receiving a Week 1 commissioner roster-fix
    `FREE_AGENT` `ADD` unless they were first dropped in-season.
    """
    drafted_by_team: set[tuple[int, int]] = {(dp.team_id, dp.player_id) for dp in draft_picks}

    # Track earliest in-season DROP week per player_id so genuinely dropped-and-reclaimed
    # players still qualify for Best Waiver Pickup.
    earliest_drop_week: dict[int, int] = {}
    for tx in transactions:
        if tx.status != "EXECUTED":
            continue
        tx_wk = int(tx.week or tx.scoring_period or 0)
        if tx_wk <= 0:
            continue
        for item in tx_items_by_tx.get(tx.id, []):
            if item.item_type == "DROP":
                prev_drop = earliest_drop_week.get(item.player_id)
                if prev_drop is None or tx_wk < prev_drop:
                    earliest_drop_week[item.player_id] = tx_wk

    acquisitions: dict[tuple[int, int], dict[str, Any]] = {}

    for tx in transactions:
        if tx.status != "EXECUTED" or tx.transaction_type not in ("WAIVER", "FREE_AGENT"):
            continue
        raw_week = int(tx.week or tx.scoring_period or 0)
        # Skip preseason / keeper / draft-day roster loads (week == 0 & scoring_period == 0)
        if raw_week <= 0:
            continue
        claim_week = raw_week
        for item in tx_items_by_tx.get(tx.id, []):
            if item.item_type != "ADD":
                continue
            target_tid = item.to_team_id or tx.team_id
            if not target_tid or target_tid not in team_map:
                continue
            pid = item.player_id
            # Guard against drafted/kept or Week-0 opening-roster stars receiving a manual
            # Week 1 FA roster-fix ADD with no prior in-season DROP.
            drop_wk = earliest_drop_week.get(pid)
            was_dropped_before = drop_wk is not None and drop_wk <= claim_week
            if (target_tid, pid) in drafted_by_team and not was_dropped_before:
                continue
            if (
                claim_week == 1
                and tx.transaction_type == "FREE_AGENT"
                and int(tx.bid_amount or 0) == 0
                and (target_tid, pid) in week_zero_team_players
                and not was_dropped_before
            ):
                continue

            key = (target_tid, pid)
            prev = acquisitions.get(key)
            if prev is None or claim_week < prev["week"]:
                acquisitions[key] = {
                    "week": claim_week,
                    "type": tx.transaction_type,
                    "bid_amount": int(tx.bid_amount or 0),
                }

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

    by_team_player: dict[tuple[int, int], list[WeeklyLineup]] = defaultdict(list)
    for wl in lineups:
        if wl.week >= 1:
            by_team_player[(wl.team_id, wl.player_id)].append(wl)

    # Deduplicate by player_id (keep each player's highest-scoring waiver stint)
    best_by_pid: dict[int, tuple[tuple[float, float, float, int, int], dict[str, Any]]] = {}

    for (tid, pid), acq in acquisitions.items():
        pos = inferred_pos_map.get(pid) or _norm_pos(
            player_map[pid].default_position if pid in player_map else None
        )
        if exclude_qb and pos == "QB":
            continue

        claim_wk = acq["week"]
        rows = _dedupe_lineups_by_week(
            [wl for wl in by_team_player.get((tid, pid), []) if wl.week >= claim_wk]
        )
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

        playoff_bonus = round(max(0.0, playoff_starter_pts) * PLAYOFF_BONUS_RATE, 2)
        weighted_score = round(starter_pts + playoff_bonus, 2)

        sort_key = (weighted_score, playoff_starter_pts, starter_pts, weeks_started, -pid)
        prev = best_by_pid.get(pid)
        if prev is None or sort_key > prev[0]:
            best_by_pid[pid] = (
                sort_key,
                {
                    "tid": tid,
                    "pid": pid,
                    "pos": pos,
                    "acq": acq,
                    "claim_wk": claim_wk,
                    "rows": rows,
                    "starter_pts": round(starter_pts, 2),
                    "playoff_starter_pts": round(playoff_starter_pts, 2),
                    "playoff_bonus": playoff_bonus,
                    "bench_pts": round(bench_pts, 2),
                    "weighted_score": weighted_score,
                    "weeks_started": weeks_started,
                },
            )

    if not best_by_pid:
        return None

    ranked = sorted(best_by_pid.values(), key=lambda item: item[0], reverse=True)
    top_candidates = ranked[:LEADERBOARD_LIMIT]

    leaderboard: list[dict[str, Any]] = []
    winner_payload: dict[str, Any] | None = None

    for idx, (_sk, cand) in enumerate(top_candidates, start=1):
        tid = cand["tid"]
        pid = cand["pid"]
        pos = cand["pos"]
        acq = cand["acq"]
        claim_wk = cand["claim_wk"]
        team = team_map[tid]
        mgr = mgr_map.get(team.manager_id)
        player = player_map.get(pid)
        full_name = player.full_name if player else f"Player {pid}"
        pro_team = player.pro_team if player and player.pro_team else "FA"
        headshot = player.headshot_url if player else None
        mgr_name = mgr.display_name if mgr else team.team_name
        logo_url = _team_logo(team, mgr_map)

        weekly_log, _, bench_wks, hi_wk, hi_pts = _build_player_weekly_log(
            cand["rows"], team_map, playoff_team_weeks, acquisition_week=claim_wk
        )
        ppg_started = (
            round(cand["starter_pts"] / cand["weeks_started"], 2)
            if cand["weeks_started"] > 0
            else 0.0
        )
        faab = int(acq["bid_amount"] or 0)
        if acq["type"] == "WAIVER":
            acq_label = f"Wk {claim_wk} Waiver (${faab})" if faab > 0 else f"Wk {claim_wk} Waiver"
        else:
            acq_label = f"Wk {claim_wk} FA"

        waiver_sec_label = (
            f"{cand['weeks_started']} st · {cand['playoff_starter_pts']:.1f} PO"
            if cand["playoff_starter_pts"] > 0
            else f"{cand['weeks_started']} st · {ppg_started:.1f} PPG"
        )

        leaderboard.append(
            _build_leaderboard_entry(
                rank=idx,
                player_id=pid,
                full_name=full_name,
                default_position=pos,
                pro_team=pro_team,
                headshot_url=headshot,
                manager_id=team.manager_id,
                manager_name=mgr_name,
                team_id=team.id,
                team_name=team.team_name,
                logo_url=logo_url,
                primary_value=cand["starter_pts"],
                primary_label=f"{cand['starter_pts']:.1f} pts",
                secondary_label=waiver_sec_label,
                starter_points=cand["starter_pts"],
                bench_points=cand["bench_pts"],
                total_points=round(cand["starter_pts"] + cand["bench_pts"], 2),
                weeks_started=cand["weeks_started"],
                bench_weeks=bench_wks,
                playoff_points=cand["playoff_starter_pts"],
                high_week=hi_wk,
                high_week_points=hi_pts,
                acquisition_label=acq_label,
                weekly_log=weekly_log,
            )
        )

        if idx == 1:
            winner_payload = {
                "player_id": pid,
                "full_name": full_name,
                "default_position": pos,
                "pro_team": pro_team,
                "headshot_url": headshot,
                "team_id": team.id,
                "team_name": team.team_name,
                "manager_id": team.manager_id,
                "manager_name": mgr_name,
                "team_logo_url": logo_url,
                "acquisition_type": acq["type"],
                "acquisition_week": claim_wk,
                "faab_spent": faab,
                "starter_points": cand["starter_pts"],
                "playoff_starter_points": cand["playoff_starter_pts"],
                "playoff_bonus_points": cand["playoff_bonus"],
                "bench_points": cand["bench_pts"],
                "weighted_score": cand["weighted_score"],
                "weeks_started": cand["weeks_started"],
                "bench_weeks": bench_wks,
                "high_week": hi_wk,
                "high_week_points": hi_pts,
                "ppg_started": ppg_started,
                "weekly_log": weekly_log,
                "leaderboard": leaderboard,
            }

    return winner_payload



def _compute_least_active_manager(
    season: Season,
    teams: list[Team],
    mgr_map: dict[int, Manager],
    transactions: list[Transaction],
    tx_items_by_tx: dict[int, list[TransactionItem]],
    trades: list[Trade],
) -> dict[str, Any] | None:
    """Rank all teams from least active (#1) to most active (#N) by total moves."""
    if not teams:
        return None

    faab_budget = max(int(season.faab_budget or 100), 1)
    has_tx_rows = any(
        tx.status == "EXECUTED" and tx.transaction_type in ("WAIVER", "FREE_AGENT")
        for tx in transactions
    )

    trades_by_team: dict[int, int] = defaultdict(int)
    for tr in trades:
        if tr.status != "EXECUTED":
            continue
        if tr.proposing_team_id:
            trades_by_team[tr.proposing_team_id] += 1
        if tr.accepting_team_id:
            trades_by_team[tr.accepting_team_id] += 1

    waivers_by_team: dict[int, int] = defaultdict(int)
    fa_by_team: dict[int, int] = defaultdict(int)
    drops_by_team: dict[int, int] = defaultdict(int)
    has_drop_items = False

    for tx in transactions:
        if tx.status != "EXECUTED":
            continue
        if tx.team_id:
            if tx.transaction_type == "WAIVER":
                waivers_by_team[tx.team_id] += 1
            elif tx.transaction_type == "FREE_AGENT":
                fa_by_team[tx.team_id] += 1
        for item in tx_items_by_tx.get(tx.id, []):
            if item.item_type == "DROP":
                drop_tid = item.from_team_id or tx.team_id
                if drop_tid:
                    drops_by_team[drop_tid] += 1
                    has_drop_items = True

    scored_teams: list[dict[str, Any]] = []
    for team in teams:
        mgr = mgr_map.get(team.manager_id)
        t_count = trades_by_team.get(team.id, 0) if trades else max(int(team.trades or 0), 0)
        if has_tx_rows:
            w_count = waivers_by_team.get(team.id, 0)
            fa_count = fa_by_team.get(team.id, 0)
        else:
            w_count = 0
            fa_count = max(int(team.acquisitions or 0), 0)

        d_count = drops_by_team.get(team.id, 0) if has_drop_items else max(int(team.drops or 0), 0)

        faab_rem = max(0, min(faab_budget, int(team.faab_remaining or 0)))
        faab_spent = max(0, faab_budget - faab_rem)

        activity_score = round(
            (t_count * 5.0) + (w_count * 2.0) + (fa_count * 1.0) + (faab_spent * 0.1),
            1,
        )
        total_moves = t_count + w_count + fa_count

        scored_teams.append(
            {
                "manager_id": team.manager_id,
                "manager_name": mgr.display_name if mgr else team.team_name,
                "team_id": team.id,
                "team_name": team.team_name,
                "logo_url": _team_logo(team, mgr_map),
                "wins": int(team.wins or 0),
                "losses": int(team.losses or 0),
                "ties": int(team.ties or 0),
                "final_standing": team.final_standing,
                "points_for": round(float(team.points_for or 0.0), 2),
                "trades_count": t_count,
                "waiver_pickups": w_count,
                "free_agent_pickups": fa_count,
                "drops": d_count,
                "total_moves": total_moves,
                "faab_budget": faab_budget,
                "faab_spent": faab_spent,
                "faab_remaining": faab_rem,
                "activity_score": activity_score,
            }
        )

    avg_score = round(sum(s["activity_score"] for s in scored_teams) / len(scored_teams), 1)
    # Sort from least active (#1) to most active (#N):
    # weighted activity_score asc, total_moves asc, faab_spent asc, points_for asc, team_id asc
    scored_teams.sort(
        key=lambda s: (
            s["activity_score"],
            s["total_moves"],
            s["faab_spent"],
            s["points_for"],
            s["team_id"],
        )
    )

    leaderboard: list[dict[str, Any]] = [
        {
            "rank": idx,
            "manager_id": s["manager_id"],
            "manager_name": s["manager_name"],
            "team_id": s["team_id"],
            "team_name": s["team_name"],
            "logo_url": s["logo_url"],
            "total_moves": s["total_moves"],
            "waiver_claims": s["waiver_pickups"],
            "free_agent_adds": s["free_agent_pickups"],
            "trades_completed": s["trades_count"],
            "drops": s["drops"],
            "faab_spent": s["faab_spent"],
            "faab_remaining": s["faab_remaining"],
            "activity_score": s["activity_score"],
            "wins": s["wins"],
            "losses": s["losses"],
            "ties": s["ties"],
            "final_standing": s["final_standing"],
            "points_for": s["points_for"],
        }
        for idx, s in enumerate(scored_teams, start=1)
    ]

    winner = dict(scored_teams[0])
    winner["league_avg_activity_score"] = avg_score
    winner["formula_note"] = (
        "5 pts per Trade · 2 pts per Waiver · 1 pt per FA Add · 0.1 pt per $1 FAAB"
    )
    winner["leaderboard"] = leaderboard
    return winner


def _compute_biggest_fleece(
    session: Session,
    season_year: int,
) -> dict[str, Any] | None:
    """Identify the biggest trade fleece using our 3-pillar trade engine and embed full TradeDetail."""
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
            abs(
                float(win_s.get("total_trade_score") or 0.0)
                - float(lose_s.get("total_trade_score") or 0.0)
            ),
            2,
        )
        if score_diff < 1.0:
            continue

        grade_gap = max(0, win_r - lose_r)
        win_starter = float(win_s.get("total_starter_points_gained") or 0.0)
        lose_starter = float(lose_s.get("total_starter_points_gained") or 0.0)
        total_pts_involved = round(win_starter + lose_starter, 2)
        total_score_vol = round(
            abs(float(win_s.get("total_trade_score") or 0.0))
            + abs(float(lose_s.get("total_trade_score") or 0.0)),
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
            "trade_detail": tr,
        }

        rank_key = (grade_gap, total_pts_involved, total_score_vol, score_diff)
        candidates.append((rank_key, fleece_obj))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


def _compute_positional_mvps(
    season: Season,
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    inferred_pos_map: dict[int, str],
    rows_by_player: dict[int, list[WeeklyLineup]],
    playoff_team_weeks: set[tuple[int, int]],
) -> list[dict[str, Any]]:
    """Compute All-League First Team Positional MVPs (QB, RB, WR, TE, D/ST, K) + Top 12 leaderboards.

    Ranked purely by Total Points (`total_points` = regular season + playoffs across all weeks,
    regardless of start vs bench), with `playoff_points` as tie-breaker.
    """
    reg_weeks = int(season.regular_season_weeks or 14)
    candidates_by_pos: dict[str, list[tuple[tuple[float, float, int, int], dict[str, Any]]]] = (
        defaultdict(list)
    )

    for pid, raw_rows in rows_by_player.items():
        player = player_map.get(pid)
        if not player:
            continue
        pos = inferred_pos_map.get(pid) or _norm_pos(player.default_position)
        if pos not in POSITIONAL_ORDER:
            continue

        deduped = _dedupe_lineups_by_week([wl for wl in raw_rows if wl.week >= 1])
        if not deduped:
            continue

        total_pts = 0.0
        playoff_total_pts = 0.0
        starter_pts = 0.0
        playoff_starter_pts = 0.0
        bench_pts = 0.0
        weeks_started = 0
        games_played = 0
        team_total_pts: dict[int, float] = defaultdict(float)
        team_weeks: dict[int, int] = defaultdict(int)

        for wl in deduped:
            pts = float(wl.actual_points or 0.0)
            total_pts += pts
            if pts != 0.0 or wl.is_starter:
                games_played += 1
            team_weeks[wl.team_id] += 1
            team_total_pts[wl.team_id] += pts
            is_po_week = wl.week > reg_weeks or (wl.week, wl.team_id) in playoff_team_weeks
            if is_po_week:
                playoff_total_pts += pts
            if wl.is_starter:
                starter_pts += pts
                weeks_started += 1
                if is_po_week:
                    playoff_starter_pts += pts
            else:
                bench_pts += pts

        if total_pts <= 0.0:
            continue

        total_pts_r = round(total_pts, 2)
        playoff_total_r = round(playoff_total_pts, 2)

        primary_tid: int | None = None
        if team_total_pts:
            primary_tid = max(team_total_pts.items(), key=lambda kv: (kv[1], team_weeks[kv[0]]))[0]
        elif team_weeks:
            primary_tid = max(team_weeks.items(), key=lambda kv: kv[1])[0]

        rank_key = (total_pts_r, playoff_total_r, games_played, -pid)
        candidates_by_pos[pos].append(
            (
                rank_key,
                {
                    "pid": pid,
                    "pos": pos,
                    "player": player,
                    "deduped": deduped,
                    "primary_tid": primary_tid,
                    "total_pts": total_pts_r,
                    "playoff_pts": playoff_total_r,
                    "starter_pts": round(starter_pts, 2),
                    "playoff_starter_pts": round(playoff_starter_pts, 2),
                    "bench_pts": round(bench_pts, 2),
                    "games_played": games_played,
                    "weeks_started": weeks_started,
                },
            )
        )

    results: list[dict[str, Any]] = []
    for pos in POSITIONAL_ORDER:
        pos_cands = candidates_by_pos.get(pos)
        if not pos_cands:
            continue
        pos_cands.sort(key=lambda item: item[0], reverse=True)
        top_cands = pos_cands[:LEADERBOARD_LIMIT]

        leaderboard: list[dict[str, Any]] = []
        mvp_card: dict[str, Any] | None = None

        for idx, (_rk, c) in enumerate(top_cands, start=1):
            player = c["player"]
            p_team = team_map.get(c["primary_tid"]) if c["primary_tid"] else None
            p_mgr = mgr_map.get(p_team.manager_id) if p_team else None
            mgr_name = p_mgr.display_name if p_mgr else (p_team.team_name if p_team else "")
            team_name = p_team.team_name if p_team else "Free Agent"
            logo_url = _team_logo(p_team, mgr_map)

            weekly_log, _, bench_wks, hi_wk, hi_pts = _build_player_weekly_log(
                c["deduped"], team_map, playoff_team_weeks
            )
            ppg = round(c["total_pts"] / c["games_played"], 2) if c["games_played"] > 0 else 0.0

            mvp_sec_label = (
                f"{c['playoff_pts']:.1f} PO · {c['games_played']} gms"
                if c["playoff_pts"] > 0
                else f"{ppg:.1f} PPG · {c['games_played']} gms"
            )

            leaderboard.append(
                _build_leaderboard_entry(
                    rank=idx,
                    player_id=c["pid"],
                    full_name=player.full_name,
                    default_position=pos,
                    pro_team=player.pro_team or "FA",
                    headshot_url=player.headshot_url,
                    manager_id=p_team.manager_id if p_team else None,
                    manager_name=mgr_name,
                    team_id=p_team.id if p_team else None,
                    team_name=team_name,
                    logo_url=logo_url,
                    primary_value=c["total_pts"],
                    primary_label=f"{c['total_pts']:.1f} pts",
                    secondary_label=mvp_sec_label,
                    starter_points=c["starter_pts"],
                    bench_points=c["bench_pts"],
                    total_points=c["total_pts"],
                    weeks_started=c["weeks_started"],
                    bench_weeks=bench_wks,
                    playoff_points=c["playoff_pts"],
                    high_week=hi_wk,
                    high_week_points=hi_pts,
                    acquisition_label=None,
                    weekly_log=weekly_log,
                )
            )

            if idx == 1:
                mvp_card = {
                    "position": pos,
                    "player_id": c["pid"],
                    "full_name": player.full_name,
                    "pro_team": player.pro_team or "FA",
                    "headshot_url": player.headshot_url,
                    "primary_team_id": p_team.id if p_team else None,
                    "primary_team_name": team_name,
                    "primary_manager_name": mgr_name,
                    "primary_team_logo_url": logo_url,
                    "weighted_score": c["total_pts"],
                    "total_points": c["total_pts"],
                    "playoff_points": c["playoff_pts"],
                    "starter_points": c["starter_pts"],
                    "playoff_starter_points": c["playoff_starter_pts"],
                    "playoff_bonus_points": 0.0,
                    "bench_points": c["bench_pts"],
                    "games_played": c["games_played"],
                    "weeks_started": c["weeks_started"],
                    "bench_weeks": bench_wks,
                    "high_week": hi_wk,
                    "high_week_points": hi_pts,
                    "ppg": ppg,
                    "weekly_log": weekly_log,
                    "leaderboard": leaderboard,
                }

        if mvp_card is not None:
            results.append(mvp_card)

    return results


def _official_week_team_score(matchup: Matchup, week: int, team_id: int) -> float:
    """Return the official matchup score for `(week, team_id)`, supporting multi-week finals."""
    pbsp = matchup.points_by_scoring_period if isinstance(matchup.points_by_scoring_period, dict) else {}
    side_key = "home" if team_id == matchup.home_team_id else "away"
    side_map = pbsp.get(side_key)
    if isinstance(side_map, dict):
        val = side_map.get(str(week))
        if val is None:
            val = side_map.get(week)
        if val is not None:
            try:
                return round(float(val), 2)
            except (TypeError, ValueError):
                pass
    if team_id == matchup.home_team_id:
        return round(float(matchup.home_score or 0.0), 2)
    return round(float(matchup.away_score or 0.0), 2)


def _compute_worst_manager_week(
    season: Season,
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    inferred_pos_map: dict[int, str],
    matchups: list[Matchup],
    lineups_by_week_team: dict[tuple[int, int], list[WeeklyLineup]],
) -> dict[str, Any] | None:
    """Find the single worst lineup-efficiency week (lowest starter %) and return its full lineup."""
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
            official_score = _official_week_team_score(m, m.week, tid)
            # Integrity guardrail: skip corrupt/incomplete weekly_lineups where starter points
            # do not reconcile with the official matchup score (e.g., 24.6 vs 128.18).
            if official_score > 0.0 and abs(actual_starter_sum - official_score) > 2.0:
                continue

            calc_opt, opt_ids = _compute_optimal_lineup(
                entries, season.roster_slots, player_map, inferred_pos_map
            )
            stored_opt_val = float(stored_opt) if stored_opt is not None else 0.0
            optimal_score = round(max(calc_opt, stored_opt_val, actual_starter_sum), 2)

            if optimal_score < 40.0:
                continue

            starter_pct = round(min(100.0, max(0.0, (actual_starter_sum / optimal_score) * 100.0)), 1)
            pts_left = round(max(0.0, optimal_score - actual_starter_sum), 2)
            did_lose = bool(m.winner_team_id == opp_tid)
            would_have_won = bool(did_lose and optimal_score > opp_score)

            sort_key = (starter_pct, -pts_left, 0 if did_lose else 1, m.week)
            if best_sort_key is None or sort_key < best_sort_key:
                mgr = mgr_map.get(team.manager_id)
                formatted_starters = sorted(
                    [_format_lineup_player(wl, player_map, inferred_pos_map, opt_ids) for wl in starters_raw],
                    key=lambda x: (SLOT_SORT_ORDER.get(x["slot_position"], 99), -x["actual_points"]),
                )
                formatted_bench = sorted(
                    [_format_lineup_player(wl, player_map, inferred_pos_map, opt_ids) for wl in bench_raw],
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
    *,
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    inferred_pos_map: dict[int, str],
    rows_by_player: dict[int, list[WeeklyLineup]],
    playoff_team_weeks: set[tuple[int, int]],
    exclude_qb: bool = False,
) -> dict[str, Any] | None:
    """Identify the player with the most non-IR bench points all season + Top 12 leaderboard."""
    candidates: list[tuple[tuple[float, int, float, int], dict[str, Any]]] = []

    for pid, raw_rows in rows_by_player.items():
        pos = inferred_pos_map.get(pid) or _norm_pos(
            player_map[pid].default_position if pid in player_map else None
        )
        if exclude_qb and pos == "QB":
            continue

        deduped = _dedupe_lineups_by_week([wl for wl in raw_rows if wl.week >= 1])
        bench_pts = 0.0
        starter_pts = 0.0
        playoff_bench_pts = 0.0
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
                if (wl.week, wl.team_id) in playoff_team_weeks:
                    playoff_bench_pts += pts
                if pts > best_wk_pts:
                    best_wk_pts = pts
                    best_wk = wl.week

        if bench_pts <= 0.0:
            continue

        primary_tid = (
            max(bench_pts_by_team.items(), key=lambda kv: kv[1])[0]
            if bench_pts_by_team
            else None
        )
        key = (round(bench_pts, 2), bench_weeks, round(best_wk_pts, 2), -pid)
        candidates.append(
            (
                key,
                {
                    "pid": pid,
                    "pos": pos,
                    "deduped": deduped,
                    "primary_tid": primary_tid,
                    "bench_pts": round(bench_pts, 2),
                    "starter_pts": round(starter_pts, 2),
                    "playoff_bench_pts": round(playoff_bench_pts, 2),
                    "bench_weeks": bench_weeks,
                    "best_wk": best_wk,
                    "best_wk_pts": round(max(0.0, best_wk_pts), 2),
                },
            )
        )

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0], reverse=True)
    top_cands = candidates[:LEADERBOARD_LIMIT]

    leaderboard: list[dict[str, Any]] = []
    winner_payload: dict[str, Any] | None = None

    for idx, (_k, c) in enumerate(top_cands, start=1):
        pid = c["pid"]
        player = player_map.get(pid)
        full_name = player.full_name if player else f"Player {pid}"
        pro_team = player.pro_team if player and player.pro_team else "FA"
        headshot = player.headshot_url if player else None
        p_team = team_map.get(c["primary_tid"]) if c["primary_tid"] else None
        p_mgr = mgr_map.get(p_team.manager_id) if p_team else None
        mgr_name = p_mgr.display_name if p_mgr else (p_team.team_name if p_team else "")
        team_name = p_team.team_name if p_team else "League Bench"
        logo_url = _team_logo(p_team, mgr_map)

        weekly_log, wks_started, _, hi_wk, hi_pts = _build_player_weekly_log(
            c["deduped"], team_map, playoff_team_weeks
        )

        leaderboard.append(
            _build_leaderboard_entry(
                rank=idx,
                player_id=pid,
                full_name=full_name,
                default_position=c["pos"],
                pro_team=pro_team,
                headshot_url=headshot,
                manager_id=p_team.manager_id if p_team else None,
                manager_name=mgr_name,
                team_id=p_team.id if p_team else None,
                team_name=team_name,
                logo_url=logo_url,
                primary_value=c["bench_pts"],
                primary_label=f"{c['bench_pts']:.1f} bn",
                secondary_label=f"{c['bench_weeks']} wks · Hi {c['best_wk_pts']:.1f}",
                starter_points=c["starter_pts"],
                bench_points=c["bench_pts"],
                total_points=round(c["starter_pts"] + c["bench_pts"], 2),
                weeks_started=wks_started,
                bench_weeks=c["bench_weeks"],
                playoff_points=c["playoff_bench_pts"],
                high_week=hi_wk,
                high_week_points=hi_pts,
                acquisition_label=None,
                weekly_log=weekly_log,
            )
        )

        if idx == 1:
            winner_payload = {
                "player_id": pid,
                "full_name": full_name,
                "default_position": c["pos"],
                "pro_team": pro_team,
                "headshot_url": headshot,
                "primary_team_id": p_team.id if p_team else None,
                "primary_team_name": team_name,
                "primary_manager_name": mgr_name,
                "primary_team_logo_url": logo_url,
                "bench_points": c["bench_pts"],
                "starter_points": c["starter_pts"],
                "weeks_started": wks_started,
                "bench_weeks": c["bench_weeks"],
                "best_bench_week": c["best_wk"],
                "best_bench_week_points": c["best_wk_pts"],
                "high_week": hi_wk,
                "high_week_points": hi_pts,
                "weekly_log": weekly_log,
                "leaderboard": leaderboard,
            }

    return winner_payload



def _compute_best_keeper(
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    inferred_pos_map: dict[int, str],
    rows_by_player: dict[int, list[WeeklyLineup]],
    draft_picks: list[DraftPick],
    playoff_team_weeks: set[tuple[int, int]],
) -> dict[str, Any] | None:
    """Identify the best keeper of the season with Top 12 leaderboard & game logs."""
    keepers = [dp for dp in draft_picks if dp.is_keeper]
    if not keepers:
        return None

    candidates: list[tuple[tuple[float, float, float, int, int], dict[str, Any]]] = []

    for dp in keepers:
        team = team_map.get(dp.team_id)
        if not team:
            continue
        deduped = _dedupe_lineups_by_week(
            [wl for wl in rows_by_player.get(dp.player_id, []) if wl.week >= 1]
        )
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

        playoff_bonus = round(max(0.0, playoff_starter_pts) * PLAYOFF_BONUS_RATE, 2)
        weighted_score = round(
            (starter_pts * STARTER_WEIGHT) + playoff_bonus + (bench_pts * BENCH_WEIGHT),
            2,
        )

        key = (
            weighted_score,
            round(starter_pts, 2),
            round(total_pts, 2),
            dp.round,
            -dp.player_id,
        )
        candidates.append(
            (
                key,
                {
                    "dp": dp,
                    "team": team,
                    "deduped": deduped,
                    "total_pts": round(total_pts, 2),
                    "starter_pts": round(starter_pts, 2),
                    "playoff_starter_pts": round(playoff_starter_pts, 2),
                    "playoff_bonus": playoff_bonus,
                    "bench_pts": round(bench_pts, 2),
                    "weighted_score": weighted_score,
                    "weeks_started": weeks_started,
                    "games_played": games_played,
                },
            )
        )

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0], reverse=True)
    top_cands = candidates[:LEADERBOARD_LIMIT]

    leaderboard: list[dict[str, Any]] = []
    winner_payload: dict[str, Any] | None = None

    for idx, (_k, c) in enumerate(top_cands, start=1):
        dp = c["dp"]
        team = c["team"]
        player = player_map.get(dp.player_id)
        mgr = mgr_map.get(team.manager_id)
        pos = inferred_pos_map.get(dp.player_id) or _norm_pos(
            player.default_position if player else None
        )
        full_name = player.full_name if player else f"Player {dp.player_id}"
        pro_team = player.pro_team if player and player.pro_team else "FA"
        headshot = player.headshot_url if player else None
        mgr_name = mgr.display_name if mgr else team.team_name
        logo_url = _team_logo(team, mgr_map)

        weekly_log, _, bench_wks, hi_wk, hi_pts = _build_player_weekly_log(
            c["deduped"], team_map, playoff_team_weeks, acquisition_week=1
        )
        ppg = round(c["total_pts"] / c["games_played"], 2) if c["games_played"] > 0 else 0.0

        keeper_sec_label = (
            f"Rd {dp.round} · {c['playoff_starter_pts']:.1f} PO"
            if c["playoff_starter_pts"] > 0
            else f"Rd {dp.round} · {c['weeks_started']} st"
        )

        leaderboard.append(
            _build_leaderboard_entry(
                rank=idx,
                player_id=dp.player_id,
                full_name=full_name,
                default_position=pos,
                pro_team=pro_team,
                headshot_url=headshot,
                manager_id=team.manager_id,
                manager_name=mgr_name,
                team_id=team.id,
                team_name=team.team_name,
                logo_url=logo_url,
                primary_value=c["starter_pts"],
                primary_label=f"{c['starter_pts']:.1f} pts",
                secondary_label=keeper_sec_label,
                starter_points=c["starter_pts"],
                bench_points=c["bench_pts"],
                total_points=c["total_pts"],
                weeks_started=c["weeks_started"],
                bench_weeks=bench_wks,
                playoff_points=c["playoff_starter_pts"],
                high_week=hi_wk,
                high_week_points=hi_pts,
                acquisition_label=f"Rd {dp.round} Keeper",
                weekly_log=weekly_log,
            )
        )

        if idx == 1:
            winner_payload = {
                "player_id": dp.player_id,
                "full_name": full_name,
                "default_position": pos,
                "pro_team": pro_team,
                "headshot_url": headshot,
                "team_id": team.id,
                "team_name": team.team_name,
                "manager_id": team.manager_id,
                "manager_name": mgr_name,
                "team_logo_url": logo_url,
                "kept_round": dp.round,
                "kept_overall_pick": dp.overall_pick,
                "total_points": c["total_pts"],
                "starter_points": c["starter_pts"],
                "playoff_starter_points": c["playoff_starter_pts"],
                "playoff_bonus_points": c["playoff_bonus"],
                "bench_points": c["bench_pts"],
                "weighted_score": c["weighted_score"],
                "weeks_started": c["weeks_started"],
                "bench_weeks": bench_wks,
                "high_week": hi_wk,
                "high_week_points": hi_pts,
                "ppg": ppg,
                "weekly_log": weekly_log,
                "leaderboard": leaderboard,
            }

    return winner_payload



def _compute_avatar_last_airbender(
    season: Season,
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    inferred_pos_map: dict[int, str],
    matchups: list[Matchup],
    lineups_by_week_team: dict[tuple[int, int], list[WeeklyLineup]],
    rows_by_player: dict[int, list[WeeklyLineup]],
    playoff_team_weeks: set[tuple[int, int]],
) -> dict[str, Any] | None:
    """Crown 'Avatar: The Last Airbender Player of the Year' — biggest playoff vanishing act.

    Considers Playoff rounds only (`WINNERS_BRACKET` & `WINNERS_CONSOLATION_LADDER`,
    with fallback `week > regular_season_weeks` when explicit playoff types are absent;
    Toilet Bowl `LOSERS_CONSOLATION_LADDER` and `REGULAR` games are always excluded).
    Evaluates every starter on a LOSING team whose actual points fell short of a positive
    projection (`projected_points > 0` and `actual_points < projected_points`), ranked by
    largest shortfall (`projected_points - actual_points`) descending.
    """
    playoff_matchups = [
        m
        for m in matchups
        if m.is_completed
        and not m.is_tie
        and m.away_team_id is not None
        and m.winner_team_id is not None
        and m.matchup_type in ("WINNERS_BRACKET", "WINNERS_CONSOLATION_LADDER")
    ]

    if not playoff_matchups:
        reg_weeks = int(season.regular_season_weeks or 14)
        playoff_matchups = [
            m
            for m in matchups
            if m.is_completed
            and not m.is_tie
            and m.away_team_id is not None
            and m.winner_team_id is not None
            and m.week > reg_weeks
            and m.matchup_type != "LOSERS_CONSOLATION_LADDER"
        ]

    if not playoff_matchups:
        return None

    candidates: list[tuple[tuple[float, float, float, int, int, int], dict[str, Any]]] = []
    seen_starter_weeks: set[tuple[int, int, int]] = set()

    for m in playoff_matchups:
        if m.winner_team_id == m.home_team_id:
            losing_tid = m.away_team_id
            opp_tid = m.home_team_id
            team_score = round(float(m.away_score or 0.0), 2)
            opp_score = round(float(m.home_score or 0.0), 2)
        elif m.winner_team_id == m.away_team_id:
            losing_tid = m.home_team_id
            opp_tid = m.away_team_id
            team_score = round(float(m.home_score or 0.0), 2)
            opp_score = round(float(m.away_score or 0.0), 2)
        else:
            continue

        if losing_tid is None or losing_tid not in team_map:
            continue

        losing_team = team_map[losing_tid]
        opp_team = team_map.get(opp_tid) if opp_tid is not None else None
        loss_margin = round(max(0.0, opp_score - team_score), 2)
        is_wb = 1 if m.matchup_type == "WINNERS_BRACKET" else 0

        for wk in _extract_matchup_scoring_periods(m):
            entries = lineups_by_week_team.get((wk, losing_tid), [])
            round_label = _playoff_round_label(season, wk, m.matchup_type)
            for wl in entries:
                if not wl.is_starter:
                    continue
                dedupe_key = (wk, losing_tid, wl.player_id)
                if dedupe_key in seen_starter_weeks:
                    continue
                proj = round(float(wl.projected_points or 0.0), 2)
                actual = round(float(wl.actual_points or 0.0), 2)
                if proj <= 0.0 or actual >= proj:
                    continue

                shortfall = round(proj - actual, 2)
                if shortfall <= 0.0:
                    continue

                seen_starter_weeks.add(dedupe_key)
                rank_key = (shortfall, proj, -actual, is_wb, wk, -wl.player_id)
                candidates.append(
                    (
                        rank_key,
                        {
                            "wl": wl,
                            "week": wk,
                            "round_label": round_label,
                            "team": losing_team,
                            "opp_name": opp_team.team_name if opp_team else "Opponent",
                            "team_score": team_score,
                            "opp_score": opp_score,
                            "loss_margin": loss_margin,
                            "proj": proj,
                            "actual": actual,
                            "shortfall": shortfall,
                        },
                    )
                )

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0], reverse=True)
    top_cands = candidates[:LEADERBOARD_LIMIT]

    weekly_log_cache: dict[int, list[dict[str, Any]]] = {}
    leaderboard: list[dict[str, Any]] = []
    winner_payload: dict[str, Any] | None = None

    for idx, (_rk, c) in enumerate(top_cands, start=1):
        wl: WeeklyLineup = c["wl"]
        pid = wl.player_id
        player = player_map.get(pid)
        team: Team = c["team"]
        mgr = mgr_map.get(team.manager_id)
        pos = inferred_pos_map.get(pid) or _norm_pos(
            player.default_position if player else wl.slot_position
        )
        full_name = player.full_name if player else f"Player {pid}"
        pro_team = player.pro_team if player and player.pro_team else "FA"
        headshot = player.headshot_url if player else None
        mgr_name = mgr.display_name if mgr else team.team_name
        logo_url = _team_logo(team, mgr_map)

        if pid not in weekly_log_cache:
            w_log, _, _, _, _ = _build_player_weekly_log(
                rows_by_player.get(pid, []), team_map, playoff_team_weeks
            )
            weekly_log_cache[pid] = w_log

        entry = {
            "rank": idx,
            "player_id": pid,
            "full_name": full_name,
            "default_position": pos,
            "pro_team": pro_team,
            "headshot_url": headshot,
            "slot_position": str(wl.slot_position or pos),
            "manager_id": team.manager_id,
            "manager_name": mgr_name,
            "team_id": team.id,
            "team_name": team.team_name,
            "logo_url": logo_url,
            "week": c["week"],
            "playoff_round_label": c["round_label"],
            "projected_points": c["proj"],
            "actual_points": c["actual"],
            "points_shortfall": c["shortfall"],
            "team_score": c["team_score"],
            "opponent_team_name": c["opp_name"],
            "opponent_score": c["opp_score"],
            "loss_margin": c["loss_margin"],
            "weekly_log": weekly_log_cache[pid],
        }
        leaderboard.append(entry)

        if idx == 1:
            winner_payload = {
                k: v for k, v in entry.items() if k != "rank"
            }
            winner_payload["leaderboard"] = leaderboard

    return winner_payload


def _extract_snapshot_played_map(
    session: Session,
    season_year: int,
    candidate_wk_pids: set[tuple[int, int]],
) -> dict[tuple[int, int], bool]:
    """Inspect archived ESPN snapshots for `(week, player_id)` to prove whether a 0-pt starter played.

    Checks ESPN Stat ID `"210"` (Games Played) and non-empty `statSourceId == 0` stat dicts
    so players who suited up and got injured in-game (`210 >= 1`, even with `0.0` fantasy pts
    and a post-game `OUT`/`IR` tag) are NEVER falsely flagged as Taco starts.
    """
    if not candidate_wk_pids:
        return {}

    target_pids = {pid for _wk, pid in candidate_wk_pids}
    played_map: dict[tuple[int, int], bool] = {}

    snaps = (
        session.query(RawEspnSnapshot)
        .filter(
            RawEspnSnapshot.season_year == season_year,
            RawEspnSnapshot.view_name.in_(["mBoxscore", "mCombined"]),
        )
        .all()
    )
    for snap in snaps:
        payload = snap.payload if isinstance(snap.payload, dict) else {}
        entries_iter: list[dict[str, Any]] = []
        for t_obj in payload.get("teams") or []:
            entries_iter.extend((t_obj.get("roster") or {}).get("entries") or [])
        for m_obj in payload.get("schedule") or []:
            for side in ("home", "away"):
                s_obj = m_obj.get(side) or {}
                for r_key in ("rosterForCurrentScoringPeriod", "rosterForMatchupPeriod"):
                    entries_iter.extend((s_obj.get(r_key) or {}).get("entries") or [])

        for entry in entries_iter:
            p_obj = (entry.get("playerPoolEntry") or {}).get("player") or entry.get("player") or {}
            pid = p_obj.get("id") or entry.get("playerId")
            if pid not in target_pids:
                continue
            for st in p_obj.get("stats") or []:
                if st.get("statSourceId") != 0:
                    continue
                if st.get("statSplitTypeId") not in (None, 1):
                    continue
                sp = st.get("scoringPeriodId")
                if not isinstance(sp, int):
                    continue
                key = (sp, int(pid))
                if key not in candidate_wk_pids:
                    continue
                raw_s = st.get("stats") or {}
                did_play = bool(float(raw_s.get("210") or 0.0) > 0.0 or len(raw_s) > 0)
                if did_play:
                    played_map[key] = True
                elif key not in played_map:
                    played_map[key] = False

    return played_map


def _compute_taco_award(
    session: Session,
    season: Season,
    teams: list[Team],
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    inferred_pos_map: dict[int, str],
    matchups: list[Matchup],
    lineups_by_week_team: dict[tuple[int, int], list[WeeklyLineup]],
) -> dict[str, Any] | None:
    """Crown 'The Taco Award' — manager who forgot to set their lineup the most.

    Evaluates completed REGULAR & WINNERS_BRACKET non-bye matchups using high-precision
    guardrails so healthy 0-pt duds are NEVER flagged:
      1. EMPTY_SLOT: `0 < starter_count < expected_starters`, where
         `expected_starters = min(required_roster_slots, modal_team_starter_count)`.
      2. OUT / IR / SUSP: starter with `actual_points == 0` AND explicit
         `injury_status in ("OUT", "INJURY_RESERVE", "SUSPENSION")` AND
         (when `season_has_projections`) `projected_points == 0`.
      3. BYE / INACTIVE: ONLY when `season_has_projections` (>= 50% of completed
         starters have `projected_points > 0`): starter with `actual_points == 0`,
         `projected_points == 0`, and no recorded boxscore stats.
    Returns `None` if zero Taco incidents occurred across the entire league.
    """
    if not teams:
        return None

    # 1. Collect all completed REGULAR & WINNERS_BRACKET non-bye (week, team_id) contexts
    team_week_ctx: dict[tuple[int, int], dict[str, Any]] = {}
    for m in matchups:
        if (
            not m.is_completed
            or m.away_team_id is None
            or m.matchup_type not in ("REGULAR", "WINNERS_BRACKET")
        ):
            continue
        is_playoff = m.matchup_type == "WINNERS_BRACKET"
        h_pts = round(float(m.home_score or 0.0), 2)
        a_pts = round(float(m.away_score or 0.0), 2)
        h_team = team_map.get(m.home_team_id)
        a_team = team_map.get(m.away_team_id)

        if m.is_tie:
            h_res, a_res = "TIE", "TIE"
        elif m.winner_team_id == m.home_team_id:
            h_res, a_res = "WIN", "LOSS"
        elif m.winner_team_id == m.away_team_id:
            h_res, a_res = "LOSS", "WIN"
        else:
            h_res = "WIN" if h_pts > a_pts else ("LOSS" if h_pts < a_pts else "TIE")
            a_res = "WIN" if a_pts > h_pts else ("LOSS" if a_pts < h_pts else "TIE")

        for wk in _extract_matchup_scoring_periods(m):
            team_week_ctx[(wk, m.home_team_id)] = {
                "week": wk,
                "is_playoff": is_playoff,
                "opp_name": a_team.team_name if a_team else None,
                "team_score": h_pts,
                "official_wk_score": _official_week_team_score(m, wk, m.home_team_id),
                "opp_score": a_pts,
                "result": h_res,
            }
            team_week_ctx[(wk, m.away_team_id)] = {
                "week": wk,
                "is_playoff": is_playoff,
                "opp_name": h_team.team_name if h_team else None,
                "team_score": a_pts,
                "official_wk_score": _official_week_team_score(m, wk, m.away_team_id),
                "opp_score": h_pts,
                "result": a_res,
            }

    if not team_week_ctx:
        return None

    # 2. Filter out corrupt/incomplete team-weeks (where starter actual points fail to reconcile
    #    with official matchup scores) and measure per-week & per-position projection coverage.
    valid_team_week_ctx: dict[tuple[int, int], dict[str, Any]] = {}
    week_total_starters: Counter[int] = Counter()
    week_proj_starters: Counter[int] = Counter()
    pos_total_starters: Counter[str] = Counter()
    pos_proj_starters: Counter[str] = Counter()
    starter_count_hist: Counter[int] = Counter()
    week_team_starter_counts: dict[int, list[int]] = defaultdict(list)

    for (wk, tid), ctx in team_week_ctx.items():
        entries = lineups_by_week_team.get((wk, tid), [])
        starters_by_pid_scan: dict[int, WeeklyLineup] = {}
        for wl in entries:
            if wl.is_starter:
                starters_by_pid_scan[wl.player_id] = wl
        if not starters_by_pid_scan:
            continue
        starter_pts_sum = round(
            sum(float(wl.actual_points or 0.0) for wl in starters_by_pid_scan.values()), 2
        )
        official_wk_score = float(ctx.get("official_wk_score") or 0.0)
        # Integrity guardrail: if weekly_lineups starters don't match official matchup score,
        # the week's lineup data is incomplete/corrupt -> exclude from Taco Award completely!
        if official_wk_score > 0.0 and abs(starter_pts_sum - official_wk_score) > 2.0:
            continue

        valid_team_week_ctx[(wk, tid)] = ctx
        cnt = len(starters_by_pid_scan)
        starter_count_hist[cnt] += 1
        week_team_starter_counts[wk].append(cnt)
        for pid, wl in starters_by_pid_scan.items():
            p_obj = player_map.get(pid)
            pos = inferred_pos_map.get(pid) or _norm_pos(
                p_obj.default_position if p_obj else wl.slot_position
            )
            week_total_starters[wk] += 1
            pos_total_starters[pos] += 1
            if float(wl.projected_points or 0.0) > 0.0:
                week_proj_starters[wk] += 1
                pos_proj_starters[pos] += 1

    if not valid_team_week_ctx or sum(week_total_starters.values()) == 0:
        return None
    team_week_ctx = valid_team_week_ctx

    # Require >= 80% projection coverage in that specific week AND >= 75% for that position
    # before trusting projected_points == 0.0 as a BYE / INACTIVE signal.
    week_has_projections: dict[int, bool] = {
        wk: (week_total_starters[wk] > 0 and (week_proj_starters[wk] / week_total_starters[wk]) >= 0.80)
        for wk in week_total_starters
    }
    pos_has_projections: dict[str, bool] = {
        pos: (pos_total_starters[pos] > 0 and (pos_proj_starters[pos] / pos_total_starters[pos]) >= 0.75)
        for pos in pos_total_starters
    }

    slots = season.roster_slots or {}
    req_slot_counts: dict[str, int] = {
        "QB": _get_slot_count(slots, "QB", 0, default=0),
        "RB": _get_slot_count(slots, "RB", 2, default=0),
        "WR": _get_slot_count(slots, "WR", 4, default=0),
        "TE": _get_slot_count(slots, "TE", 6, default=0),
        "FLEX": _get_slot_count(slots, "FLEX", 23, default=0),
        "OP": _get_slot_count(slots, "OP", "SUPERFLEX", 7, default=0),
        "D/ST": _get_slot_count(slots, "D/ST", "DST", 16, default=0),
        "K": _get_slot_count(slots, "K", 17, default=0),
    }
    required_roster_slots = sum(req_slot_counts.values())
    modal_starters = (
        max(starter_count_hist.items(), key=lambda kv: (kv[1], kv[0]))[0]
        if starter_count_hist
        else 0
    )
    expected_starters = (
        min(required_roster_slots, modal_starters)
        if required_roster_slots > 0
        else modal_starters
    )

    # Guard EMPTY_SLOT against partially-ingested weeks: only enforce EMPTY_SLOT in weeks
    # where at least 75% of teams (or >= 1 other team in a 2-team league) filled all starter slots.
    week_has_complete_lineups: dict[int, bool] = {}
    for wk, counts in week_team_starter_counts.items():
        if expected_starters <= 0 or not counts:
            week_has_complete_lineups[wk] = False
        else:
            full_teams = sum(1 for c in counts if c >= expected_starters)
            min_ratio = 0.50 if len(counts) <= 2 else 0.75
            week_has_complete_lineups[wk] = (full_teams / len(counts)) >= min_ratio

    # Pre-scan 0-pt starters lacking an explicit `games_played` flag against archived ESPN snapshots
    # so in-game injuries (stat "210" == 1.0) on already-ingested DB rows are NEVER flagged.
    zero_pt_candidates: set[tuple[int, int]] = set()
    for wk, tid in team_week_ctx:
        for wl in lineups_by_week_team.get((wk, tid), []):
            if wl.is_starter and round(float(wl.actual_points or 0.0), 2) == 0.0:
                ws = wl.weekly_stats if isinstance(wl.weekly_stats, dict) else {}
                if ws.get("games_played") is None:
                    zero_pt_candidates.add((wk, wl.player_id))

    snap_played_map = _extract_snapshot_played_map(
        session, season.season_year, zero_pt_candidates
    )

    incidents_by_team: dict[int, list[dict[str, Any]]] = defaultdict(list)
    inj_reason_map = {
        "INJURY_RESERVE": ("IR", "On IR"),
        "OUT": ("OUT", "Ruled Out"),
        "SUSPENSION": ("SUSP", "Suspended"),
    }

    # 3. Scan every completed team-week for Taco incidents
    for (wk, tid), ctx in sorted(team_week_ctx.items()):
        if tid not in team_map:
            continue
        entries = lineups_by_week_team.get((wk, tid), [])
        starters_by_pid: dict[int, WeeklyLineup] = {}
        for wl in entries:
            if wl.is_starter:
                starters_by_pid[wl.player_id] = wl
        if not starters_by_pid:
            continue

        # 3a. Empty starter slots (exclude strategic empty slots in matchups the team WON,
        # and exclude weeks with incomplete league-wide lineup ingestion)
        if (
            expected_starters > 0
            and week_has_complete_lineups.get(wk, False)
            and len(starters_by_pid) < expected_starters
            and ctx["result"] != "WIN"
        ):
            missing_n = expected_starters - len(starters_by_pid)
            filled_slots: Counter[str] = Counter()
            for wl in starters_by_pid.values():
                s_norm = _norm_pos(wl.slot_position)
                if s_norm in ("RB/WR/TE", "WR/TE", "RB/WR"):
                    s_norm = "FLEX"
                filled_slots[s_norm] += 1

            missing_slot_names: list[str] = []
            for slot_name in ("QB", "RB", "WR", "TE", "FLEX", "OP", "D/ST", "K"):
                deficit = req_slot_counts.get(slot_name, 0) - filled_slots.get(slot_name, 0)
                while deficit > 0 and len(missing_slot_names) < missing_n:
                    missing_slot_names.append(slot_name)
                    deficit -= 1
            while len(missing_slot_names) < missing_n:
                missing_slot_names.append("FLEX")

            for mslot in missing_slot_names:
                incidents_by_team[tid].append(
                    {
                        "week": wk,
                        "is_playoff": ctx["is_playoff"],
                        "player_id": None,
                        "player_name": f"Empty {mslot} Slot",
                        "default_position": mslot,
                        "headshot_url": None,
                        "slot_position": mslot,
                        "reason": "EMPTY_SLOT",
                        "reason_label": "Empty Slot",
                        "projected_points": 0.0,
                        "actual_points": 0.0,
                        "opponent_team_name": ctx["opp_name"],
                        "team_score": ctx["team_score"],
                        "opponent_score": ctx["opp_score"],
                        "result": ctx["result"],
                    }
                )

        # 3b. OUT / IR / SUSP and BYE / INACTIVE starts (ultra-conservative: zero false positives!)
        wk_has_proj = week_has_projections.get(wk, False)
        for pid, wl in starters_by_pid.items():
            act = round(float(wl.actual_points or 0.0), 2)
            if act != 0.0:
                continue
            proj = round(float(wl.projected_points or 0.0), 2)
            stats = wl.weekly_stats if isinstance(wl.weekly_stats, dict) else {}
            inj_status = str(stats.get("injury_status") or "").strip().upper()
            injured = bool(stats.get("injured", False))
            has_game_started = stats.get("has_game_started")
            games_played_flag = stats.get("games_played")
            has_actual_stats_flag = stats.get("has_actual_game_stats")
            has_boxscore = any(
                float(stats.get(k) or 0.0) != 0.0
                for k in (
                    "touchdowns",
                    "passing_yards",
                    "rushing_yards",
                    "receiving_yards",
                    "receptions",
                )
            )

            # NEVER flag a player who suited up and played snaps (in-game injury or healthy dud!)
            if games_played_flag is not None and int(games_played_flag) >= 1:
                continue
            if has_actual_stats_flag is True or has_boxscore or snap_played_map.get((wk, pid)) is True:
                continue

            player = player_map.get(pid)
            pos = inferred_pos_map.get(pid) or _norm_pos(
                player.default_position if player else wl.slot_position
            )
            pos_has_proj = pos_has_projections.get(pos, False)

            # Positive proof the player did NOT suit up in this week's game
            proven_dnp = (
                (games_played_flag is not None and int(games_played_flag) == 0)
                or (snap_played_map.get((wk, pid)) is False)
                or (has_game_started is False)
            )

            # NFL D/STs cannot be injured/suspended/inactive; they can ONLY be a Taco start
            # if started during their NFL bye week (Weeks 5-14) with 0.0 projection.
            if pos == "D/ST":
                if 5 <= wk <= 14 and wk_has_proj and pos_has_proj and proj == 0.0:
                    reason_pair: tuple[str, str] | None = ("BYE", "On Bye")
                else:
                    reason_pair = None
            else:
                reason_pair = None
                if inj_status in inj_reason_map:
                    # Guard against retroactive end-of-season ESPN injury tags on completed seasons:
                    # require proj == 0.0 when week has projections, AND if week lacks projections
                    # in a completed season, require positive DNP proof!
                    if wk_has_proj:
                        if proj == 0.0:
                            reason_pair = inj_reason_map[inj_status]
                    elif proven_dnp or not season.is_completed:
                        reason_pair = inj_reason_map[inj_status]
                elif wk_has_proj and pos_has_proj and proj == 0.0:
                    if not injured and has_game_started is not True and 5 <= wk <= 14:
                        reason_pair = ("BYE", "On Bye")
                    elif proven_dnp or injured:
                        reason_pair = ("INACTIVE", "0.0 Proj · DNP")

            if reason_pair is None:
                continue

            incidents_by_team[tid].append(
                {
                    "week": wk,
                    "is_playoff": ctx["is_playoff"],
                    "player_id": pid,
                    "player_name": player.full_name if player else f"Player {pid}",
                    "default_position": pos,
                    "headshot_url": player.headshot_url if player else None,
                    "slot_position": str(wl.slot_position or pos),
                    "reason": reason_pair[0],
                    "reason_label": reason_pair[1],
                    "projected_points": proj,
                    "actual_points": act,
                    "opponent_team_name": ctx["opp_name"],
                    "team_score": ctx["team_score"],
                    "opponent_score": ctx["opp_score"],
                    "result": ctx["result"],
                }
            )

    if not any(incidents_by_team.values()):
        return None

    # 4. Build full league leaderboard ranked #1 (Biggest Taco) -> #N (Cleanest Lineups)
    ranked_rows: list[dict[str, Any]] = []
    for team in teams:
        mgr = mgr_map.get(team.manager_id)
        incs = sorted(
            incidents_by_team.get(team.id, []),
            key=lambda x: (x["week"], SLOT_SORT_ORDER.get(x["slot_position"], 99), x["player_name"]),
        )
        total_inc = len(incs)
        weeks_aff = len({x["week"] for x in incs})
        empty_cnt = sum(1 for x in incs if x["reason"] == "EMPTY_SLOT")
        out_ir_cnt = sum(1 for x in incs if x["reason"] in ("OUT", "IR", "SUSP"))
        bye_inact_cnt = sum(1 for x in incs if x["reason"] in ("BYE", "INACTIVE"))
        losses_cnt = len({x["week"] for x in incs if x["result"] == "LOSS"})

        ranked_rows.append(
            {
                "manager_id": team.manager_id,
                "manager_name": mgr.display_name if mgr else team.team_name,
                "team_id": team.id,
                "team_name": team.team_name,
                "logo_url": _team_logo(team, mgr_map),
                "total_incidents": total_inc,
                "weeks_affected": weeks_aff,
                "empty_slots": empty_cnt,
                "out_ir_starts": out_ir_cnt,
                "bye_inactive_starts": bye_inact_cnt,
                "losses_with_taco": losses_cnt,
                "wins": int(team.wins or 0),
                "losses": int(team.losses or 0),
                "ties": int(team.ties or 0),
                "final_standing": team.final_standing,
                "incidents": incs,
                "_pf": float(team.points_for or 0.0),
            }
        )

    ranked_rows.sort(
        key=lambda r: (
            -r["total_incidents"],
            -r["weeks_affected"],
            -r["losses_with_taco"],
            r["_pf"],
            r["team_id"],
        )
    )

    leaderboard: list[dict[str, Any]] = []
    for idx, row in enumerate(ranked_rows, start=1):
        entry = {k: v for k, v in row.items() if k != "_pf"}
        entry["rank"] = idx
        leaderboard.append(entry)

    winner = {k: v for k, v in leaderboard[0].items() if k != "rank"}
    winner["leaderboard"] = leaderboard
    return winner


def _compute_best_loser(
    season: Season,
    teams: list[Team],
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    matchups: list[Matchup],
    earnings: list[EarningsLedger],
) -> dict[str, Any] | None:
    """Crown 'Best Loser' — manager with the most WEEKLY_HIGH_SCORE_LOSS awards.

    Uses `earnings_ledger` (`WEEKLY_HIGH_SCORE_LOSS`) when weekly bounty ledger rows exist,
    falling back to deriving weekly highest losing score from completed regular-season
    matchups when no weekly bounty ledger entries exist for the season.
    """
    if not teams:
        return None

    # Map (week, team_id) -> (team_score, opp_name, opp_score) for receipt enrichment
    week_match_scores: dict[tuple[int, int], tuple[float, str | None, float | None]] = {}
    for m in matchups:
        if not m.is_completed or m.away_team_id is None:
            continue
        h_pts = round(float(m.home_score or 0.0), 2)
        a_pts = round(float(m.away_score or 0.0), 2)
        h_team = team_map.get(m.home_team_id)
        a_team = team_map.get(m.away_team_id)
        week_match_scores[(m.week, m.home_team_id)] = (
            h_pts,
            a_team.team_name if a_team else None,
            a_pts,
        )
        week_match_scores[(m.week, m.away_team_id)] = (
            a_pts,
            h_team.team_name if h_team else None,
            h_pts,
        )

    has_any_weekly_bounty_ledger = any(
        e.entry_type in ("WEEKLY_HIGH_SCORE", "WEEKLY_HIGH_SCORE_LOSS") and e.week is not None
        for e in earnings
    )
    high_loss_entries = [
        e
        for e in earnings
        if e.entry_type == "WEEKLY_HIGH_SCORE_LOSS" and e.week is not None
    ]

    receipts_by_team: dict[int, list[dict[str, Any]]] = defaultdict(list)

    if has_any_weekly_bounty_ledger:
        for e in high_loss_entries:
            wk = int(e.week or 0)
            m_info = week_match_scores.get((wk, e.team_id))
            desc_pts = _extract_points_from_desc(e.description)
            pts = m_info[0] if (m_info is not None and m_info[0] > 0.0) else round(desc_pts, 2)
            opp_name = m_info[1] if m_info is not None else None
            opp_pts = m_info[2] if m_info is not None else None
            loss_margin = (
                round(max(0.0, opp_pts - pts), 2)
                if opp_pts is not None
                else None
            )
            receipts_by_team[e.team_id].append(
                {
                    "week": wk,
                    "points": round(pts, 2),
                    "opponent_team_name": opp_name,
                    "opponent_points": opp_pts,
                    "loss_margin": loss_margin,
                    "amount": round(float(e.amount or 0.0), 2),
                }
            )
    else:
        reg_by_week: dict[int, list[Matchup]] = defaultdict(list)
        for m in matchups:
            if m.matchup_type == "REGULAR" and m.is_completed and m.away_team_id is not None and not m.is_tie:
                reg_by_week[m.week].append(m)
        hl_amt = float(season.weekly_high_score_loss_payout or 10.0)
        for wk, wk_matches in sorted(reg_by_week.items()):
            loser_scores: list[tuple[int, float]] = []
            for m in wk_matches:
                h_pts = round(float(m.home_score or 0.0), 2)
                a_pts = round(float(m.away_score or 0.0), 2)
                if h_pts < a_pts:
                    loser_scores.append((m.home_team_id, h_pts))
                elif a_pts < h_pts and m.away_team_id is not None:
                    loser_scores.append((m.away_team_id, a_pts))
            if not loser_scores:
                continue
            top_loser = max(s for _, s in loser_scores)
            if top_loser <= 0.0:
                continue
            winners = [tid for tid, s in loser_scores if s == top_loser]
            for tid in winners:
                m_info = week_match_scores.get((wk, tid))
                opp_name = m_info[1] if m_info is not None else None
                opp_pts = m_info[2] if m_info is not None else None
                loss_margin = (
                    round(max(0.0, opp_pts - top_loser), 2)
                    if opp_pts is not None
                    else None
                )
                receipts_by_team[tid].append(
                    {
                        "week": wk,
                        "points": top_loser,
                        "opponent_team_name": opp_name,
                        "opponent_points": opp_pts,
                        "loss_margin": loss_margin,
                        "amount": round(hl_amt / len(winners), 2),
                    }
                )

    if not any(receipts_by_team.values()):
        return None

    ranked_rows: list[dict[str, Any]] = []
    for team in teams:
        mgr = mgr_map.get(team.manager_id)
        recs = sorted(receipts_by_team.get(team.id, []), key=lambda r: r["week"])
        cnt = len(recs)
        total_cash = round(sum(r["amount"] for r in recs), 2)
        total_pts = round(sum(r["points"] for r in recs), 2)
        avg_pts = round(total_pts / cnt, 2) if cnt > 0 else 0.0
        best_rec = max(recs, key=lambda r: (r["points"], -r["week"])) if recs else None
        hi_wk = best_rec["week"] if best_rec else 0
        hi_pts = best_rec["points"] if best_rec else 0.0

        ranked_rows.append(
            {
                "manager_id": team.manager_id,
                "manager_name": mgr.display_name if mgr else team.team_name,
                "team_id": team.id,
                "team_name": team.team_name,
                "logo_url": _team_logo(team, mgr_map),
                "high_loss_count": cnt,
                "total_cash_won": total_cash,
                "avg_loss_points": avg_pts,
                "highest_loss_week": hi_wk,
                "highest_loss_points": hi_pts,
                "wins": int(team.wins or 0),
                "losses": int(team.losses or 0),
                "ties": int(team.ties or 0),
                "final_standing": team.final_standing,
                "receipts": recs,
                "_total_pts": total_pts,
            }
        )

    ranked_rows.sort(
        key=lambda r: (
            -r["high_loss_count"],
            -r["_total_pts"],
            -r["highest_loss_points"],
            r["team_id"],
        )
    )

    leaderboard: list[dict[str, Any]] = []
    for idx, row in enumerate(ranked_rows, start=1):
        entry = {k: v for k, v in row.items() if k != "_total_pts"}
        entry["rank"] = idx
        leaderboard.append(entry)

    winner = {k: v for k, v in leaderboard[0].items() if k != "rank"}
    winner["leaderboard"] = leaderboard
    return winner


def _compute_season_luck_accolades(
    teams: list[Team],
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    matchups: list[Matchup],
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Compute Regular-Season Luckiest Team and Unluckiest Team via Actual vs. Weekly Median Record.

    Follows the exact `db/AGENTS.md` §4.2 weekly median rule across completed non-bye
    `REGULAR` matchups:
      - `score > weekly_median` -> Median WIN
      - `score < weekly_median` -> Median LOSS
      - `score == weekly_median` -> Median TIE
    Returns `(luckiest_team, unluckiest_team)` both carrying the shared `#1 Luckiest -> #N Unluckiest`
    `leaderboard`.
    """
    if not teams:
        return None, None

    reg_by_week: dict[int, list[Matchup]] = defaultdict(list)
    for m in matchups:
        if m.matchup_type == "REGULAR" and m.is_completed and m.away_team_id is not None:
            reg_by_week[m.week].append(m)

    if not reg_by_week:
        return None, None

    # Accumulate per-team regular season actual vs median records and weekly logs
    team_stats: dict[int, dict[str, Any]] = {
        t.id: {
            "actual_wins": 0,
            "actual_losses": 0,
            "actual_ties": 0,
            "median_wins": 0,
            "median_losses": 0,
            "median_ties": 0,
            "lucky_wins": 0,
            "unlucky_losses": 0,
            "weekly_breakdown": [],
        }
        for t in teams
    }

    for wk, wk_matches in sorted(reg_by_week.items()):
        wk_scores_by_tid: dict[int, float] = {}
        side_records: list[tuple[int, int, float, float, str]] = []
        for m in wk_matches:
            if m.away_team_id is None:
                continue
            h_pts = round(float(m.home_score or 0.0), 2)
            a_pts = round(float(m.away_score or 0.0), 2)
            wk_scores_by_tid[m.home_team_id] = h_pts
            wk_scores_by_tid[m.away_team_id] = a_pts

            if m.is_tie:
                h_res, a_res = "TIE", "TIE"
            elif m.winner_team_id == m.home_team_id:
                h_res, a_res = "WIN", "LOSS"
            elif m.winner_team_id == m.away_team_id:
                h_res, a_res = "LOSS", "WIN"
            else:
                h_res = "WIN" if h_pts > a_pts else ("LOSS" if h_pts < a_pts else "TIE")
                a_res = "WIN" if a_pts > h_pts else ("LOSS" if a_pts < h_pts else "TIE")

            side_records.append((m.home_team_id, m.away_team_id, h_pts, a_pts, h_res))
            side_records.append((m.away_team_id, m.home_team_id, a_pts, h_pts, a_res))

        if not wk_scores_by_tid:
            continue

        med = round(float(statistics.median(wk_scores_by_tid.values())), 2)
        seen_tids: set[int] = set()
        for tid, opp_tid, score, opp_score, actual_res in side_records:
            if tid not in team_stats or tid in seen_tids:
                continue
            seen_tids.add(tid)
            st = team_stats[tid]

            if actual_res == "WIN":
                st["actual_wins"] += 1
            elif actual_res == "LOSS":
                st["actual_losses"] += 1
            else:
                st["actual_ties"] += 1

            if score > med:
                med_res = "WIN"
                st["median_wins"] += 1
            elif score < med:
                med_res = "LOSS"
                st["median_losses"] += 1
            else:
                med_res = "TIE"
                st["median_ties"] += 1

            is_lucky = actual_res == "WIN" and score < med
            is_unlucky = actual_res == "LOSS" and score > med
            if is_lucky:
                st["lucky_wins"] += 1
            if is_unlucky:
                st["unlucky_losses"] += 1

            opp_team = team_map.get(opp_tid)
            st["weekly_breakdown"].append(
                {
                    "week": wk,
                    "score": score,
                    "median_score": med,
                    "opponent_team_name": opp_team.team_name if opp_team else None,
                    "opponent_score": opp_score,
                    "actual_result": actual_res,
                    "median_result": med_res,
                    "is_lucky_win": is_lucky,
                    "is_unlucky_loss": is_unlucky,
                }
            )

    ranked_rows: list[dict[str, Any]] = []
    for team in teams:
        st = team_stats[team.id]
        games = st["actual_wins"] + st["actual_losses"] + st["actual_ties"]
        if games == 0:
            continue
        mgr = mgr_map.get(team.manager_id)
        actual_equiv = st["actual_wins"] + (0.5 * st["actual_ties"])
        median_equiv = st["median_wins"] + (0.5 * st["median_ties"])
        actual_pct = round(actual_equiv / games, 4)
        median_pct = round(median_equiv / games, 4)
        luck_wins_delta = round(actual_equiv - median_equiv, 1)
        luck_pct_delta = round(actual_pct - median_pct, 4)
        pf = round(float(team.points_for or 0.0), 2)

        ranked_rows.append(
            {
                "manager_id": team.manager_id,
                "manager_name": mgr.display_name if mgr else team.team_name,
                "team_id": team.id,
                "team_name": team.team_name,
                "logo_url": _team_logo(team, mgr_map),
                "actual_wins": st["actual_wins"],
                "actual_losses": st["actual_losses"],
                "actual_ties": st["actual_ties"],
                "median_wins": st["median_wins"],
                "median_losses": st["median_losses"],
                "median_ties": st["median_ties"],
                "actual_win_pct": actual_pct,
                "median_win_pct": median_pct,
                "luck_wins_delta": luck_wins_delta,
                "luck_pct_delta": luck_pct_delta,
                "lucky_wins": st["lucky_wins"],
                "unlucky_losses": st["unlucky_losses"],
                "points_for": pf,
                "final_standing": team.final_standing,
                "weekly_breakdown": st["weekly_breakdown"],
            }
        )

    if not ranked_rows:
        return None, None

    # Rank #1 (Luckiest) -> #N (Unluckiest)
    ranked_rows.sort(
        key=lambda r: (
            -r["luck_wins_delta"],
            -r["luck_pct_delta"],
            r["points_for"],
            r["team_id"],
        )
    )

    leaderboard: list[dict[str, Any]] = []
    for idx, row in enumerate(ranked_rows, start=1):
        entry = dict(row)
        entry["rank"] = idx
        leaderboard.append(entry)

    luckiest = {k: v for k, v in leaderboard[0].items() if k != "rank"}
    luckiest["leaderboard"] = leaderboard

    if len(leaderboard) < 2:
        return luckiest, None

    unluckiest = {k: v for k, v in leaderboard[-1].items() if k != "rank"}
    unluckiest["leaderboard"] = leaderboard
    return luckiest, unluckiest


def _compute_biggest_upset(
    team_map: dict[int, Team],
    mgr_map: dict[int, Manager],
    player_map: dict[int, Player],
    inferred_pos_map: dict[int, str],
    matchups: list[Matchup],
    lineups_by_week_team: dict[tuple[int, int], list[WeeklyLineup]],
) -> dict[str, Any] | None:
    """Identify the biggest upset and attach full starting & bench lineups for both teams."""
    starter_proj_by_wk_team: dict[tuple[int, int], float] = {}
    for (wk, tid), entries in lineups_by_week_team.items():
        starter_proj_by_wk_team[(wk, tid)] = sum(
            float(wl.projected_points or 0.0) for wl in entries if wl.is_starter
        )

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

            dog_entries = lineups_by_week_team.get((m.week, dog_id), [])
            fav_entries = lineups_by_week_team.get((m.week, fav_id), [])

            dog_starters_raw = [wl for wl in dog_entries if wl.is_starter]
            dog_bench_raw = [wl for wl in dog_entries if not wl.is_starter]
            fav_starters_raw = [wl for wl in fav_entries if wl.is_starter]
            fav_bench_raw = [wl for wl in fav_entries if not wl.is_starter]

            dog_starters = sorted(
                [_format_lineup_player(wl, player_map, inferred_pos_map) for wl in dog_starters_raw],
                key=lambda x: (SLOT_SORT_ORDER.get(x["slot_position"], 99), -x["actual_points"]),
            )
            dog_bench = sorted(
                [_format_lineup_player(wl, player_map, inferred_pos_map) for wl in dog_bench_raw],
                key=lambda x: (-x["actual_points"], SLOT_SORT_ORDER.get(x["default_position"], 99)),
            )
            fav_starters = sorted(
                [_format_lineup_player(wl, player_map, inferred_pos_map) for wl in fav_starters_raw],
                key=lambda x: (SLOT_SORT_ORDER.get(x["slot_position"], 99), -x["actual_points"]),
            )
            fav_bench = sorted(
                [_format_lineup_player(wl, player_map, inferred_pos_map) for wl in fav_bench_raw],
                key=lambda x: (-x["actual_points"], SLOT_SORT_ORDER.get(x["default_position"], 99)),
            )

            top_hero_wl = (
                max(dog_starters_raw, key=lambda wl: float(wl.actual_points or 0.0))
                if dog_starters_raw
                else None
            )
            top_hero_player = player_map.get(top_hero_wl.player_id) if top_hero_wl else None
            top_hero_pos = (
                inferred_pos_map.get(top_hero_wl.player_id)
                or (_norm_pos(top_hero_player.default_position) if top_hero_player else None)
                if top_hero_wl
                else None
            )

            best_key = key
            best = {
                "matchup_id": m.id,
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
                "underdog_bench_points": round(
                    sum(p["actual_points"] for p in dog_bench), 2
                ),
                "underdog_starters": dog_starters,
                "underdog_bench": dog_bench,
                "favorite_team_id": fav_team.id,
                "favorite_team_name": fav_team.team_name,
                "favorite_manager_id": fav_team.manager_id,
                "favorite_manager_name": fav_mgr.display_name if fav_mgr else fav_team.team_name,
                "favorite_logo_url": _team_logo(fav_team, mgr_map),
                "favorite_projected": fav_proj,
                "favorite_actual": round(fav_actual, 2),
                "favorite_bench_points": round(
                    sum(p["actual_points"] for p in fav_bench), 2
                ),
                "favorite_starters": fav_starters,
                "favorite_bench": fav_bench,
                "projection_deficit": deficit,
                "actual_margin": actual_margin,
                "total_swing": total_swing,
                "top_hero_name": top_hero_player.full_name if top_hero_player else None,
                "top_hero_position": top_hero_pos,
                "top_hero_points": round(float(top_hero_wl.actual_points or 0.0), 2) if top_hero_wl else None,
                "top_hero_headshot_url": top_hero_player.headshot_url if top_hero_player else None,
            }

    return best


def compute_season_accolades(
    session: Session,
    season_year: int,
) -> dict[str, Any] | None:
    """Compute the full Trophy Room accolades showcase for an eligible season.

    Returns `None` if the season does not exist or is an active mid-season year
    that has not yet reached Championship Week.
    """
    season = session.query(Season).filter(Season.season_year == season_year).first()
    if not season:
        return None

    matchups = (
        session.query(Matchup)
        .filter(Matchup.season_year == season_year)
        .all()
    )
    max_wb_week = max(
        (int(m.week or 0) for m in matchups if m.matchup_type == "WINNERS_BRACKET"),
        default=0,
    )
    if not is_season_eligible_for_trophy_room(season, max_winners_bracket_week=max_wb_week):
        return None

    teams = session.query(Team).filter(Team.season_year == season_year).all()
    team_map = {t.id: t for t in teams}

    managers = session.query(Manager).all()
    mgr_map = {m.id: m for m in managers}

    lineups = (
        session.query(WeeklyLineup)
        .filter(WeeklyLineup.season_year == season_year, WeeklyLineup.week >= 1)
        .all()
    )
    week_zero_team_players: set[tuple[int, int]] = {
        (tid, pid)
        for tid, pid in (
            session.query(WeeklyLineup.team_id, WeeklyLineup.player_id)
            .filter(WeeklyLineup.season_year == season_year, WeeklyLineup.week == 0)
            .all()
        )
    }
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

    player_ids: set[int] = {wl.player_id for wl in lineups}
    player_ids.update(dp.player_id for dp in draft_picks)
    for items in tx_items_by_tx.values():
        for it in items:
            player_ids.add(it.player_id)

    player_map: dict[int, Player] = {}
    if player_ids:
        for p in session.query(Player).filter(Player.espn_player_id.in_(player_ids)).all():
            player_map[p.espn_player_id] = p

    rows_by_player: dict[int, list[WeeklyLineup]] = defaultdict(list)
    lineups_by_week_team: dict[tuple[int, int], list[WeeklyLineup]] = defaultdict(list)
    for wl in lineups:
        rows_by_player[wl.player_id].append(wl)
        lineups_by_week_team[(wl.week, wl.team_id)].append(wl)

    # Infer true positions once using cross-season lineups + ESPN snapshot defaultPositionId
    # for any legacy 'FLEX' players so backup QBs who rode the bench all year never sneak
    # into Non-QB Bench Warmer or Non-QB Waiver Top 12 lists.
    flex_pids = [
        pid
        for pid in player_ids
        if (
            (player_map.get(pid).default_position or "").strip().upper()
            if player_map.get(pid)
            else ""
        )
        not in STANDARD_POSITIONS
    ]
    cross_season_rows: dict[int, list[WeeklyLineup]] = defaultdict(list)
    snap_pos_map: dict[int, str] = {}
    if flex_pids:
        for wl_cross in (
            session.query(WeeklyLineup)
            .filter(WeeklyLineup.player_id.in_(flex_pids))
            .all()
        ):
            cross_season_rows[wl_cross.player_id].append(wl_cross)

        espn_pos_id_map = {1: "QB", 2: "RB", 3: "WR", 4: "TE", 5: "K", 16: "D/ST"}
        flex_pid_set = set(flex_pids)
        snaps = (
            session.query(RawEspnSnapshot)
            .filter(
                RawEspnSnapshot.season_year == season_year,
                RawEspnSnapshot.view_name == "mCombined",
            )
            .all()
        )
        for snap in snaps:
            payload = snap.payload if isinstance(snap.payload, dict) else {}
            for t_obj in payload.get("teams") or []:
                for entry in (t_obj.get("roster") or {}).get("entries") or []:
                    p_obj = (entry.get("playerPoolEntry") or {}).get("player") or {}
                    p_id = p_obj.get("id")
                    if p_id in flex_pid_set and p_id not in snap_pos_map:
                        mapped = espn_pos_id_map.get(p_obj.get("defaultPositionId"))
                        if mapped:
                            snap_pos_map[p_id] = mapped

    inferred_pos_map: dict[int, str] = {}
    for pid in player_ids:
        if pid in snap_pos_map:
            inferred_pos_map[pid] = snap_pos_map[pid]
        else:
            candidate_rows = (
                cross_season_rows.get(pid) or rows_by_player.get(pid, [])
                if pid in cross_season_rows
                else rows_by_player.get(pid, [])
            )
            inferred_pos_map[pid] = infer_player_position(
                pid, player_map.get(pid), candidate_rows
            )

    # Winners bracket playoff (week, team_id) pairs supporting 2-week playoff rounds
    playoff_team_weeks: set[tuple[int, int]] = set()
    for m in matchups:
        if m.matchup_type == "WINNERS_BRACKET" and m.away_team_id is not None:
            for wk in _extract_matchup_scoring_periods(m):
                playoff_team_weeks.add((wk, m.home_team_id))
                playoff_team_weeks.add((wk, m.away_team_id))

    luckiest_team, unluckiest_team = _compute_season_luck_accolades(
        teams=teams,
        team_map=team_map,
        mgr_map=mgr_map,
        matchups=matchups,
    )

    return {
        "season_year": season_year,
        "is_in_progress": bool(season.is_active and not season.is_completed),
        "most_bounties": _compute_most_bounties(
            season=season,
            teams=teams,
            team_map=team_map,
            mgr_map=mgr_map,
            matchups=matchups,
            earnings=earnings,
        ),
        "most_points_for": _compute_most_points_for(
            season=season,
            teams=teams,
            team_map=team_map,
            mgr_map=mgr_map,
            matchups=matchups,
            earnings=earnings,
        ),
        "best_waiver_pickup": _compute_best_waiver_pickup(
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            inferred_pos_map=inferred_pos_map,
            lineups=lineups,
            week_zero_team_players=week_zero_team_players,
            transactions=transactions,
            tx_items_by_tx=tx_items_by_tx,
            playoff_team_weeks=playoff_team_weeks,
            draft_picks=draft_picks,
            exclude_qb=False,
        ),
        "best_non_qb_waiver_pickup": _compute_best_waiver_pickup(
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            inferred_pos_map=inferred_pos_map,
            lineups=lineups,
            week_zero_team_players=week_zero_team_players,
            transactions=transactions,
            tx_items_by_tx=tx_items_by_tx,
            playoff_team_weeks=playoff_team_weeks,
            draft_picks=draft_picks,
            exclude_qb=True,
        ),
        "least_active_manager": _compute_least_active_manager(
            season=season,
            teams=teams,
            mgr_map=mgr_map,
            transactions=transactions,
            tx_items_by_tx=tx_items_by_tx,
            trades=trades,
        ),
        "biggest_fleece": _compute_biggest_fleece(
            session=session,
            season_year=season_year,
        ),
        "positional_mvps": _compute_positional_mvps(
            season=season,
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            inferred_pos_map=inferred_pos_map,
            rows_by_player=rows_by_player,
            playoff_team_weeks=playoff_team_weeks,
        ),
        "worst_manager_week": _compute_worst_manager_week(
            season=season,
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            inferred_pos_map=inferred_pos_map,
            matchups=matchups,
            lineups_by_week_team=lineups_by_week_team,
        ),
        "best_bench_warmer": _compute_best_bench_warmer(
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            inferred_pos_map=inferred_pos_map,
            rows_by_player=rows_by_player,
            playoff_team_weeks=playoff_team_weeks,
            exclude_qb=False,
        ),
        "best_non_qb_bench_warmer": _compute_best_bench_warmer(
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            inferred_pos_map=inferred_pos_map,
            rows_by_player=rows_by_player,
            playoff_team_weeks=playoff_team_weeks,
            exclude_qb=True,
        ),
        "best_keeper": _compute_best_keeper(
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            inferred_pos_map=inferred_pos_map,
            rows_by_player=rows_by_player,
            draft_picks=draft_picks,
            playoff_team_weeks=playoff_team_weeks,
        ),
        "biggest_upset": _compute_biggest_upset(
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            inferred_pos_map=inferred_pos_map,
            matchups=matchups,
            lineups_by_week_team=lineups_by_week_team,
        ),
        "avatar_last_airbender": _compute_avatar_last_airbender(
            season=season,
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            inferred_pos_map=inferred_pos_map,
            matchups=matchups,
            lineups_by_week_team=lineups_by_week_team,
            rows_by_player=rows_by_player,
            playoff_team_weeks=playoff_team_weeks,
        ),
        "taco_award": _compute_taco_award(
            session=session,
            season=season,
            teams=teams,
            team_map=team_map,
            mgr_map=mgr_map,
            player_map=player_map,
            inferred_pos_map=inferred_pos_map,
            matchups=matchups,
            lineups_by_week_team=lineups_by_week_team,
        ),
        "best_loser": _compute_best_loser(
            season=season,
            teams=teams,
            team_map=team_map,
            mgr_map=mgr_map,
            matchups=matchups,
            earnings=earnings,
        ),
        "luckiest_team": luckiest_team,
        "unluckiest_team": unluckiest_team,
    }
