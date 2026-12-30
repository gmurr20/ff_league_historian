"""backend/tests/test_trades_scoring.py - Comprehensive 3-Pillar Trade Grading & ROI Tests.

Covers every approved rule and edge case:
  - 3-pillar player valuation (Starter + 25% Playoff Bonus + 30% Bench x single ROS rank mult)
  - True post-trade ROS positional rank (including 'FLEX' position inference & Superflex QB)
  - 1.25x Playoff Starter Bonus (WINNERS_BRACKET + WINNERS_CONSOLATION_LADDER, excludes Toilet Bowl & Byes)
  - Real 2-for-1 Waiver-Slot Credit (+7.5/wk ONLY on scored weeks when opponent starts extra players)
  - Pending trades (0 scored post-trade weeks -> INC, excluded from ROI)
  - Multi-flip chains (A -> B -> C -> D) with exact algebraic ROI cancellation
  - Dropped players post-trade
  - 3-state draft pick lifecycle (PRE_DRAFT -> DRAFTED_PENDING -> RESOLVED across future seasons)
  - 100% symmetric individual grade scale (A+..F + INC) and plain-English grade_summary
  - Whole-body-of-work Portfolio Trader ROI grade and best/worst trade tracking
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy.orm import sessionmaker

from backend.database import create_db_engine, init_db
from backend.models.draft import DraftPick, DraftSettings, TradedDraftPick
from backend.models.lineup import WeeklyLineup
from backend.models.manager import Manager
from backend.models.matchup import Matchup
from backend.models.player import Player
from backend.models.season import Season
from backend.models.team import Team
from backend.models.trade import Trade
from backend.models.transaction import Transaction, TransactionItem
from backend.services.trades import (
    TradeEvalContext,
    compute_portfolio_grade,
    compute_ros_positional_ranks,
    compute_trade_grade,
    evaluate_trade,
    get_ros_rank_multiplier,
    get_trades_trends,
    infer_player_position,
    is_superflex_league,
)


def _wl(
    season_year: int,
    week: int,
    team_id: int,
    player_id: int,
    pts: float,
    *,
    is_starter: bool = True,
    slot: str = "RB",
    stats: dict | None = None,
) -> WeeklyLineup:
    return WeeklyLineup(
        season_year=season_year,
        week=week,
        team_id=team_id,
        player_id=player_id,
        actual_points=Decimal(str(pts)),
        projected_points=Decimal("10.0"),
        is_starter=is_starter,
        slot_position=slot if is_starter else "BE",
        weekly_stats=stats or {},
    )


def test_symmetric_trade_grade_scale_and_pending() -> None:
    """Verifies symmetric A+..F grading, INC pending state, and no tiny-trade A+ inflation."""
    assert compute_trade_grade(0.0, 0.0, is_pending=True) == "INC"
    assert compute_trade_grade(230.0, 69.3) == "A+"
    assert compute_trade_grade(69.3, 230.0) == "F"
    assert compute_trade_grade(523.9, 403.9) == "A-"
    assert compute_trade_grade(403.9, 523.9) == "C+"  # Symmetric! Not harsh D
    assert compute_trade_grade(136.4, 96.0) == "A-"
    assert compute_trade_grade(96.0, 136.4) == "C+"  # Mild positional-need loss
    assert compute_trade_grade(15.4, 1.9) == "B+"  # Small margin cannot inflate to A+
    assert compute_trade_grade(1.9, 15.4) == "B-"
    assert compute_trade_grade(14.2, 17.5) == "B"
    assert compute_trade_grade(17.5, 14.2) == "B"


def test_ros_rank_multipliers_and_superflex_detection() -> None:
    """Verifies positional scarcity curves, league-size scaling, and Superflex QB switch."""
    assert get_ros_rank_multiplier("RB", 3, 12) == (1.25, "Elite")
    assert get_ros_rank_multiplier("WR", 10, 12) == (1.10, "Strong Starter")
    assert get_ros_rank_multiplier("WR", 20, 12) == (1.00, "Solid Starter")
    assert get_ros_rank_multiplier("RB", 30, 12) == (0.85, "Flex / Fringe")
    assert get_ros_rank_multiplier("RB", 45, 12) == (0.65, "Below Replacement")

    assert get_ros_rank_multiplier("TE", 2, 12) == (1.30, "Elite")
    assert get_ros_rank_multiplier("QB", 2, 12, is_superflex=False) == (1.05, "Elite")
    assert get_ros_rank_multiplier("QB", 10, 12, is_superflex=False) == (0.80, "Solid Starter")
    assert get_ros_rank_multiplier("QB", 2, 12, is_superflex=True) == (1.25, "Elite")

    assert get_ros_rank_multiplier("K", 1, 12) == (0.80, "Top Tier")
    assert get_ros_rank_multiplier("D/ST", 10, 12) == (0.55, "Streamable")

    assert is_superflex_league({"QB": 1, "RB": 2, "WR": 2, "TE": 1, "FLEX": 1}) is False
    assert is_superflex_league({"QB": 2, "RB": 2, "WR": 2, "TE": 1}) is True
    assert is_superflex_league({"0": 1, "7": 1}) is True


def test_flex_position_inference_and_ros_ranks_by_total_points() -> None:
    """Verifies legacy 'FLEX' players infer true position and injured players sink in ROS rank."""
    qb_flex = Player(espn_player_id=10, full_name="Justin Herbert", default_position="FLEX")
    dst_flex = Player(espn_player_id=-16002, full_name="Bills D/ST", default_position="FLEX")
    wr_star = Player(espn_player_id=20, full_name="Healthy WR", default_position="WR")
    wr_hurt = Player(espn_player_id=21, full_name="Injured WR", default_position="WR")

    qb_lines = [_wl(2026, 6, 1, 10, 22.0, slot="QB")]
    dst_lines = [_wl(2026, 6, 1, -16002, 12.0, slot="BE", is_starter=False)]
    assert infer_player_position(10, qb_flex, qb_lines) == "QB"
    assert infer_player_position(-16002, dst_flex, dst_lines) == "D/ST"

    # wr_hurt scored 18 pts in Wk 6 then tore ACL (0 pts Wk 7-8); wr_star scored 14/wk across Wk 6-8 (42 total)
    lineups = {
        (2026, 20): [_wl(2026, w, 1, 20, 14.0, slot="WR") for w in (6, 7, 8)],
        (2026, 21): [
            _wl(2026, 6, 2, 21, 18.0, slot="WR"),
            _wl(2026, 7, 2, 21, 0.0, is_starter=False, slot="IR"),
            _wl(2026, 8, 2, 21, 0.0, is_starter=False, slot="IR"),
        ],
    }
    pmap = {20: wr_star, 21: wr_hurt}
    ranks = compute_ros_positional_ranks(2026, 6, lineups, pmap)
    assert ranks[20] == 1  # 42 ROS pts beats 18 ROS pts even though injured WR had higher 1-game PPG
    assert ranks[21] == 2


def test_playoff_starter_bonus_excludes_toilet_bowl_byes_and_bench() -> None:
    """Verifies 1.25x bonus applies ONLY to starter points in WINNERS_BRACKET / WINNERS_CONSOLATION_LADDER."""
    season = Season(
        season_year=2025,
        league_id="lg",
        league_name="Test",
        is_active=False,
        is_completed=True,
        regular_season_weeks=14,
        current_week=17,
    )
    t_a = Team(id=1, season_year=2025, espn_team_id=1, manager_id=1, team_name="Playoff Team")
    t_b = Team(id=2, season_year=2025, espn_team_id=2, manager_id=2, team_name="Toilet Bowl Team")
    p_a = Player(espn_player_id=101, full_name="Playoff Hero", default_position="WR")
    p_b = Player(espn_player_id=102, full_name="Toilet Scorer", default_position="WR")

    trade = Trade(
        id=1,
        season_year=2025,
        week=14,
        espn_transaction_id="tx-po",
        proposing_team_id=1,
        accepting_team_id=2,
        status="EXECUTED",
    )
    items = [
        TransactionItem(id=1, transaction_id=1, player_id=101, from_team_id=2, to_team_id=1, item_type="TRADE"),
        TransactionItem(id=2, transaction_id=1, player_id=102, from_team_id=1, to_team_id=2, item_type="TRADE"),
    ]

    # Wk 15: Team 1 has BYE (not in playoff_money_weeks), Team 2 plays Toilet Bowl (not in playoff_money_weeks)
    # Wk 16: Team 1 plays WINNERS_BRACKET (starts p_a for 20 pts -> +5.0 PO bonus!), Team 2 plays Toilet Bowl (20 pts -> +0)
    # Wk 17: Team 1 plays WINNERS_CONSOLATION_LADDER (benches p_a for 20 pts -> +0 PO bonus, only 0.30*20=6 bench!)
    lineups = {
        (2025, 101): [
            _wl(2025, 15, 1, 101, 20.0, is_starter=True, slot="WR"),
            _wl(2025, 16, 1, 101, 20.0, is_starter=True, slot="WR"),
            _wl(2025, 17, 1, 101, 20.0, is_starter=False, slot="BE"),
        ],
        (2025, 102): [
            _wl(2025, 15, 2, 102, 20.0, is_starter=True, slot="WR"),
            _wl(2025, 16, 2, 102, 20.0, is_starter=True, slot="WR"),
            _wl(2025, 17, 2, 102, 20.0, is_starter=True, slot="WR"),
        ],
    }

    ctx = TradeEvalContext(
        team_map={1: t_a, 2: t_b},
        mgr_map={1: "Mgr A", 2: "Mgr B"},
        mgr_avatar_map={1: None, 2: None},
        scored_weeks={(2025, 15), (2025, 16), (2025, 17)},
        player_lineups=lineups,
        player_map={101: p_a, 102: p_b},
        draft_pick_map={},
        playoff_money_weeks={(2025, 16, 1), (2025, 17, 1)},
        seasons_with_matchups={2025},
        league_size_by_year={2025: 12},
        season_map={2025: season},
    )

    detail = evaluate_trade(trade, items, ctx)
    assert detail is not None
    asset_a = detail["sides"][0]["assets_received"][0]
    asset_b = detail["sides"][1]["assets_received"][0]

    assert asset_a["post_trade_playoff_starter_points"] == 20.0
    assert asset_a["post_trade_playoff_bonus_points"] == 5.0  # Wk 16 only (Wk 15 bye, Wk 17 benched)
    assert asset_a["base_points"] == 51.0  # 40 starter + 5 PO bonus + 0.30 * 20 bench
    assert asset_b["post_trade_playoff_bonus_points"] == 0.0  # Toilet bowl gets 0 bonus


def test_2for1_waiver_slot_credit_only_on_scored_extra_starts() -> None:
    """Verifies +7.5/wk waiver credit ONLY when 2-player side starts BOTH players in a scored week."""
    season = Season(
        season_year=2026,
        league_id="lg",
        league_name="Test",
        is_active=True,
        is_completed=False,
        regular_season_weeks=14,
        current_week=8,
    )
    t_a = Team(id=1, season_year=2026, espn_team_id=1, manager_id=1, team_name="Stud Side")
    t_b = Team(id=2, season_year=2026, espn_team_id=2, manager_id=2, team_name="Depth Side")
    p_stud = Player(espn_player_id=1, full_name="Stud RB", default_position="RB")
    p_d1 = Player(espn_player_id=2, full_name="Depth RB", default_position="RB")
    p_d2 = Player(espn_player_id=3, full_name="Depth WR", default_position="WR")

    trade = Trade(
        id=1,
        season_year=2026,
        week=6,
        espn_transaction_id="tx-2for1",
        proposing_team_id=1,
        accepting_team_id=2,
        status="EXECUTED",
    )
    items = [
        TransactionItem(id=1, transaction_id=1, player_id=1, from_team_id=2, to_team_id=1, item_type="TRADE"),
        TransactionItem(id=2, transaction_id=1, player_id=2, from_team_id=1, to_team_id=2, item_type="TRADE"),
        TransactionItem(id=3, transaction_id=1, player_id=3, from_team_id=1, to_team_id=2, item_type="TRADE"),
    ]

    # Wk 6: Side B starts BOTH p_d1 and p_d2 -> Side A gets +7.5 waiver credit
    # Wk 7: Side B benches p_d2 -> Side A gets +0.0 waiver credit!
    lineups = {
        (2026, 1): [_wl(2026, 6, 1, 1, 18.0), _wl(2026, 7, 1, 1, 20.0)],
        (2026, 2): [_wl(2026, 6, 2, 2, 10.0), _wl(2026, 7, 2, 2, 12.0)],
        (2026, 3): [
            _wl(2026, 6, 2, 3, 10.0, is_starter=True, slot="WR"),
            _wl(2026, 7, 2, 3, 15.0, is_starter=False, slot="BE"),
        ],
    }

    ctx = TradeEvalContext(
        team_map={1: t_a, 2: t_b},
        mgr_map={1: "Mgr A", 2: "Mgr B"},
        mgr_avatar_map={1: None, 2: None},
        scored_weeks={(2026, 6), (2026, 7)},
        player_lineups=lineups,
        player_map={1: p_stud, 2: p_d1, 3: p_d2},
        draft_pick_map={},
        league_size_by_year={2026: 12},
        season_map={2026: season},
    )

    detail = evaluate_trade(trade, items, ctx)
    assert detail is not None
    assert detail["sides"][0]["waiver_slot_credit"] == 7.5  # Wk 6 only, NOT Wk 7
    assert detail["sides"][1]["waiver_slot_credit"] == 0.0


def test_multi_flip_chain_and_algebraic_roi_cancellation() -> None:
    """Verifies A->B->C->D multi-flip tracing and exact net starter/ROS cancellation in Trader ROI."""
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with Session() as s:
        s.add(
            Season(
                season_year=2026,
                league_id="lg",
                league_name="Flip League",
                is_active=True,
                is_completed=True,
                regular_season_weeks=14,
                current_week=14,
                has_transaction_data=True,
            )
        )
        for i, name in enumerate(["A", "B", "C", "D"], start=1):
            s.add(Manager(id=i, espn_member_id=f"m-{i}", display_name=f"Mgr {name}"))
            s.add(
                Team(
                    id=i,
                    season_year=2026,
                    espn_team_id=i,
                    manager_id=i,
                    team_name=f"Team {name}",
                )
            )
        # Players X(10), Y(11), Z(12), W(13)
        for pid, pname in [(10, "Player X"), (11, "Player Y"), (12, "Player Z"), (13, "Player W")]:
            s.add(Player(espn_player_id=pid, full_name=pname, default_position="RB"))
        s.flush()

        # Trade 1 (Wk 3): A sends X(10) to B; B sends Y(11) to A
        # Trade 2 (Wk 6): B sends X(10) to C; C sends Z(12) to B
        # Trade 3 (Wk 9): C sends X(10) to D; D sends W(13) to C
        trades_spec = [
            (1, 3, "tx-1", 1, 2, [(10, 1, 2), (11, 2, 1)]),
            (2, 6, "tx-2", 2, 3, [(10, 2, 3), (12, 3, 2)]),
            (3, 9, "tx-3", 3, 4, [(10, 3, 4), (13, 4, 3)]),
        ]
        for tid, wk, etx, prop, acc, moves in trades_spec:
            tx = Transaction(
                id=tid,
                season_year=2026,
                week=wk,
                scoring_period=wk,
                espn_transaction_id=etx,
                transaction_type="TRADE",
                status="EXECUTED",
                team_id=prop,
                executed_at=datetime(2026, 9, wk, tzinfo=UTC),
            )
            s.add(tx)
            s.add(
                Trade(
                    id=tid,
                    season_year=2026,
                    week=wk,
                    espn_transaction_id=etx,
                    proposing_team_id=prop,
                    accepting_team_id=acc,
                    status="EXECUTED",
                    executed_at=datetime(2026, 9, wk, tzinfo=UTC),
                )
            )
            s.flush()
            for pid, fr, to in moves:
                s.add(
                    TransactionItem(
                        transaction_id=tx.id,
                        player_id=pid,
                        from_team_id=fr,
                        to_team_id=to,
                        item_type="TRADE",
                    )
                )

        # Weekly stats for Wks 3..10 (10 pts/wk for X, 12 pts/wk for Y, 15 pts/wk for Z, 8 pts/wk for W)
        for wk in range(3, 11):
            x_owner = 2 if wk < 6 else (3 if wk < 9 else 4)
            s.add(_wl(2026, wk, x_owner, 10, 10.0))
            s.add(_wl(2026, wk, 1, 11, 12.0))
            s.add(_wl(2026, wk, 2 if wk >= 6 else 3, 12, 15.0))
            s.add(_wl(2026, wk, 3 if wk >= 9 else 4, 13, 8.0))
        s.commit()

        trends = get_trades_trends(s, season_filter=2026)
        by_id = {t["trade_id"]: t for t in trends["trades"]}

        # Trade #1: B receives X(10) -> traced Wks 3..10 (8 wks * 10 = 80 pts)
        t1_x = next(a for a in by_id[1]["sides"][1]["assets_received"] if a["player_id"] == 10)
        assert t1_x["post_trade_starter_points"] == 80.0
        assert t1_x["flipped_chain_label"] == "Flipped to Team C (Wk 6) → Team D (Wk 9)"

        # Trade #2: C receives X(10) -> traced Wks 6..10 (5 wks * 10 = 50 pts)
        t2_x = next(a for a in by_id[2]["sides"][1]["assets_received"] if a["player_id"] == 10)
        assert t2_x["post_trade_starter_points"] == 50.0
        assert t2_x["flipped_chain_label"] == "Flipped to Team D (Wk 9)"

        # Trade #3: D receives X(10) -> traced Wks 9..10 (2 wks * 10 = 20 pts)
        t3_x = next(a for a in by_id[3]["sides"][1]["assets_received"] if a["player_id"] == 10)
        assert t3_x["post_trade_starter_points"] == 20.0
        assert t3_x["flipped_chain_label"] is None

        # Exact Algebraic Cancellation in Team B's Trader ROI:
        # Trade #1: B received X(80) and sent Y(8*12=96) -> net -16
        # Trade #2: B received Z(5*15=75) and sent X(50) -> net +25
        # Combined Net Starter Pts for B = +X(30 while on B) + Z(75) - Y(96) = +9.0!
        mgr_b_roi = next(tr for tr in trends["active_traders"] if tr["manager_id"] == 2)
        assert mgr_b_roi["net_starter_points_gained"] == pytest.approx(9.0, abs=0.01)


def test_future_draft_pick_3_state_lifecycle_auto_resolution() -> None:
    """Verifies a 2027 future pick traded in 2026 transitions PRE_DRAFT -> DRAFTED_PENDING -> RESOLVED."""
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with Session() as s:
        s.add(
            Season(
                season_year=2026,
                league_id="lg",
                league_name="Dynasty Test",
                is_active=False,
                is_completed=True,
                regular_season_weeks=14,
                current_week=17,
                has_transaction_data=True,
            )
        )
        s.add(Manager(id=1, espn_member_id="m1", display_name="Buyer"))
        s.add(Manager(id=2, espn_member_id="m2", display_name="Seller"))
        s.add(Team(id=1, season_year=2026, espn_team_id=1, manager_id=1, team_name="Buyer 26"))
        s.add(Team(id=2, season_year=2026, espn_team_id=2, manager_id=2, team_name="Seller 26"))
        s.add(Player(espn_player_id=500, full_name="Vet WR", default_position="WR"))
        s.add(Player(espn_player_id=-20270400, full_name="2027 Round 4 Pick", default_position="PICK"))
        s.flush()

        tx = Transaction(
            id=1,
            season_year=2026,
            week=6,
            scoring_period=6,
            espn_transaction_id="tx-fut-pick",
            transaction_type="TRADE",
            status="EXECUTED",
            team_id=1,
            executed_at=datetime(2026, 10, 10, tzinfo=UTC),
        )
        s.add(tx)
        s.add(
            Trade(
                id=1,
                season_year=2026,
                week=6,
                espn_transaction_id="tx-fut-pick",
                proposing_team_id=1,
                accepting_team_id=2,
                status="EXECUTED",
                executed_at=datetime(2026, 10, 10, tzinfo=UTC),
            )
        )
        s.flush()
        s.add(TransactionItem(transaction_id=1, player_id=500, from_team_id=2, to_team_id=1, item_type="TRADE"))
        pick_item = TransactionItem(transaction_id=1, player_id=-20270400, from_team_id=1, to_team_id=2, item_type="TRADE")
        pick_item.traded_pick = TradedDraftPick(draft_year=2027, round=4, original_espn_team_id=1, overall_pick=None)
        s.add(pick_item)
        s.add(_wl(2026, 6, 1, 500, 15.0, slot="WR"))
        s.commit()

        # STATE 1: PRE_DRAFT (2027 draft has not happened yet -> full 2026 completed round 4 value = 46.0)
        res1 = get_trades_trends(s, season_filter=2026)
        pick1 = res1["trades"][0]["sides"][1]["assets_received"][0]
        assert pick1["pick_state"] == "PRE_DRAFT"
        assert pick1["trade_score"] == 46.0
        assert pick1["drafted_player_id"] is None

        # STATE 2: DRAFTED_PENDING (2027 draft occurs! Slot 1 in 2-team snake -> Round 4 Pick #8)
        s.add(
            Season(
                season_year=2027,
                league_id="lg",
                league_name="Dynasty Test",
                is_active=True,
                is_completed=False,
                regular_season_weeks=14,
                current_week=1,
                has_transaction_data=True,
            )
        )
        s.add(Team(id=11, season_year=2027, espn_team_id=1, manager_id=1, team_name="Buyer 27"))
        s.add(Team(id=12, season_year=2027, espn_team_id=2, manager_id=2, team_name="Seller 27"))
        s.add(Player(espn_player_id=999, full_name="Rookie Phenom", default_position="WR"))
        s.flush()
        s.add(DraftSettings(season_year=2027, draft_type="SNAKE", pick_order=[1, 2], is_drafted=True))
        # Round 4 in 2-team snake: even round reverses [2, 1] -> slot 1 picks 2nd in round 4 = overall #8
        s.add(DraftPick(season_year=2027, round=4, round_pick=2, overall_pick=8, team_id=12, player_id=999))
        s.commit()

        res2 = get_trades_trends(s, season_filter=2026)
        pick2 = res2["trades"][0]["sides"][1]["assets_received"][0]
        assert pick2["pick_state"] == "DRAFTED_PENDING"
        assert pick2["pick_number"] == 8
        assert pick2["drafted_player_name"] == "Rookie Phenom"
        assert pick2["trade_score"] == 46.0

        # STATE 3: RESOLVED (2027 games scored -> Rookie Phenom scores 100 starter pts as WR #1!)
        for w in range(1, 6):
            s.add(_wl(2027, w, 12, 999, 20.0, slot="WR"))
        s.commit()

        res3 = get_trades_trends(s, season_filter=2026)
        pick3 = res3["trades"][0]["sides"][1]["assets_received"][0]
        assert pick3["pick_state"] == "RESOLVED"
        assert pick3["post_trade_starter_points"] == 100.0
        assert pick3["ros_rank_label"] == "WR #1"
        assert pick3["trade_score"] == 125.0  # 100 * 1.25x WR#1


def test_pending_trade_and_portfolio_body_of_work_roi() -> None:
    """Verifies INC pending trade exclusion and whole-body-of-work Trader ROI weighting."""
    # Portfolio weighting: 3 tiny wins (+15 total) + 1 huge disaster (-110) => net -95, vol 209 -> D!
    assert compute_portfolio_grade(-95.0, 209.0, 4) == "D"
    # Consistent shark: net +190 on 1130 vol -> A-
    assert compute_portfolio_grade(190.0, 1130.0, 5) == "A-"
    # 1 tiny lucky win (+18 on 62 vol): anchor prevents A+ -> B+
    assert compute_portfolio_grade(18.0, 62.0, 1) == "B+"
    # 0 graded trades -> INC
    assert compute_portfolio_grade(0.0, 0.0, 0) == "INC"

    # Full API check for pending trade (unplayed Week 7 with 0.0 pts)
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with Session() as s:
        s.add(Season(season_year=2026, league_id="lg", league_name="Test", is_active=True, current_week=7))
        s.add(Manager(id=1, espn_member_id="m1", display_name="Greg"))
        s.add(Manager(id=2, espn_member_id="m2", display_name="Brian"))
        s.add(Team(id=1, season_year=2026, espn_team_id=1, manager_id=1, team_name="Greg FC"))
        s.add(Team(id=2, season_year=2026, espn_team_id=2, manager_id=2, team_name="Brian FC"))
        s.add(Player(espn_player_id=10, full_name="Kyle Pitts", default_position="TE"))
        s.add(Player(espn_player_id=20, full_name="Jaylen Waddle", default_position="WR"))
        s.flush()
        tx = Transaction(id=1, season_year=2026, week=7, scoring_period=7, espn_transaction_id="tx-w7", transaction_type="TRADE", status="EXECUTED", team_id=1)
        s.add(tx)
        s.add(Trade(id=1, season_year=2026, week=7, espn_transaction_id="tx-w7", proposing_team_id=1, accepting_team_id=2, status="EXECUTED"))
        s.flush()
        s.add(TransactionItem(transaction_id=1, player_id=10, from_team_id=2, to_team_id=1, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=1, player_id=20, from_team_id=1, to_team_id=2, item_type="TRADE"))
        # Unplayed Wk 7 rows (0.0 actual points)
        s.add(_wl(2026, 7, 1, 10, 0.0, slot="TE"))
        s.add(_wl(2026, 7, 2, 20, 0.0, slot="WR"))
        s.commit()

        res = get_trades_trends(s, season_filter=2026)
        tr = res["trades"][0]
        assert tr["is_projected"] is True
        assert tr["scored_weeks_count"] == 0
        assert tr["verdict_label"] == "Pending"
        assert tr["sides"][0]["grade"] == "INC"
        assert tr["sides"][1]["grade"] == "INC"
        for trader in res["active_traders"]:
            assert trader["graded_trades"] == 0
            assert trader["overall_grade"] == "INC"
            assert trader["trades_won"] == 0
            assert trader["trades_lost"] == 0


def test_dropped_player_and_db_matchup_playoff_bonus_and_partner_starter_diff() -> None:
    """Verifies dropped_post_trade stops accrual, Matchup rows drive 1.25x playoff bonus, and TopTradePartner includes net_starter_points_differential."""
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with Session() as s:
        s.add(
            Season(
                season_year=2025,
                league_id="lg",
                league_name="Test",
                is_active=False,
                is_completed=True,
                regular_season_weeks=14,
                current_week=17,
                has_transaction_data=True,
            )
        )
        s.add(Manager(id=1, espn_member_id="m1", display_name="Champ"))
        s.add(Manager(id=2, espn_member_id="m2", display_name="Rebuilder"))
        s.add(Team(id=1, season_year=2025, espn_team_id=1, manager_id=1, team_name="Champ Squad"))
        s.add(Team(id=2, season_year=2025, espn_team_id=2, manager_id=2, team_name="Rebuilder Squad"))
        s.add(Player(espn_player_id=101, full_name="Playoff Star", default_position="WR"))
        s.add(Player(espn_player_id=102, full_name="Dropped Bust", default_position="WR"))
        s.flush()

        # Matchups: Wk 14 REGULAR, Wk 15 WINNERS_BRACKET (played), Wk 16 LOSERS_CONSOLATION_LADDER for Team 2
        s.add(Matchup(season_year=2025, week=14, espn_matchup_id=1, matchup_type="REGULAR", home_team_id=1, away_team_id=2))
        s.add(Matchup(season_year=2025, week=15, espn_matchup_id=2, matchup_type="WINNERS_BRACKET", home_team_id=1, away_team_id=2))

        tx = Transaction(id=1, season_year=2025, week=14, scoring_period=14, espn_transaction_id="tx-drop", transaction_type="TRADE", status="EXECUTED", team_id=1)
        s.add(tx)
        s.add(Trade(id=1, season_year=2025, week=14, espn_transaction_id="tx-drop", proposing_team_id=1, accepting_team_id=2, status="EXECUTED"))
        s.flush()
        s.add(TransactionItem(transaction_id=1, player_id=101, from_team_id=2, to_team_id=1, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=1, player_id=102, from_team_id=1, to_team_id=2, item_type="TRADE"))

        # Team 1 keeps & starts Player 101 in Wk 14 (20 pts) and Wk 15 WINNERS_BRACKET (24 pts -> +6.0 PO bonus)
        s.add(_wl(2025, 14, 1, 101, 20.0, slot="WR"))
        s.add(_wl(2025, 15, 1, 101, 24.0, slot="WR"))
        # Team 2 starts Player 102 in Wk 14 (4 pts), then DROPS him before Wk 15 (no Wk 15 row on Team 2!)
        s.add(_wl(2025, 14, 2, 102, 4.0, slot="WR"))
        s.commit()

        res = get_trades_trends(s, season_filter=2025)
        tr = res["trades"][0]
        a1 = tr["sides"][0]["assets_received"][0]
        a2 = tr["sides"][1]["assets_received"][0]
        assert a1["post_trade_playoff_bonus_points"] == 6.0
        assert a1["dropped_post_trade"] is False
        assert a2["dropped_post_trade"] is True
        assert a2["post_trade_starter_points"] == 4.0

        partner = res["top_partners"][0]
        assert partner["net_starter_points_differential"] == 40.0  # 44.0 - 4.0
        trader1 = next(x for x in res["active_traders"] if x["manager_id"] == 1)
        assert trader1["best_trade_id"] == 1
        assert trader1["best_trade_margin"] > 0


def test_high_volume_sub_52pct_trade_is_consistent_even_tie() -> None:
    """Verifies a high-volume trade with diff >= 10 but share < 52% is B vs B, Even Trade, winner=None, and ROI Tie."""
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with Session() as s:
        s.add(
            Season(
                season_year=2025,
                league_id="lg",
                league_name="Test",
                is_active=False,
                is_completed=True,
                regular_season_weeks=14,
                current_week=14,
                has_transaction_data=True,
            )
        )
        s.add(Manager(id=1, espn_member_id="m1", display_name="Mgr One"))
        s.add(Manager(id=2, espn_member_id="m2", display_name="Mgr Two"))
        s.add(Team(id=1, season_year=2025, espn_team_id=1, manager_id=1, team_name="Team One"))
        s.add(Team(id=2, season_year=2025, espn_team_id=2, manager_id=2, team_name="Team Two"))
        s.add(Player(espn_player_id=101, full_name="Stud WR A", default_position="WR"))
        s.add(Player(espn_player_id=102, full_name="Stud WR B", default_position="WR"))
        s.flush()

        tx = Transaction(
            id=1,
            season_year=2025,
            week=5,
            scoring_period=5,
            espn_transaction_id="tx-even-hv",
            transaction_type="TRADE",
            status="EXECUTED",
            team_id=1,
        )
        s.add(tx)
        s.add(
            Trade(
                id=1,
                season_year=2025,
                week=5,
                espn_transaction_id="tx-even-hv",
                proposing_team_id=1,
                accepting_team_id=2,
                status="EXECUTED",
            )
        )
        s.flush()
        s.add(TransactionItem(transaction_id=1, player_id=101, from_team_id=2, to_team_id=1, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=1, player_id=102, from_team_id=1, to_team_id=2, item_type="TRADE"))

        # Over 8 weeks: WR A scores 160 starter pts (rank #1 -> 1.25x = 200.0), WR B scores 150 starter pts (rank #2 -> 1.25x = 187.5)
        # diff = +12.5 (>= 10.0), share = 200 / 387.5 = 51.61% (< 52%) -> Even Trade (B vs B)
        for w in range(5, 13):
            s.add(_wl(2025, w, 1, 101, 20.0, slot="WR"))
            s.add(_wl(2025, w, 2, 102, 18.75, slot="WR"))
        s.commit()

        res = get_trades_trends(s, season_filter=2025)
        tr = res["trades"][0]
        assert tr["score_differential"] == 12.5
        assert tr["sides"][0]["grade"] == "B"
        assert tr["sides"][1]["grade"] == "B"
        assert tr["verdict_label"] == "Even Trade"
        assert tr["winner_manager_id"] is None
        assert "Balanced swap" in tr["grade_summary"]

        for trader in res["active_traders"]:
            assert trader["trades_won"] == 0
            assert trader["trades_lost"] == 0
            assert trader["trades_tied"] == 1
            assert trader["best_trade_id"] is None
            assert trader["worst_trade_id"] is None


def test_espn_dst_negative_id_not_misclassified_as_draft_pick() -> None:
    """Adversarial #1: ESPN D/ST negative IDs (-16001..-16034) must evaluate as PLAYER D/ST, never PICK."""
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with Session() as s:
        s.add(Season(season_year=2026, league_id="lg", league_name="Test", is_active=True, current_week=7, has_transaction_data=True))
        s.add(Manager(id=1, espn_member_id="m1", display_name="Mgr A"))
        s.add(Manager(id=2, espn_member_id="m2", display_name="Mgr B"))
        s.add(Team(id=1, season_year=2026, espn_team_id=1, manager_id=1, team_name="Team A"))
        s.add(Team(id=2, season_year=2026, espn_team_id=2, manager_id=2, team_name="Team B"))
        s.add(Player(espn_player_id=-16033, full_name="Ravens D/ST", default_position="D/ST"))
        s.add(Player(espn_player_id=-16002, full_name="Bills D/ST", default_position="D/ST"))
        s.flush()

        tx = Transaction(id=1, season_year=2026, week=6, scoring_period=6, espn_transaction_id="tx-dst", transaction_type="TRADE", status="EXECUTED", team_id=1)
        s.add(tx)
        s.add(Trade(id=1, season_year=2026, week=6, espn_transaction_id="tx-dst", proposing_team_id=1, accepting_team_id=2, status="EXECUTED"))
        s.flush()
        s.add(TransactionItem(transaction_id=1, player_id=-16033, from_team_id=2, to_team_id=1, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=1, player_id=-16002, from_team_id=1, to_team_id=2, item_type="TRADE"))
        # Week 6: Ravens D/ST scores -4.0, Bills D/ST scores +8.0
        s.add(_wl(2026, 6, 1, -16033, -4.0, slot="D/ST"))
        s.add(_wl(2026, 6, 2, -16002, 8.0, slot="D/ST"))
        s.commit()

        res = get_trades_trends(s, season_filter=2026)
        tr = res["trades"][0]
        ravens = tr["sides"][0]["assets_received"][0]
        bills = tr["sides"][1]["assets_received"][0]
        assert ravens["asset_type"] == "PLAYER"
        assert ravens["default_position"] == "D/ST"
        assert ravens["post_trade_starter_points"] == -4.0
        assert ravens["trade_score"] == -4.0  # Negative score not amplified
        assert bills["asset_type"] == "PLAYER"
        assert bills["post_trade_starter_points"] == 8.0


