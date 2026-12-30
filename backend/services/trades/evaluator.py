"""backend/services/trades/evaluator.py - Single-Trade 3-Pillar Evaluator.

Evaluates a bilateral trade using:
  - Strict scored post-trade weeks only (zero scored weeks -> INC / Pending).
  - 3 visible pillars: Starter Pts (+25% Playoff Bonus on non-negative playoff starts),
    Total ROS Pts (30% bench), and a single post-trade ROS Positional Rank Multiplier.
  - Real 2-for-1 waiver-slot credit (+7.5 pts/wk only when opponent starts extra players,
    counting same-season resolved draft picks as active player slots).
  - Multi-flip chain tracing with real stats only (mid-week lock fallback only,
    no post-drop waiver misattribution).
  - 3-state draft pick lifecycle (PRE_DRAFT -> DRAFTED_PENDING -> RESOLVED across seasons).
  - DRY weekly trajectory builder for both sides.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from backend.jobs.draft_assets import overall_for_slot
from backend.models.draft import DraftPick, DraftSettings
from backend.models.lineup import WeeklyLineup
from backend.models.player import Player
from backend.models.season import Season
from backend.models.team import Team
from backend.models.trade import Trade
from backend.models.transaction import TransactionItem
from backend.services.trades.rankings import (
    compute_ros_positional_ranks,
    infer_player_position,
    is_pick_player_id,
    is_superflex_league,
)
from backend.services.trades.scoring import (
    BENCH_POINTS_WEIGHT,
    FAAB_POINT_VALUE,
    PLAYOFF_STARTER_BONUS_RATE,
    TRADE_TIE_MARGIN,
    TRADE_WIN_MIN_SHARE,
    WAIVER_SLOT_CREDIT_PER_WEEK,
    build_grade_summary,
    compute_player_base_points,
    compute_player_trade_score,
    compute_trade_grade,
    compute_value_share,
    compute_verdict_label,
    format_ros_rank_label,
    get_pick_round_value,
    get_ros_rank_multiplier,
)


def _utc_dt(dt: datetime | None) -> datetime:
    """Normalize nullable / naive / aware datetimes to UTC-aware for safe Postgres sorting."""
    if dt is None:
        return datetime.min.replace(tzinfo=UTC)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


@dataclass
class TradeEvalContext:
    """Pre-fetched read-only lookups shared across all trades evaluated in a request."""

    team_map: dict[int, Team]
    mgr_map: dict[int, str]
    mgr_avatar_map: dict[int, str | None]
    scored_weeks: set[tuple[int, int]]
    player_lineups: dict[tuple[int, int], list[WeeklyLineup]]
    player_map: dict[int, Player]
    draft_pick_map: dict[tuple[int, int], DraftPick]
    draft_settings_map: dict[int, DraftSettings] = field(default_factory=dict)
    playoff_money_weeks: set[tuple[int, int, int]] = field(default_factory=set)
    seasons_with_matchups: set[int] = field(default_factory=set)
    league_size_by_year: dict[int, int] = field(default_factory=dict)
    season_map: dict[int, Season] = field(default_factory=dict)
    all_season_trades: list[tuple[Trade, list[TransactionItem]]] = field(default_factory=list)
    all_player_lineups_by_pid: dict[int, list[WeeklyLineup]] = field(default_factory=dict)
    inferred_pos_map: dict[tuple[int, int], str] = field(default_factory=dict)
    ros_ranks_cache: dict[tuple[int, int], dict[int, int]] = field(default_factory=dict)

    def get_league_size(self, season_year: int) -> int:
        return self.league_size_by_year.get(season_year, 12) or 12

    def get_is_superflex(self, season_year: int) -> bool:
        season = self.season_map.get(season_year)
        return is_superflex_league(season.roster_slots if season else None)

    def get_regular_season_weeks(self, season_year: int) -> int:
        season = self.season_map.get(season_year)
        return int(season.regular_season_weeks or 14) if season else 14

    def get_inferred_position(self, season_year: int, player_id: int) -> str:
        key = (season_year, player_id)
        if key not in self.inferred_pos_map:
            cross_season = self.all_player_lineups_by_pid.get(player_id)
            lineups = (
                cross_season
                if cross_season is not None
                else self.player_lineups.get(key, [])
            )
            self.inferred_pos_map[key] = infer_player_position(
                player_id,
                self.player_map.get(player_id),
                lineups,
            )
        return self.inferred_pos_map[key]

    def get_ros_ranks(self, season_year: int, start_week: int) -> dict[int, int]:
        key = (season_year, start_week)
        if key not in self.ros_ranks_cache:
            # Ensure cross-season position inference is populated for all players in this season
            for (s_yr, pid) in self.player_lineups:
                if s_yr == season_year:
                    self.get_inferred_position(season_year, pid)
            self.ros_ranks_cache[key] = compute_ros_positional_ranks(
                season_year,
                start_week,
                self.player_lineups,
                self.player_map,
                self.inferred_pos_map,
            )
        return self.ros_ranks_cache[key]

    def is_playoff_money_game(self, season_year: int, week: int, team_id: int) -> bool:
        if season_year in self.seasons_with_matchups:
            return (season_year, week, team_id) in self.playoff_money_weeks
        return week > self.get_regular_season_weeks(season_year)

    def is_playoff_week(self, season_year: int, week: int) -> bool:
        return week > self.get_regular_season_weeks(season_year)


def _safe_traded_pick(item: TransactionItem) -> Any | None:
    """Safely access item.traded_pick without crashing if relationship isn't loaded."""
    try:
        return getattr(item, "traded_pick", None)
    except Exception:
        return None


def _is_pick_item(item: TransactionItem, player_map: dict[int, Player]) -> bool:
    """Identify draft-pick trade items while never misclassifying ESPN D/ST IDs (`-16001..-16034`)."""
    if _safe_traded_pick(item) is not None:
        return True
    p = player_map.get(item.player_id)
    if p is None:
        try:
            p = item.player
        except Exception:
            p = None
    if p is not None and (p.default_position or "").upper() == "PICK":
        return True
    return is_pick_player_id(item.player_id)


