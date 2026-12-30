"""backend/services/trades_service.py - Compatibility Facade for Trades Service.

Delegates to the modular `backend/services/trades/` package while preserving
public imports used by routes, `drafts_service.py`, and existing tests.
"""

from __future__ import annotations

from typing import Any

from backend.models.draft import DraftPick, DraftSettings
from backend.models.lineup import WeeklyLineup
from backend.models.player import Player
from backend.models.season import Season
from backend.models.team import Team
from backend.models.trade import Trade
from backend.models.transaction import TransactionItem
from backend.services.trades import (
    BENCH_POINTS_WEIGHT,
    FAAB_POINT_VALUE,
    PICK_ROUND_VALUES,
    PLAYOFF_STARTER_BONUS_RATE,
    PORTFOLIO_PRIOR_ANCHOR,
    POSITION_BASELINES,
    TRADE_TIE_MARGIN,
    WAIVER_SLOT_CREDIT_PER_WEEK,
    TradeEvalContext,
    _dedupe_lineups_by_week,
    _has_played_week,
    build_grade_summary,
    compute_player_base_points,
    compute_player_trade_score,
    compute_portfolio_grade,
    compute_positional_ranks,
    compute_ros_positional_ranks,
    compute_tier_ranks,
    compute_trade_grade,
    compute_verdict_label,
    evaluate_trade,
    format_ros_rank_label,
    get_deleted_trades,
    get_pick_round_value,
    get_ros_rank_multiplier,
    get_tier_info,
    get_trades_trends,
    infer_player_position,
    is_superflex_league,
)


def _evaluate_trade(
    trade: Trade,
    team_map: dict[int, Team],
    mgr_map: dict[int, str],
    mgr_avatar_map: dict[int, str | None],
    items: list[TransactionItem],
    scored_weeks: set[tuple[int, int]],
    player_lineups: dict[tuple[int, int], list[WeeklyLineup]],
    player_week_lineup: dict[tuple[int, int, int], WeeklyLineup] | None = None,
    player_map: dict[int, Player] | None = None,
    draft_pick_map: dict[tuple[int, int], DraftPick] | None = None,
    league_size: int = 12,
    all_season_trades: list[tuple[Trade, list[TransactionItem]]] | None = None,
    ranks_cache: dict[tuple[int, int], dict[int, int]] | None = None,
    season_info: Season | None = None,
    *,
    draft_settings_map: dict[int, DraftSettings] | None = None,
    playoff_money_weeks: set[tuple[int, int, int]] | None = None,
    seasons_with_matchups: set[int] | None = None,
) -> dict[str, Any] | None:
    """Compatibility wrapper forwarding positional test args into `evaluate_trade`."""
    del player_week_lineup  # No longer needed by the 3-pillar evaluator
    ctx = TradeEvalContext(
        team_map=team_map,
        mgr_map=mgr_map,
        mgr_avatar_map=mgr_avatar_map,
        scored_weeks=scored_weeks,
        player_lineups=player_lineups,
        player_map=player_map or {},
        draft_pick_map=draft_pick_map or {},
        draft_settings_map=draft_settings_map or {},
        playoff_money_weeks=playoff_money_weeks or set(),
        seasons_with_matchups=seasons_with_matchups or set(),
        league_size_by_year={trade.season_year: league_size},
        season_map={trade.season_year: season_info} if season_info else {},
        all_season_trades=all_season_trades or [],
        ros_ranks_cache=ranks_cache if ranks_cache is not None else {},
    )
    return evaluate_trade(trade, items, ctx)


__all__ = [
    "BENCH_POINTS_WEIGHT",
    "FAAB_POINT_VALUE",
    "PICK_ROUND_VALUES",
    "PLAYOFF_STARTER_BONUS_RATE",
    "PORTFOLIO_PRIOR_ANCHOR",
    "POSITION_BASELINES",
    "TRADE_TIE_MARGIN",
    "WAIVER_SLOT_CREDIT_PER_WEEK",
    "TradeEvalContext",
    "_dedupe_lineups_by_week",
    "_evaluate_trade",
    "_has_played_week",
    "build_grade_summary",
    "compute_player_base_points",
    "compute_player_trade_score",
    "compute_portfolio_grade",
    "compute_positional_ranks",
    "compute_ros_positional_ranks",
    "compute_tier_ranks",
    "compute_trade_grade",
    "compute_verdict_label",
    "evaluate_trade",
    "format_ros_rank_label",
    "get_deleted_trades",
    "get_pick_round_value",
    "get_ros_rank_multiplier",
    "get_tier_info",
    "get_trades_trends",
    "infer_player_position",
    "is_superflex_league",
]