def test_boomerang_reverse_swap_preserved_and_naive_aware_datetimes_safe() -> None:
    """Adversarial #2 & #3: Boomerang A<->B Wk 3 then B<->A Wk 7 both preserved; NULL/aware executed_at never crashes."""
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with Session() as s:
        s.add(Season(season_year=2026, league_id="lg", league_name="Test", is_completed=True, regular_season_weeks=14, current_week=14, has_transaction_data=True))
        s.add(Manager(id=1, espn_member_id="m1", display_name="Mgr A"))
        s.add(Manager(id=2, espn_member_id="m2", display_name="Mgr B"))
        s.add(Team(id=1, season_year=2026, espn_team_id=1, manager_id=1, team_name="Team A"))
        s.add(Team(id=2, season_year=2026, espn_team_id=2, manager_id=2, team_name="Team B"))
        s.add(Player(espn_player_id=10, full_name="Player X", default_position="RB"))
        s.add(Player(espn_player_id=20, full_name="Player Y", default_position="RB"))
        s.flush()

        # Trade 1 (Wk 3, aware timestamp): A->B X, B->A Y
        s.add(Transaction(id=1, season_year=2026, week=3, scoring_period=3, espn_transaction_id="tx-boom-1", transaction_type="TRADE", status="EXECUTED", team_id=1, executed_at=datetime(2026, 9, 20, tzinfo=UTC)))
        s.add(Trade(id=1, season_year=2026, week=3, espn_transaction_id="tx-boom-1", proposing_team_id=1, accepting_team_id=2, status="EXECUTED", executed_at=datetime(2026, 9, 20, tzinfo=UTC)))
        # Trade 2 (Wk 7, NULL executed_at): B->A X, A->B Y
        s.add(Transaction(id=2, season_year=2026, week=7, scoring_period=7, espn_transaction_id="tx-boom-2", transaction_type="TRADE", status="EXECUTED", team_id=2, executed_at=None))
        s.add(Trade(id=2, season_year=2026, week=7, espn_transaction_id="tx-boom-2", proposing_team_id=2, accepting_team_id=1, status="EXECUTED", executed_at=None))
        s.flush()
        s.add(TransactionItem(transaction_id=1, player_id=10, from_team_id=1, to_team_id=2, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=1, player_id=20, from_team_id=2, to_team_id=1, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=2, player_id=10, from_team_id=2, to_team_id=1, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=2, player_id=20, from_team_id=1, to_team_id=2, item_type="TRADE"))

        for wk in range(3, 11):
            s.add(_wl(2026, wk, 2 if wk < 7 else 1, 10, 20.0))
            s.add(_wl(2026, wk, 1 if wk < 7 else 2, 20, 10.0))
        s.commit()

        res = get_trades_trends(s, season_filter=2026)
        assert len(res["trades"]) == 2  # Both boomerang trades preserved!
        mgr_b = next(tr for tr in res["active_traders"] if tr["manager_id"] == 2)
        # Wks 3..6: B held X(80) instead of Y(40) = +40.0 net starter pts!
        assert mgr_b["net_starter_points_gained"] == pytest.approx(40.0, abs=0.01)