def _extract_injury_info(wl: WeeklyLineup) -> tuple[str | None, bool]:
    stats = wl.weekly_stats if isinstance(wl.weekly_stats, dict) else {}
    inj_status = stats.get("injury_status")
    if not inj_status and wl.slot_position == "IR":
        inj_status = "INJURY_RESERVE"
    is_injured = bool(
        stats.get("injured")
        or wl.slot_position == "IR"
        or inj_status in ("INJURY_RESERVE", "OUT")
    )
    return inj_status, is_injured


def _trace_flip_chain(
    *,
    season_year: int,
    origin_trade: Trade | None,
    origin_week: int,
    target_player_id: int,
    receiving_team_id: int,
    effective_start_week: int,
    all_season_trades: list[tuple[Trade, list[TransactionItem]]],
) -> list[tuple[int, int]]:
    """Trace subsequent same-season trades if `receiving_team_id` flips `target_player_id`.

    Returns ordered hops `[(start_week, team_id), ...]`.
    """
    hops: list[tuple[int, int]] = [(effective_start_week, receiving_team_id)]
    if not all_season_trades:
        return hops

    origin_id = (origin_trade.id or 0) if origin_trade else 0
    origin_exec = _utc_dt(origin_trade.executed_at) if (origin_trade and origin_trade.executed_at) else None

    subsequent: list[tuple[Trade, list[TransactionItem]]] = []
    for other_trade, other_items in all_season_trades:
        if other_trade.season_year != season_year:
            continue
        if origin_trade is not None and other_trade.id == origin_trade.id:
            continue
        other_wk = other_trade.week or 0
        if other_wk > origin_week:
            subsequent.append((other_trade, other_items))
        elif other_wk == origin_week:
            other_exec = _utc_dt(other_trade.executed_at) if other_trade.executed_at else None
            if origin_exec is not None and other_exec is not None and other_exec != origin_exec:
                if other_exec > origin_exec:
                    subsequent.append((other_trade, other_items))
            elif (other_trade.id or 0) > origin_id:
                subsequent.append((other_trade, other_items))

    subsequent.sort(
        key=lambda pair: (
            pair[0].week or 0,
            _utc_dt(pair[0].executed_at),
            pair[0].id or 0,
        )
    )

    current_holder = receiving_team_id
    for other_trade, other_items in subsequent:
        for ot_item in other_items:
            if ot_item.player_id != target_player_id:
                continue
            is_outgoing = ot_item.from_team_id == current_holder or (
                current_holder
                in (other_trade.proposing_team_id, other_trade.accepting_team_id)
                and ot_item.to_team_id != current_holder
            )
            if not is_outgoing:
                continue
            if ot_item.to_team_id and ot_item.to_team_id != current_holder:
                next_tid = ot_item.to_team_id
            elif current_holder == other_trade.proposing_team_id:
                next_tid = other_trade.accepting_team_id
            else:
                next_tid = other_trade.proposing_team_id
            if next_tid and next_tid != current_holder:
                hop_wk = max(effective_start_week, other_trade.week or effective_start_week)
                hops.append((hop_wk, next_tid))
                current_holder = next_tid
            break

    return hops


def _format_flip_chain_label(
    hops: list[tuple[int, int]], team_map: dict[int, Team]
) -> str | None:
    if len(hops) <= 1:
        return None
    parts: list[str] = []
    for hop_wk, tid in hops[1:]:
        t_name = team_map[tid].team_name if tid in team_map else f"Team {tid}"
        parts.append(f"{t_name} (Wk {hop_wk})")
    return f"Flipped to {' → '.join(parts)}"


def _build_real_weekly_breakdown(
    *,
    season_year: int,
    target_player_id: int,
    receiving_team_id: int,
    start_week: int,
    scored_post_weeks: list[int],
    hops: list[tuple[int, int]],
    ctx: TradeEvalContext,
) -> tuple[list[dict[str, Any]], bool, bool]:
    """Collect real weekly stats along the player's ownership/flip chain.

    Returns `(weekly_breakdown, injured_post_trade, dropped_post_trade)`.
    Only falls back to the immediately preceding hop when `w == latest_hop_wk`
    (mid-week lock), never after a downstream drop + waiver re-claim.
    """
    raw_lineups = ctx.player_lineups.get((season_year, target_player_id), [])
    by_week: dict[int, list[WeeklyLineup]] = defaultdict(list)
    for wl in raw_lineups:
        if wl.week >= start_week:
            by_week[wl.week].append(wl)

    is_flipped = len(hops) > 1
    breakdown: list[dict[str, Any]] = []
    injured_post_trade = False
    last_held_week: int | None = None

    for w in scored_post_weeks:
        wk_rows = by_week.get(w, [])
        if not wk_rows:
            continue

        selected: WeeklyLineup | None = None
        if not is_flipped:
            selected = next((r for r in wk_rows if r.team_id == receiving_team_id), None)
        else:
            eligible_hops = [(h_wk, tid) for (h_wk, tid) in hops if h_wk <= w]
            if not eligible_hops:
                eligible_hops = [hops[0]]
            latest_hop_wk, latest_hop_tid = eligible_hops[-1]
            selected = next((r for r in wk_rows if r.team_id == latest_hop_tid), None)
            # Only allow fallback to prior hop on the exact flip week (mid-week lock).
            if selected is None and w == latest_hop_wk and len(eligible_hops) >= 2:
                for prev_wk, prev_tid in reversed(eligible_hops[:-1]):
                    selected = next((r for r in wk_rows if r.team_id == prev_tid), None)
                    if selected is not None or prev_wk < latest_hop_wk:
                        break

        if selected is None:
            continue

        last_held_week = w
        pts = round(float(selected.actual_points or 0.0), 2)
        is_st = bool(selected.is_starter)
        is_po = is_st and ctx.is_playoff_money_game(season_year, w, selected.team_id)
        po_bonus = round(max(0.0, pts) * PLAYOFF_STARTER_BONUS_RATE, 2) if is_po else 0.0
        inj_status, is_inj = _extract_injury_info(selected)
        if is_inj:
            injured_post_trade = True
        team_obj = ctx.team_map.get(selected.team_id)
        breakdown.append(
            {
                "week": w,
                "points": pts,
                "is_starter": is_st,
                "is_playoff_game": is_po,
                "playoff_bonus_points": po_bonus,
                "slot_position": str(
                    selected.slot_position or ("FLEX" if is_st else "BE")
                ),
                "on_acquiring_team": bool(selected.team_id == receiving_team_id),
                "team_name": team_obj.team_name if team_obj else None,
                "injury_status": inj_status,
                "is_injured": is_inj,
            }
        )

    dropped_post_trade = False
    if not is_flipped and scored_post_weeks:
        latest_scored = scored_post_weeks[-1]
        if last_held_week is None or last_held_week < latest_scored:
            dropped_post_trade = True

    return breakdown, injured_post_trade, dropped_post_trade


