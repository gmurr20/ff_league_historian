"""backend/services/trades/scoring.py - Pure 3-Pillar Trade & Portfolio ROI Scoring.

Zero-jargon, stateless trade grading functions:
  - Base Production = Starter Pts + 0.25 * Playoff Starter Pts + 0.30 * Bench Pts
    (equivalently 100% Starter + 25% Playoff Bonus + 30% Bench).
  - Single ROS Positional Rank Multiplier (no stacked multipliers, no IR hacks).
  - Real 2-for-1 Waiver-Slot Credit (+7.5 pts/wk only on scored extra starts).
  - 100% Symmetric Individual Trade Grades (A+..F + INC when 0 scored weeks).
  - Whole-Body-of-Work Portfolio Trader ROI Grade (monotonic with Net Trade Value).
"""

from __future__ import annotations

from typing import Any

PLAYOFF_STARTER_BONUS_RATE: float = 0.25
BENCH_POINTS_WEIGHT: float = 0.30
WAIVER_SLOT_CREDIT_PER_WEEK: float = 7.5
FAAB_POINT_VALUE: float = 0.50
PORTFOLIO_PRIOR_ANCHOR: float = 150.0
TRADE_TIE_MARGIN: float = 10.0
TRADE_WIN_MIN_SHARE: float = 0.52

PICK_ROUND_VALUES: dict[int, float] = {
    1: 90.0,
    2: 72.0,
    3: 58.0,
    4: 46.0,
    5: 36.0,
    6: 28.0,
    7: 22.0,
    8: 18.0,
    9: 15.0,
    10: 12.0,
    11: 10.0,
    12: 8.0,
    13: 6.0,
    14: 5.0,
    15: 4.5,
    16: 4.0,
}


def get_pick_round_value(round_num: int) -> float:
    """Return full-season baseline value for an unresolved draft pick by round."""
    if round_num <= 1:
        return PICK_ROUND_VALUES[1]
    return PICK_ROUND_VALUES.get(round_num, 4.0)


def get_ros_rank_multiplier(
    position: str,
    rank: int | None,
    league_size: int = 12,
    is_superflex: bool = False,
) -> tuple[float, str | None]:
    """Return (multiplier, plain-English tier label) from post-trade ROS positional rank.

    Thresholds scale cleanly with `league_size` (default 12 teams).
    In 2QB / Superflex leagues, QB uses the deeper RB/WR starter curve.
    """
    if rank is None or rank <= 0:
        return 1.00, None

    size = max(4, league_size)
    pos = (position or "WR").upper()

    if pos in ("K", "D/ST"):
        top_cut = max(1, round(0.25 * size))
        mid_cut = max(top_cut + 1, round(0.67 * size))
        if rank <= top_cut:
            return 0.80, "Top Tier"
        if rank <= mid_cut:
            return 0.70, "Starter"
        return 0.55, "Streamable"

    if pos == "QB" and not is_superflex:
        pct = rank / float(size)
        if pct <= 0.25:
            return 1.05, "Elite"
        if pct <= 0.50:
            return 0.95, "Strong Starter"
        if pct <= 1.00:
            return 0.80, "Solid Starter"
        if pct <= 1.50:
            return 0.65, "Fringe"
        return 0.50, "Below Replacement"

    if pos == "TE":
        pct = rank / float(size)
        if pct <= 0.25:
            return 1.30, "Elite"
        if pct <= 0.50:
            return 1.15, "Strong Starter"
        if pct <= 1.00:
            return 1.00, "Solid Starter"
        if pct <= 1.50:
            return 0.80, "Fringe"
        return 0.60, "Below Replacement"

    # RB, WR, or Superflex QB (starter pool = 2 * league_size)
    starter_depth = 2.0 * size
    pct = rank / starter_depth
    if pct <= 0.25:
        return 1.25, "Elite"
    if pct <= 0.50:
        return 1.10, "Strong Starter"
    if pct <= 1.00:
        return 1.00, "Solid Starter"
    if pct <= 1.50:
        return 0.85, "Flex / Fringe"
    return 0.65, "Below Replacement"


def format_ros_rank_label(position: str, rank: int | None) -> str | None:
    """Format a compact ROS rank badge label such as 'WR #8' or 'TE #2'."""
    if rank is None or rank <= 0:
        return None
    pos = (position or "WR").upper()
    return f"{pos} #{rank}"


def compute_player_base_points(
    starter_pts: float,
    playoff_bonus_pts: float,
    bench_pts: float,
) -> float:
    """Compute base production points: 100% Starter + 25% Playoff Bonus + 30% Bench."""
    return round(
        starter_pts + playoff_bonus_pts + (BENCH_POINTS_WEIGHT * bench_pts),
        2,
    )


def compute_player_trade_score(base_points: float, rank_multiplier: float) -> float:
    """Compute final per-player trade score from base points and ROS rank multiplier.

    Negative base scores are never amplified by `> 1.0x` multipliers (kept at `1.0x`).
    """
    if base_points < 0.0:
        return round(base_points, 2)
    return round(base_points * rank_multiplier, 2)


def compute_value_share(side_score: float, opp_score: float) -> float:
    """Return side's share of total trade value in `[0.0, 1.0]`, safely handling negative scores."""
    min_score = min(0.0, side_score, opp_score)
    offset = abs(min_score)
    eff_side = side_score + offset
    eff_opp = opp_score + offset
    total = eff_side + eff_opp
    return (eff_side / total) if total > 0.0 else 0.5