def test_season_filter_matches_all_time_for_flipped_future_pick_and_retraded_predraft_pick() -> None:
    """Adversarial #4 & #5: ?season=2026 matches All-Time when 2027 drafted rookie is flipped; pre-draft A->B->C pick resolves."""
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with Session() as s:
        s.add(Season(season_year=2026, league_id="lg", league_name="Test", is_completed=True, regular_season_weeks=14, current_week=14, has_transaction_data=True))
        s.add(Season(season_year=2027, league_id="lg", league_name="Test", is_completed=True, regular_season_weeks=14, current_week=14, has_transaction_data=True))
        for i in (1, 2, 3):
            s.add(Manager(id=i, espn_member_id=f"m{i}", display_name=f"Mgr {i}"))
            s.add(Team(id=i, season_year=2026, espn_team_id=i, manager_id=i, team_name=f"T{i} 26"))
            s.add(Team(id=10 + i, season_year=2027, espn_team_id=i, manager_id=i, team_name=f"T{i} 27"))
        s.add(Player(espn_player_id=100, full_name="Vet", default_position="WR"))
        s.add(Player(espn_player_id=200, full_name="Rookie27", default_position="WR"))
        s.add(Player(espn_player_id=201, full_name="Swap27", default_position="WR"))
        s.add(Player(espn_player_id=300, full_name="DraftedStar26", default_position="RB"))
        s.add(Player(espn_player_id=-202701000, full_name="2027 Round 1 Pick", default_position="PICK"))
        s.add(Player(espn_player_id=-100001, full_name="Round 1 Pick #1", default_position="PICK"))
        s.flush()

        # Draft settings + picks for 2026 & 2027
        s.add(DraftSettings(season_year=2026, draft_type="SNAKE", pick_order=[1, 2, 3], is_drafted=True))
        s.add(DraftSettings(season_year=2027, draft_type="SNAKE", pick_order=[1, 2, 3], is_drafted=True))
        # In 2026, Team 3 ends up drafting #1 overall (DraftedStar26) after A->B->C pre-draft pick flip
        s.add(DraftPick(season_year=2026, round=1, round_pick=1, overall_pick=1, team_id=3, player_id=300))
        # In 2027, Team 12 (Mgr 2) drafts #1 overall (Rookie27)
        s.add(DraftPick(season_year=2027, round=1, round_pick=1, overall_pick=1, team_id=12, player_id=200))

        # 2026 W0 Trade 1: T1 -> T2 Pick #1; Trade 2: T2 -> T3 Pick #1
        s.add(Transaction(id=1, season_year=2026, week=0, scoring_period=0, espn_transaction_id="tx-p1", transaction_type="TRADE", status="EXECUTED", team_id=1))
        s.add(Trade(id=1, season_year=2026, week=0, espn_transaction_id="tx-p1", proposing_team_id=1, accepting_team_id=2, status="EXECUTED"))
        s.add(Transaction(id=2, season_year=2026, week=0, scoring_period=0, espn_transaction_id="tx-p2", transaction_type="TRADE", status="EXECUTED", team_id=2))
        s.add(Trade(id=2, season_year=2026, week=0, espn_transaction_id="tx-p2", proposing_team_id=2, accepting_team_id=3, status="EXECUTED"))
        # 2026 W5 Trade 3: T1 sends 2027 Rd 1 Pick to T2 for Vet
        s.add(Transaction(id=3, season_year=2026, week=5, scoring_period=5, espn_transaction_id="tx-fut", transaction_type="TRADE", status="EXECUTED", team_id=1))
        s.add(Trade(id=3, season_year=2026, week=5, espn_transaction_id="tx-fut", proposing_team_id=1, accepting_team_id=2, status="EXECUTED"))
        # 2027 W4 Trade 4: T12 flips Rookie27 to T13 for Swap27
        s.add(Transaction(id=4, season_year=2027, week=4, scoring_period=4, espn_transaction_id="tx-flip27", transaction_type="TRADE", status="EXECUTED", team_id=12))
        s.add(Trade(id=4, season_year=2027, week=4, espn_transaction_id="tx-flip27", proposing_team_id=12, accepting_team_id=13, status="EXECUTED"))
        s.flush()

        s.add(TransactionItem(transaction_id=1, player_id=-100001, from_team_id=1, to_team_id=2, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=2, player_id=-100001, from_team_id=2, to_team_id=3, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=3, player_id=100, from_team_id=2, to_team_id=1, item_type="TRADE"))
        fut_item = TransactionItem(transaction_id=3, player_id=-202701000, from_team_id=1, to_team_id=2, item_type="TRADE")
        fut_item.traded_pick = TradedDraftPick(draft_year=2027, round=1, original_espn_team_id=1, overall_pick=None)
        s.add(fut_item)
        s.add(TransactionItem(transaction_id=4, player_id=200, from_team_id=12, to_team_id=13, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=4, player_id=201, from_team_id=13, to_team_id=12, item_type="TRADE"))

        for w in range(1, 6):
            s.add(_wl(2026, w, 3, 300, 25.0))
        s.add(_wl(2026, 5, 1, 100, 12.0, slot="WR"))
        for w in range(1, 7):
            s.add(_wl(2027, w, 12 if w < 4 else 13, 200, 20.0, slot="WR"))
            s.add(_wl(2027, w, 13 if w < 4 else 12, 201, 10.0, slot="WR"))
        s.commit()

        res_2026 = get_trades_trends(s, season_filter=2026)
        res_all = get_trades_trends(s, season_filter=None)

        # #5: Pre-draft re-traded Pick #1 scores 125.0 starter pts on BOTH Trade 1 and Trade 2!
        t1_2026 = next(t for t in res_2026["trades"] if t["trade_id"] == 1)
        t2_2026 = next(t for t in res_2026["trades"] if t["trade_id"] == 2)
        assert t1_2026["sides"][1]["assets_received"][0]["post_trade_starter_points"] == 125.0
        assert t2_2026["sides"][1]["assets_received"][0]["post_trade_starter_points"] == 125.0

        # #4: Trade 3 (2027 1st flipped in 2027 Wk 4) returns IDENTICAL score on ?season=2026 and All-Time!
        t3_2026 = next(t for t in res_2026["trades"] if t["trade_id"] == 3)
        t3_all = next(t for t in res_all["trades"] if t["trade_id"] == 3)
        assert t3_2026["sides"][1]["assets_received"][0]["post_trade_starter_points"] == 120.0
        assert t3_2026["sides"][1]["total_trade_score"] == t3_all["sides"][1]["total_trade_score"]