def _score_player_production(
    *,
    season_year: int,
    player_id: int,
    receiving_team_id: int,
    start_week: int,
    scored_post_weeks: list[int],
    hops: list[tuple[int, int]],
    ctx: TradeEvalContext,
) -> dict[str, Any]:
    """Compute the 3-pillar stats and trade_score for a single NFL player."""
    pos = ctx.get_inferred_position(season_year, player_id)
    breakdown, injured_post_trade, dropped_post_trade = _build_real_weekly_breakdown(
        season_year=season_year,
        target_player_id=player_id,
        receiving_team_id=receiving_team_id,
        start_week=start_week,
        scored_post_weeks=scored_post_weeks,
        hops=hops,
        ctx=ctx,
    )

    starter_pts = round(sum(wb["points"] for wb in breakdown if wb["is_starter"]), 2)
    playoff_starter_pts = round(
        sum(wb["points"] for wb in breakdown if wb["is_playoff_game"]), 2
    )
    playoff_bonus_pts = round(
        sum(wb["playoff_bonus_points"] for wb in breakdown), 2
    )
    bench_pts = round(sum(wb["points"] for wb in breakdown if not wb["is_starter"]), 2)
    total_pts = round(starter_pts + bench_pts, 2)
    weeks_started = sum(1 for wb in breakdown if wb["is_starter"])
    weeks_played = len(breakdown)

    ros_rank: int | None = None
    if scored_post_weeks:
        ros_ranks = ctx.get_ros_ranks(season_year, start_week)
        ros_rank = ros_ranks.get(player_id)

    rank_mult, rank_tier = get_ros_rank_multiplier(
        pos,
        ros_rank,
        league_size=ctx.get_league_size(season_year),
        is_superflex=ctx.get_is_superflex(season_year),
    )
    base_pts = compute_player_base_points(starter_pts, playoff_bonus_pts, bench_pts)
    trade_score = compute_player_trade_score(base_pts, rank_mult)

    return {
        "position": pos,
        "post_trade_starter_points": starter_pts,
        "post_trade_playoff_starter_points": playoff_starter_pts,
        "post_trade_playoff_bonus_points": playoff_bonus_pts,
        "post_trade_weeks_started": weeks_started,
        "post_trade_total_points": total_pts,
        "post_trade_bench_points": bench_pts,
        "post_trade_weeks_played": weeks_played,
        "base_points": base_pts,
        "ros_positional_rank": ros_rank,
        "ros_rank_label": format_ros_rank_label(pos, ros_rank),
        "ros_rank_tier": rank_tier,
        "ros_rank_multiplier": rank_mult,
        "injured_post_trade": injured_post_trade,
        "dropped_post_trade": dropped_post_trade,
        "trade_score": trade_score,
        "weekly_breakdown": breakdown,
    }


def _resolve_original_team_meta(
    item: TransactionItem,
    trade_season: int,
    orig_espn_team_id: int | None,
    ctx: TradeEvalContext,
) -> tuple[int | None, str | None, str | None]:
    if orig_espn_team_id is not None:
        matched = next(
            (
                t
                for t in ctx.team_map.values()
                if t.season_year == trade_season and t.espn_team_id == orig_espn_team_id
            ),
            None,
        )
        if matched is not None:
            return matched.id, matched.team_name, ctx.mgr_map.get(matched.manager_id)
    if item.from_team_id and item.from_team_id in ctx.team_map:
        ft = ctx.team_map[item.from_team_id]
        return ft.id, ft.team_name, ctx.mgr_map.get(ft.manager_id)
    return None, None, None