def compute_trade_grade(
    side_score: float,
    opp_score: float,
    *,
    side_starter_pts: float = 0.0,
    is_pending: bool = False,
) -> str:
    """Assign a 100% symmetric letter grade (A+..F, or INC when pending).

    Requires BOTH absolute point margin and share of total trade value to agree,
    preventing tiny swaps or 1-week leads from handing out premature A+/F grades.
    A losing side that still got `>= 80` real starter points is floored at `D`
    instead of `F`.
    """
    if is_pending:
        return "INC"

    diff = side_score - opp_score
    share = compute_value_share(side_score, opp_score)

    if diff >= 80.0 and share >= 0.65:
        return "A+"
    if diff >= 50.0 and share >= 0.59:
        return "A"
    if diff >= 25.0 and share >= 0.54:
        return "A-"
    if diff >= 10.0 and share >= 0.52:
        return "B+"

    if diff <= -85.0 and share <= 0.28:
        if side_starter_pts >= 80.0:
            return "D"
        return "F"
    if diff <= -65.0 and share <= 0.36:
        return "D"
    if diff <= -50.0 and share <= 0.41:
        return "C"
    if diff <= -25.0 and share <= 0.46:
        return "C+"
    if diff <= -10.0 and share <= 0.48:
        return "B-"

    return "B"


def compute_verdict_label(
    score_diff: float,
    winner_share: float,
    is_pending: bool,
) -> str:
    """Return a concise, plain-English verdict label for a trade."""
    if is_pending:
        return "Pending"
    if score_diff >= 80.0 and winner_share >= 0.65:
        return "Blockbuster Steal"
    if score_diff >= 50.0 and winner_share >= 0.59:
        return "Lopsided Win"
    if score_diff >= 25.0 and winner_share >= 0.54:
        return "Clear Win"
    if score_diff >= TRADE_TIE_MARGIN and winner_share >= 0.52:
        return "Slight Edge"
    return "Even Trade"


def build_grade_summary(
    side_a: dict[str, Any],
    side_b: dict[str, Any],
    winner_mgr_id: int | None,
    score_diff: float,
    is_pending: bool,
) -> str:
    """Generate a single-sentence plain-English explanation of why a trade got its grade."""
    if is_pending:
        return "No games scored since this trade — grades unlock once post-trade weeks finalize."

    if winner_mgr_id is None or score_diff < TRADE_TIE_MARGIN:
        if score_diff < 1.0:
            return "Dead-even deal — both sides produced nearly identical rest-of-season value."
        return (
            f"Balanced swap — both sides finished within {score_diff:.1f} trade value pts "
            f"of each other."
        )

    winner = side_a if side_a["manager_id"] == winner_mgr_id else side_b
    loser = side_b if winner is side_a else side_a
    starter_delta = round(
        winner["total_starter_points_gained"] - loser["total_starter_points_gained"],
        1,
    )

    reasons: list[str] = []
    if starter_delta >= 5.0:
        reasons.append(f"+{starter_delta:.1f} more starter pts")

    top_asset = max(
        winner["assets_received"],
        key=lambda a: a.get("trade_score", 0.0),
        default=None,
    )
    if top_asset is not None:
        if top_asset["asset_type"] == "PICK" and top_asset.get("drafted_player_name"):
            rank_txt = (
                f" ({top_asset['ros_rank_label']} ROS)"
                if top_asset.get("ros_rank_label")
                else ""
            )
            reasons.append(
                f"draft pick turned into {top_asset['drafted_player_name']}{rank_txt}"
            )
        elif top_asset["asset_type"] == "PICK":
            reasons.append(f"stronger draft capital ({top_asset['full_name']})")
        elif top_asset.get("ros_rank_label"):
            reasons.append(f"led by {top_asset['full_name']} ({top_asset['ros_rank_label']} ROS)")

    if winner.get("total_playoff_bonus_points", 0.0) >= 8.0:
        reasons.append(
            f"+{winner['total_playoff_bonus_points']:.1f} playoff bonus pts"
        )
    elif winner.get("waiver_slot_credit", 0.0) >= 15.0 and starter_delta < 5.0:
        reasons.append(
            f"consolidated into a stronger starter (+{winner['waiver_slot_credit']:.1f} open-slot credit)"
        )

    winner_label = winner.get("manager_name") or winner.get("team_name") or "Winning side"
    detail_clause = f" ({', '.join(reasons[:2])})" if reasons else ""
    return f"{winner_label} won by +{score_diff:.1f} value pts{detail_clause}."


def compute_portfolio_grade(
    net_trade_value: float,
    total_trade_volume: float,
    graded_trades: int,
) -> str:
    """Compute a manager's whole-body-of-work Trader ROI letter grade.

    Treats all graded trades as one combined portfolio anchored by a neutral
    150-point prior so blockbuster wins/losses carry far more weight than minor
    bench swaps and a single tiny trade stays near B.
    """
    if graded_trades <= 0:
        return "INC"

    edge = net_trade_value / (max(total_trade_volume, 0.0) + PORTFOLIO_PRIOR_ANCHOR)
    if edge >= 0.24:
        return "A+"
    if edge >= 0.17:
        return "A"
    if edge >= 0.11:
        return "A-"
    if edge >= 0.05:
        return "B+"
    if edge > -0.05:
        return "B"
    if edge > -0.11:
        return "B-"
    if edge > -0.17:
        return "C+"
    if edge > -0.24:
        return "C"
    if edge > -0.32:
        return "D"
    return "F"
