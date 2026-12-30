"""backend/services/hall_of_fame_service.py - Hall of Fame & Trophy Room Query Service.

Purpose:
    Computes all-time championship banners (The Rafters), featured champion spotlight,
    and Trophy Room season accolades with strict championship-week gating for active seasons.
"""

from __future__ import annotations

import math
from typing import Any

from sqlalchemy.orm import Session

from backend.models.earnings import EarningsLedger
from backend.models.lineup import WeeklyLineup
from backend.models.manager import Manager
from backend.models.matchup import Matchup
from backend.models.player import Player
from backend.models.season import Season
from backend.models.team import Team
from backend.services.trades.rankings import (
    _dedupe_lineups_by_week,
    infer_player_position,
)
from backend.services.trades.service import _extract_matchup_scoring_periods
from backend.services.trophy_room_service import (
    SLOT_SORT_ORDER,
    _format_lineup_player,
    compute_season_accolades,
    is_season_eligible_for_trophy_room,
)

ROLE_TITLES = [
    "TITLE GAME MVP",
    "TOP SCORER",
    "KEY STARTER",
    "KEY STARTER",
]


def _format_stats_summary(stats: dict[str, Any], points: float) -> str:
    """Format player boxscore statistics into a concise highlight string."""
    parts: list[str] = []
    tds = stats.get("touchdowns")
    if tds is not None and tds > 0:
        parts.append(f"{tds} TD{'s' if tds > 1 else ''}")
    pass_yds = stats.get("passing_yards")
    if pass_yds is not None and pass_yds > 0:
        parts.append(f"{pass_yds} Pass Yds")
    rush_yds = stats.get("rushing_yards")
    if rush_yds is not None and rush_yds > 0:
        parts.append(f"{rush_yds} Rush Yds")
    rec_yds = stats.get("receiving_yards")
    if rec_yds is not None and rec_yds > 0:
        parts.append(f"{rec_yds} Rec Yds")
    rec = stats.get("receptions")
    if rec is not None and rec > 0:
        parts.append(f"{rec} Rec")

    if parts:
        return " • ".join(parts[:2])
    return f"{points:.2f} Fantasy Pts"