def _evaluate_pick_asset(
    *,
    item: TransactionItem,
    receiving_team: Team,
    trade: Trade,
    effective_start_week: int,
    season_progress: float,
    is_pure_pick_trade: bool,
    is_completed_season: bool,
    ctx: TradeEvalContext,
) -> tuple[dict[str, Any], list[tuple[int, int]]]:
    """Evaluate a same-season or future draft pick through its 3-state lifecycle."""
    player = ctx.player_map.get(item.player_id) or getattr(item, "player", None)
    player_name = player.full_name if player else f"Draft Pick {item.player_id}"
    player_headshot = player.headshot_url if player else None
    player_espn_id = player.espn_player_id if player else item.player_id

    tp = _safe_traded_pick(item)
    year_match = re.search(r"\b(20\d\d)\b", player_name)
    round_match = re.search(r"Round\s+(\d+)", player_name, re.IGNORECASE)
    pick_match = re.search(r"Pick\s+#?(\d+)", player_name, re.IGNORECASE)

    if tp is not None and getattr(tp, "draft_year", None):
        pick_season = int(tp.draft_year)
    elif year_match:
        pick_season = int(year_match.group(1))
    else:
        pick_season = trade.season_year

    league_size = ctx.get_league_size(pick_season)
    std_pick_num = (
        abs(item.player_id) - 100000 if -200000 < item.player_id <= -100000 else None
    )

    pick_number: int | None = None
    if tp is not None and getattr(tp, "overall_pick", None):
        pick_number = int(tp.overall_pick)
    elif pick_match:
        pick_number = int(pick_match.group(1))
    elif std_pick_num:
        pick_number = std_pick_num

    if tp is not None and getattr(tp, "round", None):
        pick_round = int(tp.round)
    elif round_match:
        pick_round = int(round_match.group(1))
    elif pick_number:
        pick_round = ((pick_number - 1) // league_size) + 1
    else:
        pick_round = 1

    orig_espn_team_id: int | None = (
        int(tp.original_espn_team_id)
        if tp is not None and getattr(tp, "original_espn_team_id", None) is not None
        else None
    )
    if orig_espn_team_id is None and item.from_team_id in ctx.team_map:
        orig_espn_team_id = ctx.team_map[item.from_team_id].espn_team_id

    if pick_number is None and orig_espn_team_id is not None:
        ds = ctx.draft_settings_map.get(pick_season)
        if ds and ds.pick_order:
            pick_order = [int(x) for x in ds.pick_order]
            if orig_espn_team_id in pick_order:
                slot_idx = pick_order.index(orig_espn_team_id)
                _, pick_number = overall_for_slot(
                    pick_round, slot_idx, len(pick_order), ds.draft_type
                )

    orig_tid, orig_tname, orig_mname = _resolve_original_team_meta(
        item, trade.season_year, orig_espn_team_id, ctx
    )

    raw_round_value = get_pick_round_value(pick_round)
    use_full_round_value = is_pure_pick_trade or is_completed_season
    prorated_round_value = round(
        raw_round_value * (1.0 if use_full_round_value else season_progress), 2
    )

    dp = (
        ctx.draft_pick_map.get((pick_season, pick_number))
        if pick_number is not None
        else None
    )

    # State 1: PRE_DRAFT (also safe guard when dp.player_id is None)
    if dp is None or dp.player_id is None:
        return (
            {
                "player_id": player_espn_id,
                "full_name": player_name,
                "default_position": "PICK",
                "pro_team": "DRAFT",
                "headshot_url": player_headshot,
                "asset_type": "PICK",
                "post_trade_starter_points": 0.0,
                "post_trade_playoff_starter_points": 0.0,
                "post_trade_playoff_bonus_points": 0.0,
                "post_trade_weeks_started": 0,
                "post_trade_total_points": 0.0,
                "post_trade_bench_points": 0.0,
                "post_trade_weeks_played": 0,
                "base_points": 0.0,
                "ros_positional_rank": None,
                "ros_rank_label": None,
                "ros_rank_tier": None,
                "ros_rank_multiplier": 1.0,
                "injured_post_trade": False,
                "dropped_post_trade": False,
                "flipped_chain_label": None,
                "pick_season": pick_season,
                "pick_round": pick_round,
                "pick_number": pick_number,
                "pick_round_value": raw_round_value,
                "pick_state": "PRE_DRAFT",
                "original_team_id": orig_tid,
                "original_team_name": orig_tname,
                "original_manager_name": orig_mname,
                "drafted_player_id": None,
                "drafted_player_name": None,
                "drafted_player_position": None,
                "drafted_player_headshot_url": None,
                "drafted_player_points": 0.0,
                "trade_score": prorated_round_value,
                "weekly_breakdown": [],
            },
            [],
        )

    drafted_player = ctx.player_map.get(dp.player_id) or getattr(dp, "player", None)
    drafted_name = (
        drafted_player.full_name if drafted_player else f"Player {dp.player_id}"
    )
    drafted_pos = ctx.get_inferred_position(pick_season, dp.player_id)
    drafted_headshot = drafted_player.headshot_url if drafted_player else None

    is_same_season = pick_season == trade.season_year
    pick_start_wk = effective_start_week if is_same_season else 1
    pick_scored_weeks = sorted(
        w for (y, w) in ctx.scored_weeks if y == pick_season and w >= pick_start_wk
    )

    # State 2: DRAFTED_PENDING
    if not pick_scored_weeks:
        pending_score = (
            raw_round_value
            if (use_full_round_value or not is_same_season)
            else prorated_round_value
        )
        return (
            {
                "player_id": player_espn_id,
                "full_name": player_name,
                "default_position": "PICK",
                "pro_team": "DRAFT",
                "headshot_url": player_headshot,
                "asset_type": "PICK",
                "post_trade_starter_points": 0.0,
                "post_trade_playoff_starter_points": 0.0,
                "post_trade_playoff_bonus_points": 0.0,
                "post_trade_weeks_started": 0,
                "post_trade_total_points": 0.0,
                "post_trade_bench_points": 0.0,
                "post_trade_weeks_played": 0,
                "base_points": 0.0,
                "ros_positional_rank": None,
                "ros_rank_label": None,
                "ros_rank_tier": None,
                "ros_rank_multiplier": 1.0,
                "injured_post_trade": False,
                "dropped_post_trade": False,
                "flipped_chain_label": None,
                "pick_season": pick_season,
                "pick_round": pick_round,
                "pick_number": pick_number,
                "pick_round_value": raw_round_value,
                "pick_state": "DRAFTED_PENDING",
                "original_team_id": orig_tid,
                "original_team_name": orig_tname,
                "original_manager_name": orig_mname,
                "drafted_player_id": dp.player_id,
                "drafted_player_name": drafted_name,
                "drafted_player_position": drafted_pos,
                "drafted_player_headshot_url": drafted_headshot,
                "drafted_player_points": 0.0,
                "trade_score": pending_score,
                "weekly_breakdown": [],
            },
            [],
        )

    # State 3: RESOLVED — always start from the drafting team (`dp.team_id`) so
    # pre-draft re-traded picks (A -> B -> C where C drafts the player) resolve properly.
    holder_team_id = dp.team_id or receiving_team.id
    dp_hops = _trace_flip_chain(
        season_year=pick_season,
        origin_trade=None,
        origin_week=0,
        target_player_id=dp.player_id,
        receiving_team_id=holder_team_id,
        effective_start_week=pick_start_wk,
        all_season_trades=ctx.all_season_trades,
    )
    prod = _score_player_production(
        season_year=pick_season,
        player_id=dp.player_id,
        receiving_team_id=holder_team_id,
        start_week=pick_start_wk,
        scored_post_weeks=pick_scored_weeks,
        hops=dp_hops,
        ctx=ctx,
    )

    return (
        {
            "player_id": player_espn_id,
            "full_name": player_name,
            "default_position": "PICK",
            "pro_team": "DRAFT",
            "headshot_url": player_headshot,
            "asset_type": "PICK",
            "post_trade_starter_points": prod["post_trade_starter_points"],
            "post_trade_playoff_starter_points": prod["post_trade_playoff_starter_points"],
            "post_trade_playoff_bonus_points": prod["post_trade_playoff_bonus_points"],
            "post_trade_weeks_started": prod["post_trade_weeks_started"],
            "post_trade_total_points": prod["post_trade_total_points"],
            "post_trade_bench_points": prod["post_trade_bench_points"],
            "post_trade_weeks_played": prod["post_trade_weeks_played"],
            "base_points": prod["base_points"],
            "ros_positional_rank": prod["ros_positional_rank"],
            "ros_rank_label": prod["ros_rank_label"],
            "ros_rank_tier": prod["ros_rank_tier"],
            "ros_rank_multiplier": prod["ros_rank_multiplier"],
            "injured_post_trade": prod["injured_post_trade"],
            "dropped_post_trade": prod["dropped_post_trade"],
            "flipped_chain_label": _format_flip_chain_label(dp_hops, ctx.team_map),
            "pick_season": pick_season,
            "pick_round": pick_round,
            "pick_number": pick_number,
            "pick_round_value": raw_round_value,
            "pick_state": "RESOLVED",
            "original_team_id": orig_tid,
            "original_team_name": orig_tname,
            "original_manager_name": orig_mname,
            "drafted_player_id": dp.player_id,
            "drafted_player_name": drafted_name,
            "drafted_player_position": drafted_pos,
            "drafted_player_headshot_url": drafted_headshot,
            "drafted_player_points": prod["post_trade_total_points"],
            "trade_score": prod["trade_score"],
            "weekly_breakdown": prod["weekly_breakdown"],
        },
        dp_hops,
    )


def _evaluate_player_asset(
    *,
    item: TransactionItem,
    receiving_team: Team,
    trade: Trade,
    effective_start_week: int,
    scored_post_weeks: list[int],
    ctx: TradeEvalContext,
) -> tuple[dict[str, Any], list[tuple[int, int]]]:
    """Evaluate an NFL player asset using the 3-pillar model."""
    player = ctx.player_map.get(item.player_id) or getattr(item, "player", None)
    player_name = player.full_name if player else f"Player {item.player_id}"
    player_pro_team = player.pro_team if player else "FA"
    player_headshot = player.headshot_url if player else None
    player_espn_id = player.espn_player_id if player else item.player_id

    hops = _trace_flip_chain(
        season_year=trade.season_year,
        origin_trade=trade,
        origin_week=trade.week or 0,
        target_player_id=item.player_id,
        receiving_team_id=receiving_team.id,
        effective_start_week=effective_start_week,
        all_season_trades=ctx.all_season_trades,
    )
    prod = _score_player_production(
        season_year=trade.season_year,
        player_id=item.player_id,
        receiving_team_id=receiving_team.id,
        start_week=effective_start_week,
        scored_post_weeks=scored_post_weeks,
        hops=hops,
        ctx=ctx,
    )

    return (
        {
            "player_id": player_espn_id,
            "full_name": player_name,
            "default_position": prod["position"],
            "pro_team": player_pro_team,
            "headshot_url": player_headshot,
            "asset_type": "PLAYER",
            "post_trade_starter_points": prod["post_trade_starter_points"],
            "post_trade_playoff_starter_points": prod["post_trade_playoff_starter_points"],
            "post_trade_playoff_bonus_points": prod["post_trade_playoff_bonus_points"],
            "post_trade_weeks_started": prod["post_trade_weeks_started"],
            "post_trade_total_points": prod["post_trade_total_points"],
            "post_trade_bench_points": prod["post_trade_bench_points"],
            "post_trade_weeks_played": prod["post_trade_weeks_played"],
            "base_points": prod["base_points"],
            "ros_positional_rank": prod["ros_positional_rank"],
            "ros_rank_label": prod["ros_rank_label"],
            "ros_rank_tier": prod["ros_rank_tier"],
            "ros_rank_multiplier": prod["ros_rank_multiplier"],
            "injured_post_trade": prod["injured_post_trade"],
            "dropped_post_trade": prod["dropped_post_trade"],
            "flipped_chain_label": _format_flip_chain_label(hops, ctx.team_map),
            "pick_season": None,
            "pick_round": None,
            "pick_number": None,
            "pick_round_value": 0.0,
            "pick_state": None,
            "original_team_id": None,
            "original_team_name": None,
            "original_manager_name": None,
            "drafted_player_id": None,
            "drafted_player_name": None,
            "drafted_player_position": None,
            "drafted_player_headshot_url": None,
            "drafted_player_points": 0.0,
            "trade_score": prod["trade_score"],
            "weekly_breakdown": prod["weekly_breakdown"],
        },
        hops,
    )


def _compute_side_week_metrics(
    *,
    assets: list[dict[str, Any]],
    trade_season: int,
    week: int,
    waiver_credit_this_week: float,
) -> tuple[float, float, float]:
    """DRY helper returning (starter_pts, bench_pts, score_delta) for one side in one week."""
    w_starter = 0.0
    w_bench = 0.0
    w_score = waiver_credit_this_week

    for asset in assets:
        if (
            asset["asset_type"] == "PICK"
            and asset.get("pick_season") is not None
            and asset["pick_season"] != trade_season
        ):
            continue
        if asset["asset_type"] == "PICK" and asset.get("pick_state") != "RESOLVED":
            continue

        mult = (
            1.0
            if float(asset.get("base_points", 0.0)) < 0.0
            else float(asset.get("ros_rank_multiplier", 1.0))
        )
        for wb in asset.get("weekly_breakdown", []):
            if wb["week"] != week:
                continue
            pts = float(wb["points"])
            if wb["is_starter"]:
                w_starter += pts
                po_bonus = float(wb.get("playoff_bonus_points", 0.0))
                w_score += (pts + po_bonus) * mult
            else:
                w_bench += pts
                w_score += (BENCH_POINTS_WEIGHT * pts) * mult
            break

    return w_starter, w_bench, w_score


def _fixed_capital_for_side(
    assets: list[dict[str, Any]], faab_value: float, trade_season: int
) -> float:
    """Return non-weekly asset score (unresolved picks, future resolved picks, FAAB)."""
    total = faab_value
    for asset in assets:
        if asset["asset_type"] != "PICK":
            continue
        is_future_resolved = (
            asset.get("pick_state") == "RESOLVED"
            and asset.get("pick_season") is not None
            and asset["pick_season"] != trade_season
        )
        if asset.get("pick_state") != "RESOLVED" or is_future_resolved:
            total += float(asset.get("trade_score", 0.0))
    return round(total, 2)


def _build_timeline_events(
    *,
    trade: Trade,
    effective_start_week: int,
    prop_team: Team,
    acc_team: Team,
    side_asset_hops: list[tuple[Team, list[tuple[dict[str, Any], list[tuple[int, int]]]]]],
    ctx: TradeEvalContext,
) -> list[dict[str, Any]]:
    """Build chronological timeline events (execution, flips, injuries, big games)."""
    events: list[dict[str, Any]] = [
        {
            "week": trade.week or effective_start_week,
            "player_id": 0,
            "player_name": "",
            "team_id": prop_team.id,
            "team_name": prop_team.team_name,
            "event_type": "TRADE_EXECUTED",
            "severity": "info",
            "title": "Trade Executed",
            "description": f"Trade executed between {prop_team.team_name} and {acc_team.team_name}",
        }
    ]

    for receiving_team, asset_hops_list in side_asset_hops:
        for asset, hops in asset_hops_list:
            display_name = asset.get("drafted_player_name") or asset["full_name"]
            if len(hops) > 1:
                for hop_idx in range(1, len(hops)):
                    fl_wk, dest_tid = hops[hop_idx]
                    dest_name = (
                        ctx.team_map[dest_tid].team_name
                        if dest_tid in ctx.team_map
                        else "another team"
                    )
                    events.append(
                        {
                            "week": fl_wk,
                            "player_id": asset["player_id"],
                            "player_name": display_name,
                            "team_id": receiving_team.id,
                            "team_name": receiving_team.team_name,
                            "event_type": "FLIPPED",
                            "severity": "info",
                            "title": f"Flipped: {display_name}",
                            "description": f"{display_name} was traded to {dest_name} in Week {fl_wk}",
                        }
                    )

            if (
                asset["asset_type"] == "PICK"
                and asset.get("pick_season") is not None
                and asset["pick_season"] != trade.season_year
            ):
                continue

            for wb in asset.get("weekly_breakdown", []):
                if not wb.get("on_acquiring_team"):
                    continue
                w_pts = wb["points"]
                w_num = wb["week"]
                if wb.get("slot_position") == "IR" or wb.get("injury_status") == "INJURY_RESERVE":
                    events.append(
                        {
                            "week": w_num,
                            "player_id": asset["player_id"],
                            "player_name": display_name,
                            "team_id": receiving_team.id,
                            "team_name": receiving_team.team_name,
                            "event_type": "INJURY_IR",
                            "severity": "danger",
                            "title": f"{display_name} Placed on IR",
                            "description": f"{display_name} placed on IR ({w_pts:.1f} pts)",
                        }
                    )
                elif wb.get("injury_status") == "OUT":
                    events.append(
                        {
                            "week": w_num,
                            "player_id": asset["player_id"],
                            "player_name": display_name,
                            "team_id": receiving_team.id,
                            "team_name": receiving_team.team_name,
                            "event_type": "INJURY_OUT",
                            "severity": "warning",
                            "title": f"{display_name} Ruled OUT",
                            "description": f"{display_name} ruled OUT ({w_pts:.1f} pts)",
                        }
                    )

                if wb.get("is_starter") and w_pts >= 20.0:
                    po_tag = " (Playoffs +25%)" if wb.get("is_playoff_game") else ""
                    events.append(
                        {
                            "week": w_num,
                            "player_id": asset["player_id"],
                            "player_name": display_name,
                            "team_id": receiving_team.id,
                            "team_name": receiving_team.team_name,
                            "event_type": "BIG_GAME",
                            "severity": "success",
                            "title": f"Big Game: {display_name}",
                            "description": f"{display_name} scored {w_pts:.1f} pts in Week {w_num}{po_tag}",
                        }
                    )
                elif not wb.get("is_starter") and w_pts >= 15.0:
                    events.append(
                        {
                            "week": w_num,
                            "player_id": asset["player_id"],
                            "player_name": display_name,
                            "team_id": receiving_team.id,
                            "team_name": receiving_team.team_name,
                            "event_type": "BENCH_BOOM",
                            "severity": "warning",
                            "title": f"Bench Boom: {display_name}",
                            "description": f"{display_name} scored {w_pts:.1f} pts on the bench in Week {w_num}",
                        }
                    )

    events.sort(key=lambda e: (e["week"], e["player_id"]))
    return events


def evaluate_trade(
    trade: Trade,
    items: list[TransactionItem],
    ctx: TradeEvalContext,
) -> dict[str, Any] | None:
    """Evaluate a single bilateral trade and produce the canonical TradeDetail payload."""
    prop_team = ctx.team_map.get(trade.proposing_team_id)
    acc_team = ctx.team_map.get(trade.accepting_team_id)
    if not prop_team or not acc_team:
        return None

    prop_mgr_id = prop_team.manager_id
    acc_mgr_id = acc_team.manager_id

    # Effective post-trade scoring window (strictly completed/scored weeks only).
    # Checks acquiring team AND any same-week flip-chain destination (including D/STs).
    trade_week = trade.week or 0
    if trade_week <= 0:
        effective_start_week = 1
    else:
        appeared_in_trade_week = False
        if (trade.season_year, trade_week) in ctx.scored_weeks:
            for it in items:
                if it.to_team_id and not _is_pick_item(it, ctx.player_map):
                    same_wk_hops = _trace_flip_chain(
                        season_year=trade.season_year,
                        origin_trade=trade,
                        origin_week=trade_week,
                        target_player_id=it.player_id,
                        receiving_team_id=it.to_team_id,
                        effective_start_week=trade_week,
                        all_season_trades=ctx.all_season_trades,
                    )
                    valid_tids = {tid for (h_wk, tid) in same_wk_hops if h_wk == trade_week}
                    cand_lineups = ctx.player_lineups.get((trade.season_year, it.player_id), [])
                    if any(
                        wl.week == trade_week and wl.team_id in valid_tids
                        for wl in cand_lineups
                    ):
                        appeared_in_trade_week = True
                        break
        effective_start_week = trade_week if appeared_in_trade_week else trade_week + 1

    scored_post_weeks = sorted(
        w
        for (y, w) in ctx.scored_weeks
        if y == trade.season_year and w >= effective_start_week
    )
    n_scored_weeks = len(scored_post_weeks)

    season_info = ctx.season_map.get(trade.season_year)
    regular_weeks = ctx.get_regular_season_weeks(trade.season_year)
    is_completed_season = bool(season_info.is_completed) if season_info else False
    expected_horizon = max(1, regular_weeks - effective_start_week + 1)
    season_horizon = max(n_scored_weeks, expected_horizon)
    season_progress = (
        1.0
        if is_completed_season
        else min(1.0, n_scored_weeks / float(season_horizon))
    )

    prop_items = [i for i in items if i.to_team_id == prop_team.id]
    acc_items = [i for i in items if i.to_team_id == acc_team.id]

    has_any_nfl_players = any(
        not _is_pick_item(it, ctx.player_map) for it in (prop_items + acc_items)
    )
    is_pure_pick_trade = not has_any_nfl_players

    def _eval_side_items(
        side_items: list[TransactionItem], recv_team: Team
    ) -> list[tuple[dict[str, Any], list[tuple[int, int]]]]:
        results: list[tuple[dict[str, Any], list[tuple[int, int]]]] = []
        for it in side_items:
            if _is_pick_item(it, ctx.player_map):
                results.append(
                    _evaluate_pick_asset(
                        item=it,
                        receiving_team=recv_team,
                        trade=trade,
                        effective_start_week=effective_start_week,
                        season_progress=season_progress,
                        is_pure_pick_trade=is_pure_pick_trade,
                        is_completed_season=is_completed_season,
                        ctx=ctx,
                    )
                )
            else:
                results.append(
                    _evaluate_player_asset(
                        item=it,
                        receiving_team=recv_team,
                        trade=trade,
                        effective_start_week=effective_start_week,
                        scored_post_weeks=scored_post_weeks,
                        ctx=ctx,
                    )
                )
        return results

    prop_evaluated = _eval_side_items(prop_items, prop_team)
    acc_evaluated = _eval_side_items(acc_items, acc_team)
    prop_assets = [a for a, _ in prop_evaluated]
    acc_assets = [a for a, _ in acc_evaluated]

    # Real 2-for-1 Waiver-Slot Credit (includes same-season RESOLVED draft picks as active slots)
    def _is_active_season_player_slot(asset: dict[str, Any]) -> bool:
        if asset["asset_type"] == "PLAYER":
            return True
        return bool(
            asset["asset_type"] == "PICK"
            and asset.get("pick_state") == "RESOLVED"
            and asset.get("pick_season") == trade.season_year
        )

    prop_active_players = [a for a in prop_assets if _is_active_season_player_slot(a)]
    acc_active_players = [a for a in acc_assets if _is_active_season_player_slot(a)]
    n_prop_p = len(prop_active_players)
    n_acc_p = len(acc_active_players)

    def _starts_per_week(player_assets: list[dict[str, Any]]) -> dict[int, int]:
        counts: dict[int, int] = defaultdict(int)
        for a in player_assets:
            for wb in a.get("weekly_breakdown", []):
                if wb["is_starter"]:
                    counts[wb["week"]] += 1
        return counts

    prop_starts_by_wk = _starts_per_week(prop_active_players)
    acc_starts_by_wk = _starts_per_week(acc_active_players)

    prop_waiver_by_wk: dict[int, float] = {}
    acc_waiver_by_wk: dict[int, float] = {}
    if n_prop_p > 0 and n_acc_p > 0:
        if n_prop_p < n_acc_p:
            for w in scored_post_weeks:
                extra = max(0, acc_starts_by_wk[w] - n_prop_p)
                if extra > 0:
                    prop_waiver_by_wk[w] = round(extra * WAIVER_SLOT_CREDIT_PER_WEEK, 2)
        elif n_acc_p < n_prop_p:
            for w in scored_post_weeks:
                extra = max(0, prop_starts_by_wk[w] - n_acc_p)
                if extra > 0:
                    acc_waiver_by_wk[w] = round(extra * WAIVER_SLOT_CREDIT_PER_WEEK, 2)

    prop_waiver_credit = round(sum(prop_waiver_by_wk.values()), 2)
    acc_waiver_credit = round(sum(acc_waiver_by_wk.values()), 2)

    # Bilateral FAAB (net out if both sides sent cash)
    raw_faab_prop = int(trade.faab_from_accepter or 0)
    raw_faab_acc = int(trade.faab_from_proposer or 0)
    if raw_faab_prop >= raw_faab_acc:
        faab_received_prop = raw_faab_prop - raw_faab_acc
        faab_received_acc = 0
    else:
        faab_received_prop = 0
        faab_received_acc = raw_faab_acc - raw_faab_prop

    faab_scale = 1.0 if (is_completed_season or is_pure_pick_trade) else season_progress
    faab_value_prop = round(faab_received_prop * FAAB_POINT_VALUE * faab_scale, 2)
    faab_value_acc = round(faab_received_acc * FAAB_POINT_VALUE * faab_scale, 2)

    def _summarize_side(
        team: Team,
        mgr_id: int,
        assets: list[dict[str, Any]],
        faab_recv: int,
        faab_val: float,
        waiver_credit: float,
    ) -> dict[str, Any]:
        starter_pts = round(sum(a["post_trade_starter_points"] for a in assets), 2)
        playoff_bonus = round(sum(a["post_trade_playoff_bonus_points"] for a in assets), 2)
        ros_pts = round(sum(a["post_trade_total_points"] for a in assets), 2)
        bench_pts = round(sum(a["post_trade_bench_points"] for a in assets), 2)
        pick_val = round(
            sum(a["trade_score"] for a in assets if a["asset_type"] == "PICK"), 2
        )
        total_score = round(
            sum(a["trade_score"] for a in assets) + faab_val + waiver_credit, 2
        )
        return {
            "team_id": team.id,
            "team_name": team.team_name,
            "logo_url": team.logo_url or ctx.mgr_avatar_map.get(mgr_id),
            "manager_id": mgr_id,
            "manager_name": ctx.mgr_map.get(mgr_id, ""),
            "assets_received": assets,
            "faab_received": faab_recv,
            "faab_value": faab_val,
            "total_starter_points_gained": starter_pts,
            "total_playoff_bonus_points": playoff_bonus,
            "total_ros_points_gained": ros_pts,
            "total_bench_points_gained": bench_pts,
            "waiver_slot_credit": waiver_credit,
            "total_pick_value_gained": pick_val,
            "total_trade_score": total_score,
            "grade": "INC",
        }

    side_a = _summarize_side(
        prop_team, prop_mgr_id, prop_assets, faab_received_prop, faab_value_prop, prop_waiver_credit
    )
    side_b = _summarize_side(
        acc_team, acc_mgr_id, acc_assets, faab_received_acc, faab_value_acc, acc_waiver_credit
    )

    is_pending = has_any_nfl_players and n_scored_weeks == 0

    side_a["grade"] = compute_trade_grade(
        side_a["total_trade_score"],
        side_b["total_trade_score"],
        side_starter_pts=side_a["total_starter_points_gained"],
        is_pending=is_pending,
    )
    side_b["grade"] = compute_trade_grade(
        side_b["total_trade_score"],
        side_a["total_trade_score"],
        side_starter_pts=side_b["total_starter_points_gained"],
        is_pending=is_pending,
    )

    score_a = side_a["total_trade_score"]
    score_b = side_b["total_trade_score"]
    score_diff = round(abs(score_a - score_b), 2)
    winner_share = compute_value_share(max(score_a, score_b), min(score_a, score_b))

    starter_diff = round(
        abs(side_a["total_starter_points_gained"] - side_b["total_starter_points_gained"]),
        2,
    )
    point_diff = starter_diff if starter_diff > 0.0 else score_diff

    if is_pending or score_diff < TRADE_TIE_MARGIN or winner_share < TRADE_WIN_MIN_SHARE:
        winner_mgr_id: int | None = None
    elif score_a > score_b:
        winner_mgr_id = prop_mgr_id
    else:
        winner_mgr_id = acc_mgr_id

    verdict_label = compute_verdict_label(score_diff, winner_share, is_pending)
    grade_summary = build_grade_summary(side_a, side_b, winner_mgr_id, score_diff, is_pending)

    timeline_events = _build_timeline_events(
        trade=trade,
        effective_start_week=effective_start_week,
        prop_team=prop_team,
        acc_team=acc_team,
        side_asset_hops=[(prop_team, prop_evaluated), (acc_team, acc_evaluated)],
        ctx=ctx,
    )

    # DRY Weekly Trajectory across scored post-trade weeks
    fixed_cap_a = _fixed_capital_for_side(prop_assets, faab_value_prop, trade.season_year)
    fixed_cap_b = _fixed_capital_for_side(acc_assets, faab_value_acc, trade.season_year)

    trajectory: list[dict[str, Any]] = []
    cum_starter_a = 0.0
    cum_bench_a = 0.0
    cum_score_a = 0.0
    cum_starter_b = 0.0
    cum_bench_b = 0.0
    cum_score_b = 0.0

    for idx, w in enumerate(scored_post_weeks, start=1):
        w_st_a, w_bn_a, w_sc_a = _compute_side_week_metrics(
            assets=prop_assets,
            trade_season=trade.season_year,
            week=w,
            waiver_credit_this_week=prop_waiver_by_wk.get(w, 0.0),
        )
        w_st_b, w_bn_b, w_sc_b = _compute_side_week_metrics(
            assets=acc_assets,
            trade_season=trade.season_year,
            week=w,
            waiver_credit_this_week=acc_waiver_by_wk.get(w, 0.0),
        )

        cum_starter_a += w_st_a
        cum_bench_a += w_bn_a
        cum_score_a += w_sc_a

        cum_starter_b += w_st_b
        cum_bench_b += w_bn_b
        cum_score_b += w_sc_b

        cap_ratio = idx / float(n_scored_weeks)
        side_a_cum_score = round(cum_score_a + fixed_cap_a * cap_ratio, 2)
        side_b_cum_score = round(cum_score_b + fixed_cap_b * cap_ratio, 2)
        diff = round(abs(side_a_cum_score - side_b_cum_score), 2)

        leading_team_id: int | None = None
        if diff >= 1.0:
            leading_team_id = prop_team.id if side_a_cum_score > side_b_cum_score else acc_team.id

        w_events = [
            e
            for e in timeline_events
            if e["week"] == w or (idx == 1 and e["week"] < w)
        ]

        trajectory.append(
            {
                "week": w,
                "is_playoff_week": ctx.is_playoff_week(trade.season_year, w),
                "side_a_starter_points": round(w_st_a, 2),
                "side_a_bench_points": round(w_bn_a, 2),
                "side_a_cumulative_starter_points": round(cum_starter_a, 2),
                "side_a_cumulative_total_points": round(cum_starter_a + cum_bench_a, 2),
                "side_a_cumulative_score": side_a_cum_score,
                "side_b_starter_points": round(w_st_b, 2),
                "side_b_bench_points": round(w_bn_b, 2),
                "side_b_cumulative_starter_points": round(cum_starter_b, 2),
                "side_b_cumulative_total_points": round(cum_starter_b + cum_bench_b, 2),
                "side_b_cumulative_score": side_b_cum_score,
                "cumulative_score_differential": diff,
                "leading_team_id": leading_team_id,
                "events": w_events,
            }
        )

    executed_at_str = (
        _utc_dt(trade.executed_at).isoformat().replace("+00:00", "Z")
        if trade.executed_at
        else None
    )

    return {
        "trade_id": trade.id,
        "season_year": trade.season_year,
        "week": trade.week,
        "executed_at": executed_at_str,
        "espn_transaction_id": trade.espn_transaction_id,
        "sides": [side_a, side_b],
        "winner_manager_id": winner_mgr_id,
        "point_differential": point_diff,
        "score_differential": score_diff,
        "scored_weeks_count": n_scored_weeks,
        "verdict_label": verdict_label,
        "grade_summary": grade_summary,
        "is_projected": is_pending,
        "weekly_trajectory": trajectory,
        "timeline_events": timeline_events,
    }
