"""backend/services/trades/rankings.py - Lineup Hygiene & Positional Rankings.

Provides:
  - Canonical pick vs. ESPN D/ST negative ID helpers (`-16001..-16034` are NFL D/STs).
  - Weekly lineup deduplication (preserving negative starts over 0-pt bench rows)
    and cross-season position inference (resolving legacy 'FLEX' player rows from
    lineup slots, stats signals, and D/ST IDs without polluting WR ranks).
  - Superflex / 2QB league detection from `season.roster_slots`.
  - True post-trade ROS positional rankings using standard competition ranking
    (`1, 2, 2, 4`) on total post-trade ROS points.
  - Preserved season-to-date positional & composite tier rankings used by
    `backend/services/drafts_service.py`.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from backend.models.lineup import WeeklyLineup
from backend.models.player import Player

POSITION_BASELINES: dict[str, float] = {
    "RB": 10.0,
    "WR": 9.7,
    "TE": 9.8,
    "QB": 16.7,
    "FLEX": 9.8,
    "D/ST": 6.0,
    "K": 7.0,
}

STANDARD_POSITIONS = frozenset({"QB", "RB", "WR", "TE", "K", "D/ST"})


def is_dst_player_id(player_id: int) -> bool:
    """Return True for ESPN NFL team defense IDs (`-16001` through `-16034`)."""
    return -17000 <= player_id <= -16000


def is_pick_player_id(player_id: int) -> bool:
    """Return True for synthetic draft-pick placeholder IDs (explicitly excluding D/STs)."""
    return (-15000 < player_id < 0) or (player_id <= -100000)


def _dedupe_lineups_by_week(lineups: list[WeeklyLineup]) -> list[WeeklyLineup]:
    """Deduplicate a player's WeeklyLineup rows so mid-week trades never double-count a week.

    Prefers starter rows and non-zero actual scores (including negative D/ST or QB scores)
    over 0.0 bench placeholders.
    """
    by_wk: dict[int, WeeklyLineup] = {}
    for wl in lineups:
        existing = by_wk.get(wl.week)
        if existing is None:
            by_wk[wl.week] = wl
        else:
            curr_pts = float(wl.actual_points or 0.0)
            prev_pts = float(existing.actual_points or 0.0)
            curr_key = (
                1 if wl.is_starter else 0,
                1 if curr_pts != 0.0 else 0,
                abs(curr_pts),
                float(wl.projected_points or 0.0),
                int(wl.id or 0),
            )
            prev_key = (
                1 if existing.is_starter else 0,
                1 if prev_pts != 0.0 else 0,
                abs(prev_pts),
                float(existing.projected_points or 0.0),
                int(existing.id or 0),
            )
            if curr_key > prev_key:
                by_wk[wl.week] = wl
    return [by_wk[k] for k in sorted(by_wk.keys())]


def _has_played_week(wl: WeeklyLineup, scored_weeks: set[int] | None = None) -> bool:
    """Determine if the player actually recorded fantasy stats or participated in a concluded game."""
    if float(wl.actual_points or 0.0) != 0.0:
        return True
    if isinstance(wl.weekly_stats, dict) and any(
        k in wl.weekly_stats
        for k in (
            "receptions",
            "rushing_yards",
            "receiving_yards",
            "passing_yards",
            "touchdowns",
            "fumbles",
            "field_goals",
        )
    ):
        return True
    if scored_weeks is not None and wl.week not in scored_weeks:
        return False
    if getattr(wl, "slot_position", "BE") != "IR" and float(wl.projected_points or 0.0) >= 2.0:
        inj_status = (
            wl.weekly_stats.get("injury_status")
            if isinstance(wl.weekly_stats, dict)
            else None
        )
        if inj_status not in ("OUT", "INJURY_RESERVE", "DOUBTFUL", "SUSPENSION"):
            return True
    return False


def infer_player_position(
    player_id: int,
    player: Player | None,
    lineups: list[WeeklyLineup],
) -> str:
    """Resolve a player's canonical fantasy position, fixing legacy 'FLEX' defaults.

    Checks pick IDs before D/ST IDs, inspects cross-season lineup slots and
    `weekly_stats` signals (`passing_yards`, `field_goals`, rushing vs receiving),
    and leaves truly indeterminate rows as `'FLEX'` so they never pollute WR ranks.
    """
    default_pos = (player.default_position or "").strip().upper() if player else ""
    if default_pos == "PICK" or is_pick_player_id(player_id):
        return "PICK"
    if default_pos in STANDARD_POSITIONS:
        return default_pos

    full_name = (player.full_name or "") if player else ""
    if is_dst_player_id(player_id) or "D/ST" in full_name.upper():
        return "D/ST"

    slot_counts: dict[str, int] = defaultdict(int)
    pass_yds = 0
    rush_yds = 0
    rec_yds = 0
    receptions = 0
    field_goals = 0
    has_pass_decimal_fp = False
    for wl in lineups:
        slot = str(wl.slot_position or "").strip().upper()
        if slot in STANDARD_POSITIONS:
            slot_counts[slot] += 1
        stats = wl.weekly_stats if isinstance(wl.weekly_stats, dict) else {}
        pass_yds += int(stats.get("passing_yards") or stats.get("3") or 0)
        rush_yds += int(stats.get("rushing_yards") or stats.get("24") or 0)
        rec_yds += int(stats.get("receiving_yards") or stats.get("42") or 0)
        receptions += int(stats.get("receptions") or stats.get("53") or 0)
        field_goals += int(stats.get("field_goals") or 0)
        # 0.04 pts/passing-yard produces hundredths digits 2, 4, 6, 8 (never produced by rush/rec/PPR)
        pts_val = float(wl.actual_points or 0.0)
        if pts_val != 0.0 and (round(abs(pts_val) * 100) % 10) not in (0, 5):
            has_pass_decimal_fp = True

    if slot_counts:
        return max(slot_counts.items(), key=lambda x: (x[1], x[0]))[0]

    if pass_yds >= 25 or has_pass_decimal_fp:
        return "QB"
    if field_goals > 0 and rush_yds == 0 and rec_yds == 0:
        return "K"
    if rush_yds >= 30 and rush_yds >= rec_yds and receptions <= 3:
        return "RB"

    return "FLEX"


def is_superflex_league(roster_slots: dict[str, Any] | None) -> bool:
    """Return True if season roster_slots indicate a 2QB or Superflex (OP) league."""
    if not isinstance(roster_slots, dict) or not roster_slots:
        return False
    qb_count = int(roster_slots.get("QB") or roster_slots.get("0") or 0)
    op_count = int(
        roster_slots.get("OP")
        or roster_slots.get("SUPERFLEX")
        or roster_slots.get("SF")
        or roster_slots.get("7")
        or 0
    )
    return qb_count >= 2 or op_count >= 1


def compute_ros_positional_ranks(
    season_year: int,
    start_week: int,
    player_lineups: dict[tuple[int, int], list[WeeklyLineup]],
    player_map: dict[int, Player],
    inferred_pos_map: dict[tuple[int, int], str] | None = None,
) -> dict[int, int]:
    """Rank all rostered players in a season by total post-trade ROS points at their position.

    Uses standard competition ranking (`1, 2, 2, 4`) on rounded 2-decimal ROS points
    so tied players always receive the same rank and multiplier. Unresolved `'FLEX'`
    players are excluded so they never pollute the WR bucket.
    """
    by_pos: dict[str, list[tuple[int, float]]] = defaultdict(list)

    for (s_yr, pid), raw_lineups in player_lineups.items():
        if s_yr != season_year:
            continue
        pos = (
            inferred_pos_map.get((s_yr, pid))
            if inferred_pos_map is not None
            else None
        )
        if not pos:
            pos = infer_player_position(pid, player_map.get(pid), raw_lineups)
        if pos not in STANDARD_POSITIONS:
            continue

        deduped = _dedupe_lineups_by_week(
            [wl for wl in raw_lineups if wl.week >= start_week]
        )
        total_ros_pts = round(sum(float(wl.actual_points or 0.0) for wl in deduped), 2)
        by_pos[pos].append((pid, total_ros_pts))

    ranks: dict[int, int] = {}
    for p_list in by_pos.values():
        p_list.sort(key=lambda item: (-item[1], item[0]))
        prev_pts: float | None = None
        current_rank = 0
        for idx, (pid, pts) in enumerate(p_list, start=1):
            if prev_pts is None or pts != prev_pts:
                current_rank = idx
                prev_pts = pts
            ranks[pid] = current_rank

    return ranks


# ---------------------------------------------------------------------------
# Preserved Season-to-Date Ranking Helpers (consumed by drafts_service.py)
# ---------------------------------------------------------------------------


def get_tier_info(rank: int | None) -> tuple[float, str | None]:
    """Return positional tier multiplier and descriptive tier label for draft rosters."""
    if rank is None or rank <= 0:
        return 1.00, None
    if rank <= 3:
        return 1.25, "Tier 1 - Elite Anchor"
    if rank <= 8:
        return 1.10, "Tier 2 - High-End Starter"
    if rank <= 16:
        return 1.00, "Tier 3 - Solid Starter"
    if rank <= 24:
        return 0.90, "Tier 4 - Flex / Low Starter"
    return 0.75, "Tier 5 - Replacement Level"


def compute_positional_ranks(
    season_year: int,
    effective_start_week: int,
    player_lineups: dict[tuple[int, int], list[WeeklyLineup]],
    player_map: dict[int, Player],
) -> dict[int, int]:
    """Calculate 1-based positional rank based purely on PPG in games played."""
    scored_season_weeks: set[int] = set()
    for (s_yr, _p_id), lineups in player_lineups.items():
        if s_yr != season_year:
            continue
        for wl in lineups:
            if wl.week >= 1 and float(wl.actual_points or 0.0) != 0.0:
                scored_season_weeks.add(wl.week)

    player_pre_metrics: dict[int, tuple[str, float, float, int]] = {}
    for (s_yr, p_id), raw_lineups in player_lineups.items():
        if s_yr != season_year:
            continue
        lineups = _dedupe_lineups_by_week(raw_lineups)
        p = player_map.get(p_id)
        pos = p.default_position if p and p.default_position else "FLEX"
        pre_l = [
            wl
            for wl in lineups
            if 1 <= wl.week < effective_start_week and _has_played_week(wl, scored_season_weeks)
        ]
        if pre_l:
            tot_pts = sum(float(wl.actual_points or 0.0) for wl in pre_l)
            ppg = tot_pts / len(pre_l)
        else:
            all_l = [
                wl
                for wl in lineups
                if wl.week >= 1 and _has_played_week(wl, scored_season_weeks)
            ]
            tot_pts = sum(float(wl.actual_points or 0.0) for wl in all_l)
            ppg = (tot_pts / len(all_l)) if all_l else 0.0
        bucket_pos = "WR" if pos == "FLEX" else pos
        player_pre_metrics[p_id] = (bucket_pos, ppg, tot_pts, p_id)

    by_pos: dict[str, list[tuple[int, float, float, int]]] = defaultdict(list)
    for p_id, (pos, ppg, tot_pts, _) in player_pre_metrics.items():
        by_pos[pos].append((p_id, ppg, tot_pts, p_id))

    ranks: dict[int, int] = {}
    for p_list in by_pos.values():
        p_list.sort(key=lambda x: (-x[1], -x[2], x[3]))
        for r, (p_id, _, _, _) in enumerate(p_list, 1):
            ranks[p_id] = r

    return ranks


def compute_tier_ranks(
    season_year: int,
    effective_start_week: int,
    player_lineups: dict[tuple[int, int], list[WeeklyLineup]],
    player_map: dict[int, Player],
) -> dict[int, int]:
    """Calculate 1-based composite season-to-date tier rank for draft roster summaries."""
    window_weeks: set[int] = set()
    all_season_weeks: set[int] = set()
    for (s_yr, _p_id), lineups in player_lineups.items():
        if s_yr != season_year:
            continue
        for wl in lineups:
            if wl.week >= 1 and float(wl.actual_points or 0.0) != 0.0:
                all_season_weeks.add(wl.week)
                if wl.week < effective_start_week:
                    window_weeks.add(wl.week)

    elapsed_window_weeks = max(len(window_weeks), 1)
    elapsed_season_weeks = max(len(all_season_weeks), 1)

    player_pre_metrics: dict[int, tuple[str, float, float, int]] = {}
    for (s_yr, p_id), raw_lineups in player_lineups.items():
        if s_yr != season_year:
            continue
        lineups = _dedupe_lineups_by_week(raw_lineups)
        p = player_map.get(p_id)
        pos = p.default_position if p and p.default_position else "FLEX"
        baseline = POSITION_BASELINES.get(pos, 9.8)

        pre_all = sorted(
            [wl for wl in lineups if 1 <= wl.week < effective_start_week],
            key=lambda x: x.week,
        )
        pre_l = [wl for wl in pre_all if _has_played_week(wl, all_season_weeks)]

        if pre_l:
            target_all = pre_all
            target_played = pre_l
            elapsed_wks = elapsed_window_weeks
            target_scored_set = window_weeks
        else:
            target_all = sorted(
                [wl for wl in lineups if wl.week >= 1],
                key=lambda x: x.week,
            )
            target_played = [wl for wl in target_all if _has_played_week(wl, all_season_weeks)]
            elapsed_wks = elapsed_season_weeks
            target_scored_set = all_season_weeks

        tot_pts = sum(float(wl.actual_points or 0.0) for wl in target_played)
        n_played = len(target_played)

        played_wk_nums = {wl.week for wl in target_played}
        inactive_rostered_wks = sum(
            1
            for wl in target_all
            if wl.week in target_scored_set and wl.week not in played_wk_nums
        )
        active_elapsed_wks = max(elapsed_wks - inactive_rostered_wks, n_played, 1)

        season_pace = tot_pts / active_elapsed_wks
        regressed_ppg = (
            (tot_pts + 2.0 * baseline) / (n_played + 2.0) if n_played > 0 else 0.0
        )

        proj_vals = [
            float(wl.projected_points or 0.0)
            for wl in target_all
            if float(wl.projected_points or 0.0) > 0.5
        ]
        latest_wl = target_all[-1] if target_all else None
        latest_proj = float(latest_wl.projected_points or 0.0) if latest_wl else 0.0
        if proj_vals:
            recent_slice = proj_vals[-3:]
            recent_proj = sum(recent_slice) / len(recent_slice)
            season_proj = sum(proj_vals) / len(proj_vals)
            if latest_proj > 0.5:
                proj_ppg = 0.50 * latest_proj + 0.30 * recent_proj + 0.20 * season_proj
            else:
                proj_ppg = 0.65 * recent_proj + 0.35 * season_proj
        else:
            proj_ppg = regressed_ppg

        if n_played == 0 and not proj_vals:
            composite_score = 0.0
        else:
            composite_score = (
                0.30 * season_pace + 0.30 * regressed_ppg + 0.40 * proj_ppg
            )

        if latest_wl is not None:
            latest_slot = getattr(latest_wl, "slot_position", "BE")
            latest_stats = (
                latest_wl.weekly_stats if isinstance(latest_wl.weekly_stats, dict) else {}
            )
            latest_inj = latest_stats.get("injury_status")
            latest_injured = bool(latest_stats.get("injured", False))
            two_wk_zero = (
                len(target_all) >= 2
                and float(target_all[-1].projected_points or 0.0) < 0.5
                and float(target_all[-1].actual_points or 0.0) == 0.0
                and float(target_all[-2].projected_points or 0.0) < 0.5
                and float(target_all[-2].actual_points or 0.0) == 0.0
            )
            if (
                latest_slot == "IR"
                or latest_inj in ("INJURY_RESERVE", "OUT", "DOUBTFUL", "SUSPENSION")
                or (latest_injured and latest_proj < 0.5)
                or two_wk_zero
            ):
                composite_score *= 0.15

        bucket_pos = "WR" if pos == "FLEX" else pos
        player_pre_metrics[p_id] = (bucket_pos, composite_score, tot_pts, p_id)

    by_pos: dict[str, list[tuple[int, float, float, int]]] = defaultdict(list)
    for p_id, (pos, comp_score, tot_pts, _) in player_pre_metrics.items():
        by_pos[pos].append((p_id, comp_score, tot_pts, p_id))

    ranks: dict[int, int] = {}
    for p_list in by_pos.values():
        p_list.sort(key=lambda x: (-x[1], -x[2], x[3]))
        for r, (p_id, _, _, _) in enumerate(p_list, 1):
            ranks[p_id] = r

    return ranks