def get_hall_of_fame(
    session: Session,
    season_year: int | None = None,
    *,
    is_all_time: bool = False,
) -> dict[str, Any]:
    """Retrieve championship banners, featured champion spotlight, and Trophy Room accolades.

    Gating rules:
      - `?season=all` (`is_all_time=True`): returns all championship banners for The Rafters
        with `selected_season=None`, `featured_champion=None`, `season_accolades=None`.
      - Completed seasons: always in `available_seasons` with `is_in_progress=False`.
      - Active uncompleted seasons: included in `available_seasons` ONLY once the season
        reaches championship week (`effective_week >= final_start_week`), with
        `is_in_progress=True`. Before championship week, omitted from `available_seasons`;
        explicitly querying `?season=<active_mid_season_year>` returns `200 OK` with
        `selected_season=YYYY`, `featured_champion=None`, `season_accolades=None`.
    """
    completed_seasons = (
        session.query(Season)
        .filter(Season.is_completed.is_(True))
        .order_by(Season.season_year.asc())
        .all()
    )
    all_seasons = session.query(Season).order_by(Season.season_year.asc()).all()
    season_map = {s.season_year: s for s in all_seasons}
    target_seasons = completed_seasons if completed_seasons else all_seasons

    hof_numbers: dict[int, int] = {
        s.season_year: idx + 1 for idx, s in enumerate(target_seasons)
    }

    managers = session.query(Manager).all()
    manager_map = {m.id: m for m in managers}

    teams = session.query(Team).all()
    team_map = {t.id: t for t in teams}

    earnings = session.query(EarningsLedger).all()
    earnings_by_team_season: dict[tuple[int, int], float] = {}
    for e in earnings:
        key = (e.season_year, e.team_id)
        earnings_by_team_season[key] = earnings_by_team_season.get(key, 0.0) + float(e.amount)

    # Pre-fetch max WINNERS_BRACKET week per season for championship-week gating
    wb_matchups = (
        session.query(Matchup.season_year, Matchup.week)
        .filter(Matchup.matchup_type == "WINNERS_BRACKET")
        .all()
    )
    max_wb_week_by_season: dict[int, int] = {}
    for s_yr, wk in wb_matchups:
        if wk is not None and wk > max_wb_week_by_season.get(s_yr, 0):
            max_wb_week_by_season[s_yr] = int(wk)

    # Extract championship banners for all completed seasons
    banners: list[dict[str, Any]] = []
    season_champions: dict[int, dict[str, Any]] = {}

    for season in target_seasons:
        year = season.season_year

        champ_team = next(
            (t for t in teams if t.season_year == year and t.final_standing == 1),
            None,
        )
        if not champ_team:
            champ_earnings = (
                session.query(EarningsLedger)
                .filter(
                    EarningsLedger.season_year == year,
                    EarningsLedger.entry_type == "CHAMPION",
                )
                .first()
            )
            if champ_earnings:
                champ_team = team_map.get(champ_earnings.team_id)

        if not champ_team:
            continue

        champ_matchup = (
            session.query(Matchup)
            .filter(
                Matchup.season_year == year,
                Matchup.matchup_type == "WINNERS_BRACKET",
                Matchup.is_completed.is_(True),
                (Matchup.home_team_id == champ_team.id) | (Matchup.away_team_id == champ_team.id),
            )
            .order_by(Matchup.week.desc(), Matchup.id.desc())
            .first()
        )

        runner_up_team: Team | None = None
        winning_score = 0.0
        runner_up_score = 0.0
        champ_week = season.regular_season_weeks + 3

        if champ_matchup:
            champ_week = champ_matchup.week
            if champ_matchup.home_team_id == champ_team.id:
                winning_score = float(champ_matchup.home_score)
                runner_up_score = float(champ_matchup.away_score)
                runner_up_team = (
                    team_map.get(champ_matchup.away_team_id)
                    if champ_matchup.away_team_id
                    else None
                )
            else:
                winning_score = float(champ_matchup.away_score)
                runner_up_score = float(champ_matchup.home_score)
                runner_up_team = team_map.get(champ_matchup.home_team_id)

        if not runner_up_team:
            runner_up_team = next(
                (t for t in teams if t.season_year == year and t.final_standing == 2),
                None,
            )

        champ_mgr = manager_map.get(champ_team.manager_id)
        co_mgr = manager_map.get(champ_team.co_manager_id) if champ_team.co_manager_id else None
        runner_up_mgr = manager_map.get(runner_up_team.manager_id) if runner_up_team else None

        tot_earnings = round(earnings_by_team_season.get((year, champ_team.id), 0.0), 2)
        margin = round(abs(winning_score - runner_up_score), 2)

        banner_data = {
            "season_year": year,
            "team_id": champ_team.id,
            "team_name": champ_team.team_name,
            "team_abbrev": champ_team.team_abbrev or champ_team.team_name[:3].upper(),
            "logo_url": champ_team.logo_url,
            "manager_id": champ_mgr.id if champ_mgr else champ_team.manager_id,
            "manager_name": champ_mgr.display_name if champ_mgr else "Champion Manager",
            "avatar_url": champ_mgr.avatar_url if champ_mgr else None,
            "co_manager_id": co_mgr.id if co_mgr else None,
            "co_manager_name": co_mgr.display_name if co_mgr else None,
            "wins": champ_team.wins,
            "losses": champ_team.losses,
            "ties": champ_team.ties,
            "points_for": round(float(champ_team.points_for or 0.0), 2),
            "points_against": round(float(champ_team.points_against or 0.0), 2),
            "regular_season_finish": (
                f"Seed #{champ_team.playoff_seed}" if champ_team.playoff_seed else "1st Place"
            ),
            "championship_score": round(winning_score, 2),
            "runner_up_team_id": runner_up_team.id if runner_up_team else None,
            "runner_up_team_name": runner_up_team.team_name if runner_up_team else "Runner-Up",
            "runner_up_manager_name": runner_up_mgr.display_name if runner_up_mgr else None,
            "runner_up_score": round(runner_up_score, 2),
            "margin_of_victory": margin,
            "total_earnings": tot_earnings,
            "payout_amount": float(season.champion_payout),
        }
        banners.append(banner_data)

        season_champions[year] = {
            "banner": banner_data,
            "champ_matchup": champ_matchup,
            "champ_matchup_id": champ_matchup.id if champ_matchup else None,
            "champ_week": champ_week,
            "champ_team": champ_team,
            "champ_mgr": champ_mgr,
            "co_mgr": co_mgr,
            "runner_up_team": runner_up_team,
            "runner_up_mgr": runner_up_mgr,
            "winning_score": winning_score,
            "runner_up_score": runner_up_score,
            "margin": margin,
            "season": season,
        }

    banners.sort(key=lambda b: b["season_year"], reverse=True)
    banner_seasons = [b["season_year"] for b in banners]
    reigning_year = (
        banner_seasons[0]
        if banner_seasons
        else (target_seasons[-1].season_year if target_seasons else 2023)
    )

    # Championship-Week Gate: only completed seasons + active seasons in championship week
    eligible_seasons = sorted(
        [
            s.season_year
            for s in all_seasons
            if is_season_eligible_for_trophy_room(
                s, max_winners_bracket_week=max_wb_week_by_season.get(s.season_year, 0)
            )
        ],
        reverse=True,
    )
    available_seasons = eligible_seasons if eligible_seasons else banner_seasons

    # All-Time Rafters mode: fast return with banners only
    if is_all_time:
        return {
            "reigning_champion_year": reigning_year,
            "selected_season": None,
            "available_seasons": available_seasons,
            "banners": banners,
            "featured_champion": None,
            "championship_pending": None,
            "season_accolades": None,
        }

    # Resolve selected season:
    # - If explicit ?season=YYYY matches an existing season (even an ineligible active mid-season year),
    #   keep selected_season=YYYY so the UI can cleanly render "Unlocks Championship Week" when accolades=None.
    # - If omitted, default to the latest eligible season (live championship week if active, else reigning champion).
    if season_year is not None and (season_year in available_seasons or season_year in season_map):
        selected_year = season_year
    else:
        selected_year = available_seasons[0] if available_seasons else reigning_year

    selected_is_eligible = selected_year in available_seasons

    featured_meta = season_champions.get(selected_year) if selected_is_eligible else None
    featured_champion: dict[str, Any] | None = None
    if featured_meta:
        b = featured_meta["banner"]
        c_team = featured_meta["champ_team"]
        c_mgr = featured_meta["champ_mgr"]
        co_m = featured_meta["co_mgr"]
        r_team = featured_meta["runner_up_team"]
        r_mgr = featured_meta["runner_up_mgr"]
        w_score = featured_meta["winning_score"]
        r_score = featured_meta["runner_up_score"]
        champ_wk = featured_meta["champ_week"]
        champ_matchup_obj = featured_meta["champ_matchup"]
        hof_num = hof_numbers.get(selected_year, 1)

        champ_weeks = (
            sorted(_extract_matchup_scoring_periods(champ_matchup_obj))
            if champ_matchup_obj is not None
            else [champ_wk]
        )
        if not champ_weeks:
            champ_weeks = [champ_wk]

        final_team_ids = [c_team.id] + ([r_team.id] if r_team else [])
        finals_lineups = (
            session.query(WeeklyLineup)
            .filter(
                WeeklyLineup.season_year == selected_year,
                WeeklyLineup.week.in_(champ_weeks),
                WeeklyLineup.team_id.in_(final_team_ids),
            )
            .all()
        )

        finals_player_ids = {wl.player_id for wl in finals_lineups}
        finals_player_map: dict[int, Player] = {}
        finals_pos_rows: dict[int, list[WeeklyLineup]] = {}
        if finals_player_ids:
            for p in (
                session.query(Player)
                .filter(Player.espn_player_id.in_(finals_player_ids))
                .all()
            ):
                finals_player_map[p.espn_player_id] = p
            for wl_row in (
                session.query(WeeklyLineup)
                .filter(
                    WeeklyLineup.season_year == selected_year,
                    WeeklyLineup.player_id.in_(finals_player_ids),
                )
                .all()
            ):
                finals_pos_rows.setdefault(wl_row.player_id, []).append(wl_row)

        finals_inferred_pos: dict[int, str] = {
            pid: infer_player_position(
                pid, finals_player_map.get(pid), finals_pos_rows.get(pid, [])
            )
            for pid in finals_player_ids
        }

        def _build_team_finals_lineups(
            team_id: int | None,
        ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
            if team_id is None:
                return [], []
            team_rows = [wl for wl in finals_lineups if wl.team_id == team_id]
            if not team_rows:
                return [], []

            if len(champ_weeks) == 1:
                deduped_by_pid: dict[int, WeeklyLineup] = {}
                for wl in team_rows:
                    prev = deduped_by_pid.get(wl.player_id)
                    if prev is None or (wl.is_starter and not prev.is_starter):
                        deduped_by_pid[wl.player_id] = wl
                formatted = [
                    _format_lineup_player(wl, finals_player_map, finals_inferred_pos)
                    for wl in deduped_by_pid.values()
                ]
            else:
                # Aggregate multi-week finals by (player_id, is_starter) so starters
                # and bench sums match the exact multi-week championship totals.
                rows_by_pid_week: dict[int, list[WeeklyLineup]] = {}
                for wl in team_rows:
                    rows_by_pid_week.setdefault(wl.player_id, []).append(wl)

                grouped: dict[tuple[int, bool], dict[str, Any]] = {}
                for pid, p_rows in rows_by_pid_week.items():
                    for wl in _dedupe_lineups_by_week(p_rows):
                        gkey = (pid, bool(wl.is_starter))
                        if gkey not in grouped:
                            grouped[gkey] = _format_lineup_player(
                                wl, finals_player_map, finals_inferred_pos
                            )
                        else:
                            grouped[gkey]["actual_points"] = round(
                                grouped[gkey]["actual_points"]
                                + float(wl.actual_points or 0.0),
                                2,
                            )
                            grouped[gkey]["projected_points"] = round(
                                grouped[gkey]["projected_points"]
                                + float(wl.projected_points or 0.0),
                                2,
                            )
                formatted = list(grouped.values())

            starters = sorted(
                [p for p in formatted if p["is_starter"]],
                key=lambda x: (
                    SLOT_SORT_ORDER.get(x["slot_position"], 99),
                    -x["actual_points"],
                ),
            )
            bench = sorted(
                [p for p in formatted if not p["is_starter"]],
                key=lambda x: (
                    -x["actual_points"],
                    SLOT_SORT_ORDER.get(x["default_position"], 99),
                ),
            )
            return starters, bench

        champ_starters, champ_bench = _build_team_finals_lineups(c_team.id)
        runner_starters, runner_bench = _build_team_finals_lineups(
            r_team.id if r_team else None
        )

        champ_proj_sum = round(sum(p["projected_points"] for p in champ_starters), 2)
        runner_proj_sum = round(sum(p["projected_points"] for p in runner_starters), 2)
        if champ_matchup_obj is not None:
            if champ_proj_sum == 0.0:
                raw_cp = (
                    champ_matchup_obj.home_projected
                    if champ_matchup_obj.home_team_id == c_team.id
                    else champ_matchup_obj.away_projected
                )
                if raw_cp is not None:
                    champ_proj_sum = round(float(raw_cp), 2)
            if runner_proj_sum == 0.0:
                raw_rp = (
                    champ_matchup_obj.away_projected
                    if champ_matchup_obj.home_team_id == c_team.id
                    else champ_matchup_obj.home_projected
                )
                if raw_rp is not None:
                    runner_proj_sum = round(float(raw_rp), 2)

        champ_bench_pts = round(sum(p["actual_points"] for p in champ_bench), 2)
        runner_bench_pts = round(sum(p["actual_points"] for p in runner_bench), 2)

        top_lineups = (
            session.query(WeeklyLineup, Player)
            .join(Player, WeeklyLineup.player_id == Player.espn_player_id)
            .filter(
                WeeklyLineup.season_year == selected_year,
                WeeklyLineup.week.in_(champ_weeks),
                WeeklyLineup.team_id == c_team.id,
                WeeklyLineup.is_starter.is_(True),
            )
            .order_by(WeeklyLineup.actual_points.desc())
            .limit(4)
            .all()
        )

        if len(top_lineups) < 4:
            top_lineups = (
                session.query(WeeklyLineup, Player)
                .join(Player, WeeklyLineup.player_id == Player.espn_player_id)
                .filter(
                    WeeklyLineup.season_year == selected_year,
                    WeeklyLineup.team_id == c_team.id,
                    WeeklyLineup.is_starter.is_(True),
                )
                .order_by(WeeklyLineup.actual_points.desc())
                .limit(4)
                .all()
            )

        top_players: list[dict[str, Any]] = []
        for idx, (lineup, player) in enumerate(top_lineups):
            pts = float(lineup.actual_points)
            pct = round((pts / w_score) * 100, 1) if w_score > 0 else 0.0
            role_title = ROLE_TITLES[idx] if idx < len(ROLE_TITLES) else "KEY FACTOR"
            stats_str = _format_stats_summary(lineup.weekly_stats, pts)

            top_players.append(
                {
                    "rank": idx + 1,
                    "player_id": player.espn_player_id,
                    "full_name": player.full_name,
                    "default_position": player.default_position,
                    "pro_team": player.pro_team,
                    "headshot_url": player.headshot_url,
                    "slot_position": lineup.slot_position,
                    "fantasy_points": round(pts, 2),
                    "projected_points": round(float(lineup.projected_points), 2),
                    "stats_summary": stats_str,
                    "role_title": role_title,
                    "pct_of_team_points": pct,
                }
            )

        featured_champion = {
            "season_year": selected_year,
            "team_id": c_team.id,
            "team_name": c_team.team_name,
            "team_abbrev": c_team.team_abbrev or c_team.team_name[:3].upper(),
            "logo_url": c_team.logo_url,
            "manager_id": c_mgr.id if c_mgr else c_team.manager_id,
            "manager_name": c_mgr.display_name if c_mgr else "Champion",
            "avatar_url": c_mgr.avatar_url if c_mgr else None,
            "co_manager_id": co_m.id if co_m else None,
            "co_manager_name": co_m.display_name if co_m else None,
            "regular_season_finish": (
                f"Seed #{c_team.playoff_seed}" if c_team.playoff_seed else "1st Place"
            ),
            "hall_of_fame_number": hof_num,
            "record": f"{c_team.wins}-{c_team.losses}"
            + (f"-{c_team.ties}" if c_team.ties > 0 else ""),
            "total_earnings": b["total_earnings"],
            "championship_matchup": {
                "week": champ_wk,
                "weeks": champ_weeks,
                "matchup_id": featured_meta["champ_matchup_id"],
                "champion_team_id": c_team.id,
                "champion_team_name": c_team.team_name,
                "champion_manager_name": c_mgr.display_name if c_mgr else "Champion",
                "champion_logo_url": c_team.logo_url,
                "champion_score": round(w_score, 2),
                "champion_projected_score": champ_proj_sum,
                "champion_bench_points": champ_bench_pts,
                "champion_starters": champ_starters,
                "champion_bench": champ_bench,
                "winning_score": round(w_score, 2),
                "runner_up_team_id": r_team.id if r_team else None,
                "runner_up_team_name": r_team.team_name if r_team else "Runner-Up",
                "runner_up_manager_name": r_mgr.display_name if r_mgr else None,
                "runner_up_logo_url": r_team.logo_url if r_team else None,
                "runner_up_score": round(r_score, 2),
                "runner_up_projected_score": runner_proj_sum,
                "runner_up_bench_points": runner_bench_pts,
                "runner_up_starters": runner_starters,
                "runner_up_bench": runner_bench,
                "margin": round(featured_meta["margin"], 2),
                "margin_of_victory": round(featured_meta["margin"], 2),
            },
            "top_players": top_players,
        }

    championship_pending: dict[str, Any] | None = None
    sel_season = season_map.get(selected_year)
    if (
        selected_is_eligible
        and featured_champion is None
        and sel_season is not None
        and sel_season.is_active
        and not sel_season.is_completed
    ):
        po_rounds = (
            math.ceil(math.log2(sel_season.playoff_team_count))
            if sel_season.playoff_team_count and sel_season.playoff_team_count > 1
            else 1
        )
        final_len = int(sel_season.playoff_matchup_length or 1)
        exp_final_wk = int(sel_season.regular_season_weeks or 14) + po_rounds + final_len - 1
        final_start_wk = exp_final_wk - final_len + 1

        pending_candidates = (
            session.query(Matchup)
            .filter(
                Matchup.season_year == selected_year,
                Matchup.matchup_type == "WINNERS_BRACKET",
                Matchup.away_team_id.isnot(None),
                Matchup.week >= final_start_wk,
            )
            .all()
        )
        if pending_candidates:
            def _pending_sort_key(m: Matchup) -> tuple[int, int, int, int]:
                ht = team_map.get(m.home_team_id)
                at = team_map.get(m.away_team_id) if m.away_team_id else None
                seed_sum = (
                    (int(ht.playoff_seed) if ht and ht.playoff_seed else 99)
                    + (int(at.playoff_seed) if at and at.playoff_seed else 99)
                )
                return (-int(m.week or 0), seed_sum, int(m.espn_matchup_id or 9999), int(m.id or 0))

            pending_candidates.sort(key=_pending_sort_key)
            pm = pending_candidates[0]
            ht = team_map.get(pm.home_team_id)
            at = team_map.get(pm.away_team_id) if pm.away_team_id else None
            if ht and at:
                p_weeks = sorted(_extract_matchup_scoring_periods(pm)) or [int(pm.week)]
                proj_by_tid: dict[int, float] = {}
                for wl_p in (
                    session.query(WeeklyLineup)
                    .filter(
                        WeeklyLineup.season_year == selected_year,
                        WeeklyLineup.week.in_(p_weeks),
                        WeeklyLineup.team_id.in_([ht.id, at.id]),
                        WeeklyLineup.is_starter.is_(True),
                    )
                    .all()
                ):
                    proj_by_tid[wl_p.team_id] = proj_by_tid.get(wl_p.team_id, 0.0) + float(
                        wl_p.projected_points or 0.0
                    )

                def _fmt_pending_team(t: Team, score_val: Any, fallback_proj: Any) -> dict[str, Any]:
                    mgr = manager_map.get(t.manager_id)
                    proj_val = proj_by_tid.get(t.id, 0.0)
                    if proj_val == 0.0 and fallback_proj is not None:
                        proj_val = float(fallback_proj)
                    return {
                        "team_id": t.id,
                        "team_name": t.team_name,
                        "team_abbrev": t.team_abbrev or t.team_name[:3].upper(),
                        "manager_id": t.manager_id,
                        "manager_name": mgr.display_name if mgr else t.team_name,
                        "logo_url": t.logo_url or (mgr.avatar_url if mgr else None),
                        "playoff_seed": t.playoff_seed,
                        "wins": int(t.wins or 0),
                        "losses": int(t.losses or 0),
                        "ties": int(t.ties or 0),
                        "score": round(float(score_val or 0.0), 2),
                        "projected_score": round(proj_val, 2),
                    }

                t_a = _fmt_pending_team(ht, pm.home_score, pm.home_projected)
                t_b = _fmt_pending_team(at, pm.away_score, pm.away_projected)
                if (
                    t_b["playoff_seed"] is not None
                    and (t_a["playoff_seed"] is None or t_b["playoff_seed"] < t_a["playoff_seed"])
                ):
                    t_a, t_b = t_b, t_a

                championship_pending = {
                    "season_year": selected_year,
                    "week": int(pm.week),
                    "weeks": p_weeks,
                    "matchup_id": pm.id,
                    "team_a": t_a,
                    "team_b": t_b,
                }

    season_accolades = (
        compute_season_accolades(session, selected_year)
        if selected_is_eligible
        else None
    )

    return {
        "reigning_champion_year": reigning_year,
        "selected_season": selected_year,
        "available_seasons": available_seasons,
        "banners": banners,
        "featured_champion": featured_champion,
        "championship_pending": championship_pending,
        "season_accolades": season_accolades,
    }