def test_negative_scores_competition_ties_2wk_playoffs_waiver_pick_and_post_drop_flip() -> None:
    """Adversarial #6, #7, #8, #9, #10, #11: Negative grades, tied ROS ranks, 2-week playoff rounds, resolved-pick 2v2 waiver, post-drop flip isolation, and unresolved FLEX exclusion."""
    from backend.services.trades.rankings import _dedupe_lineups_by_week

    # #6: Negative score dedupe keeps -4.0 starter over 0.0 bench; negative-only grades work; starter floor >= 80 fires!
    deduped = _dedupe_lineups_by_week([
        _wl(2026, 6, 1, 50, 0.0, is_starter=False, slot="BE"),
        _wl(2026, 6, 1, 50, -4.0, is_starter=True, slot="D/ST"),
    ])
    assert deduped[0].is_starter is True and float(deduped[0].actual_points) == -4.0
    assert compute_trade_grade(-2.0, -90.0) == "A+"
    assert compute_trade_grade(-90.0, -2.0) == "F"
    assert compute_trade_grade(40.0, 140.0, side_starter_pts=100.0) == "D"  # Mercy floor now reachable!

    # #10 & #11: Competition ranking ties (1, 2, 2, 4) and unresolved FLEX excluded from WR ranks
    p_wr1 = Player(espn_player_id=1, full_name="WR1", default_position="WR")
    p_wr2a = Player(espn_player_id=2, full_name="WR2A", default_position="WR")
    p_wr2b = Player(espn_player_id=3, full_name="WR2B", default_position="WR")
    p_wr4 = Player(espn_player_id=4, full_name="WR4", default_position="WR")
    p_flex = Player(espn_player_id=5, full_name="Unknown Flex", default_position="FLEX")
    lineups = {
        (2026, 1): [_wl(2026, 1, 1, 1, 30.0, slot="WR")],
        (2026, 2): [_wl(2026, 1, 1, 2, 20.0, slot="WR")],
        (2026, 3): [_wl(2026, 1, 1, 3, 20.0, slot="WR")],
        (2026, 4): [_wl(2026, 1, 1, 4, 10.0, slot="WR")],
        (2026, 5): [_wl(2026, 1, 1, 5, 50.0, is_starter=False, slot="BE")],
    }
    ranks = compute_ros_positional_ranks(2026, 1, lineups, {1: p_wr1, 2: p_wr2a, 3: p_wr2b, 4: p_wr4, 5: p_flex})
    assert ranks == {1: 1, 2: 2, 3: 2, 4: 4}
    assert 5 not in ranks  # Unresolved FLEX does not pollute WR ranks!

    # #7, #8, #9 integrated DB check:
    # - 2-week playoff matchup (week=16 with points_by_scoring_period={"16": ..., "17": ...}) gives PO bonus on Wk 17 too
    # - 1 Player + 1 same-season RESOLVED pick vs 2 Players gives 0.0 waiver credit (2v2!)
    # - A->B (Wk 3), B->C (Wk 5), C drops X (Wk 7), B re-claims X off waivers (Wk 8): Wk 8 NOT credited to Trade 1!
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with Session() as s:
        s.add(Season(season_year=2025, league_id="lg", league_name="Test", is_completed=True, regular_season_weeks=14, current_week=17, has_transaction_data=True))
        for i in (1, 2, 3):
            s.add(Manager(id=i, espn_member_id=f"m{i}", display_name=f"Mgr {i}"))
            s.add(Team(id=i, season_year=2025, espn_team_id=i, manager_id=i, team_name=f"Team {i}"))
        for pid, nm in [(10, "Flipped X"), (11, "P1"), (12, "P2"), (13, "P3"), (14, "Drafted25")]:
            s.add(Player(espn_player_id=pid, full_name=nm, default_position="WR"))
        s.add(Player(espn_player_id=-100001, full_name="Round 1 Pick #1", default_position="PICK"))
        s.flush()

        s.add(DraftPick(season_year=2025, round=1, round_pick=1, overall_pick=1, team_id=1, player_id=14))
        # 2-week championship final covering scoring periods 16 AND 17!
        s.add(
            Matchup(
                season_year=2025,
                week=16,
                espn_matchup_id=99,
                matchup_type="WINNERS_BRACKET",
                home_team_id=1,
                away_team_id=2,
                points_by_scoring_period={"16": 110.0, "17": 120.0},
            )
        )

        # Trade 1 (Wk 3): T1 -> T2 Flipped X(10)
        s.add(Transaction(id=1, season_year=2025, week=3, scoring_period=3, espn_transaction_id="tx-f1", transaction_type="TRADE", status="EXECUTED", team_id=1))
        s.add(Trade(id=1, season_year=2025, week=3, espn_transaction_id="tx-f1", proposing_team_id=1, accepting_team_id=2, status="EXECUTED"))
        # Trade 2 (Wk 5): T2 -> T3 Flipped X(10)
        s.add(Transaction(id=2, season_year=2025, week=5, scoring_period=5, espn_transaction_id="tx-f2", transaction_type="TRADE", status="EXECUTED", team_id=2))
        s.add(Trade(id=2, season_year=2025, week=5, espn_transaction_id="tx-f2", proposing_team_id=2, accepting_team_id=3, status="EXECUTED"))
        # Trade 3 (Wk 16): T1 gets P1(11) + Resolved Pick #1 (Drafted25=14) vs T2 gets P2(12) + P3(13) -> 2v2!
        s.add(Transaction(id=3, season_year=2025, week=16, scoring_period=16, espn_transaction_id="tx-2v2", transaction_type="TRADE", status="EXECUTED", team_id=1))
        s.add(Trade(id=3, season_year=2025, week=16, espn_transaction_id="tx-2v2", proposing_team_id=1, accepting_team_id=2, status="EXECUTED"))
        s.flush()

        s.add(TransactionItem(transaction_id=1, player_id=10, from_team_id=1, to_team_id=2, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=2, player_id=10, from_team_id=2, to_team_id=3, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=3, player_id=11, from_team_id=2, to_team_id=1, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=3, player_id=-100001, from_team_id=2, to_team_id=1, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=3, player_id=12, from_team_id=1, to_team_id=2, item_type="TRADE"))
        s.add(TransactionItem(transaction_id=3, player_id=13, from_team_id=1, to_team_id=2, item_type="TRADE"))

        # Flipped X: Wk 3-4 on T2 (20 pts), Wk 5-6 on T3 (20 pts), dropped Wk 7, re-claimed by T2 in Wk 8 (20 pts)
        s.add(_wl(2025, 3, 2, 10, 10.0, slot="WR"))
        s.add(_wl(2025, 4, 2, 10, 10.0, slot="WR"))
        s.add(_wl(2025, 5, 3, 10, 10.0, slot="WR"))
        s.add(_wl(2025, 6, 3, 10, 10.0, slot="WR"))
        s.add(_wl(2025, 8, 2, 10, 20.0, slot="WR"))  # Post-drop waiver pickup by earlier hop T2!
        # Wks 16 & 17 (2-week final)
        for wk in (16, 17):
            s.add(_wl(2025, wk, 1, 11, 20.0, slot="WR"))
            s.add(_wl(2025, wk, 1, 14, 16.0, slot="WR"))
            s.add(_wl(2025, wk, 2, 12, 12.0, slot="WR"))
            s.add(_wl(2025, wk, 2, 13, 12.0, slot="WR"))
        s.commit()

        res = get_trades_trends(s, season_filter=2025)
        by_id = {t["trade_id"]: t for t in res["trades"]}

        # #9: Trade 1 stops after C drops X in Wk 7 -> 40.0 pts (NOT 60.0 from Wk 8 waiver pickup!)
        t1_x = by_id[1]["sides"][1]["assets_received"][0]
        assert t1_x["post_trade_starter_points"] == 40.0

        # #7 & #8: Trade 3 is 2v2 (0.0 waiver credit!) and BOTH Wk 16 and Wk 17 get +25% playoff bonus!
        t3 = by_id[3]
        assert t3["sides"][0]["waiver_slot_credit"] == 0.0
        assert t3["sides"][1]["waiver_slot_credit"] == 0.0
        p1_asset = next(a for a in t3["sides"][0]["assets_received"] if a["player_id"] == 11)
        assert p1_asset["post_trade_playoff_starter_points"] == 40.0  # Wk 16 (20) + Wk 17 (20)
        assert p1_asset["post_trade_playoff_bonus_points"] == 10.0



