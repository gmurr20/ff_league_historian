"""backend/tests/test_trophy_room.py - Comprehensive Tests for Trophy Room Accolades.

Covers every Trophy Room accolade, weighting rule, tie-breaker, and API route:
  - Lamar Jackson MVP (most bounties + fallback without ledger)
  - Best Waiver Pickup (starter points + 1.5x WINNERS_BRACKET playoff bonus)
  - Least Active Manager (5*Trade + 2*Waiver + 1*FA + FAAB%*10)
  - Biggest Fleece (largest grade gap, tie-broken by more total points involved)
  - Positional MVPs (QB, RB, WR, TE, D/ST, K with playoff bonus)
  - Worst Manager Week (lowest starter % + full starters/bench lineup & optimal flags)
  - Best Bench Warmer (most non-IR bench points)
  - Best Keeper (starter + total points + playoff bonus across keepers)
  - Biggest Upset (largest pre-game projection deficit won by underdog)
  - /api/v1/hall-of-fame and /api/v1/trophy-room endpoint contract & in-progress season
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session, sessionmaker

from backend.app import create_app
from backend.database import create_db_engine, init_db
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
from backend.services.trophy_room_service import compute_season_accolades


def _make_session() -> tuple[Session, sessionmaker[Session]]:
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    sf = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return sf(), sf


def _seed_trophy_room_fixture(session: Session) -> dict[str, Any]:
    """Build a rich, deterministic 4-team season exercising every single Trophy Room accolade."""
    season = Season(
        season_year=2025,
        league_id="999",
        league_name="Trophy Test League",
        is_active=False,
        is_completed=True,
        regular_season_weeks=14,
        current_week=17,
        playoff_team_count=2,
        faab_budget=100,
        roster_slots={"QB": 1, "RB": 1, "WR": 1, "TE": 1, "FLEX": 1, "D/ST": 1, "K": 1},
        has_transaction_data=True,
        has_boxscore_data=True,
    )
    session.add(season)
    session.flush()

    managers = [
        Manager(id=1, espn_member_id="{M1}", display_name="Alpha Mgr", is_active=True),
        Manager(id=2, espn_member_id="{M2}", display_name="Bravo Mgr", is_active=True),
        Manager(id=3, espn_member_id="{M3}", display_name="Charlie Mgr", is_active=True),
        Manager(id=4, espn_member_id="{M4}", display_name="Delta Mgr", is_active=True),
    ]
    session.add_all(managers)
    session.flush()

    teams = [
        Team(
            id=1, season_year=2025, espn_team_id=1, team_name="Alpha Aces",
            manager_id=1, wins=11, losses=3, points_for=Decimal("1850.00"),
            final_standing=1, playoff_seed=1, faab_remaining=10,
        ),
        Team(
            id=2, season_year=2025, espn_team_id=2, team_name="Bravo Bombers",
            manager_id=2, wins=9, losses=5, points_for=Decimal("1720.00"),
            final_standing=2, playoff_seed=2, faab_remaining=25,
        ),
        Team(
            id=3, season_year=2025, espn_team_id=3, team_name="Charlie Couch",
            manager_id=3, wins=5, losses=9, points_for=Decimal("1400.00"),
            final_standing=3, playoff_seed=3, faab_remaining=95,
        ),
        Team(
            id=4, season_year=2025, espn_team_id=4, team_name="Delta Dogs",
            manager_id=4, wins=3, losses=11, points_for=Decimal("1350.00"),
            final_standing=4, playoff_seed=4, faab_remaining=40,
        ),
    ]
    session.add_all(teams)
    session.flush()

    players = [
        Player(espn_player_id=101, full_name="Lamar Star", default_position="QB", pro_team="BAL"),
        Player(espn_player_id=102, full_name="Playoff RB", default_position="RB", pro_team="SF"),
        Player(espn_player_id=103, full_name="Regular RB", default_position="RB", pro_team="NYG"),
        Player(espn_player_id=104, full_name="Elite WR", default_position="WR", pro_team="CIN"),
        Player(espn_player_id=105, full_name="Waiver Hero WR", default_position="WR", pro_team="LAR"),
        Player(espn_player_id=106, full_name="Waiver Reg WR", default_position="WR", pro_team="TEN"),
        Player(espn_player_id=107, full_name="Super TE", default_position="TE", pro_team="KC"),
        Player(espn_player_id=108, full_name="Ravens D/ST", default_position="D/ST", pro_team="BAL"),
        Player(espn_player_id=109, full_name="Clutch Kicker", default_position="K", pro_team="DAL"),
        Player(espn_player_id=110, full_name="Pine Rider WR", default_position="WR", pro_team="GB"),
        Player(espn_player_id=111, full_name="Keeper Stud RB", default_position="RB", pro_team="DET"),
        Player(espn_player_id=112, full_name="Keeper Bust WR", default_position="WR", pro_team="NYJ"),
        Player(espn_player_id=113, full_name="Trade Stud A", default_position="WR", pro_team="MIA"),
        Player(espn_player_id=114, full_name="Trade Dud B", default_position="RB", pro_team="CAR"),
        Player(espn_player_id=115, full_name="Trade Big Stud C", default_position="RB", pro_team="PHI"),
        Player(espn_player_id=116, full_name="Trade Small Dud D", default_position="WR", pro_team="CLE"),
        Player(espn_player_id=117, full_name="Fumble Starter RB", default_position="RB", pro_team="LV"),
        Player(espn_player_id=118, full_name="Fumble Bench Boom RB", default_position="RB", pro_team="MIN"),
        Player(espn_player_id=119, full_name="Fumble Bench Boom WR", default_position="WR", pro_team="SEA"),
    ]
    session.add_all(players)
    session.flush()

    # Keepers: 111 kept Rd 5 (stud) vs 112 kept Rd 3 (bust)
    session.add_all([
        DraftPick(season_year=2025, round=5, round_pick=1, overall_pick=17, team_id=1, player_id=111, is_keeper=True),
        DraftPick(season_year=2025, round=3, round_pick=2, overall_pick=10, team_id=2, player_id=112, is_keeper=True),
        DraftPick(season_year=2025, round=1, round_pick=1, overall_pick=1, team_id=1, player_id=101, is_keeper=False),
    ])

    # Earnings / Bounties: Bravo has 3 bounties (2 high score + 1 high score loss), Alpha has 2
    session.add_all([
        EarningsLedger(manager_id=2, team_id=2, season_year=2025, week=1, entry_type="WEEKLY_HIGH_SCORE", amount=Decimal("10.00"), description="Wk 1 High Score (155.4 pts)"),
        EarningsLedger(manager_id=2, team_id=2, season_year=2025, week=2, entry_type="WEEKLY_HIGH_SCORE", amount=Decimal("10.00"), description="Wk 2 High Score (161.2 pts)"),
        EarningsLedger(manager_id=2, team_id=2, season_year=2025, week=3, entry_type="WEEKLY_HIGH_SCORE_LOSS", amount=Decimal("10.00"), description="Wk 3 High Score Loss (142.8 pts)"),
        EarningsLedger(manager_id=1, team_id=1, season_year=2025, week=4, entry_type="WEEKLY_HIGH_SCORE", amount=Decimal("10.00"), description="Wk 4 High Score (150.0 pts)"),
        EarningsLedger(manager_id=1, team_id=1, season_year=2025, week=5, entry_type="WEEKLY_HIGH_SCORE", amount=Decimal("10.00"), description="Wk 5 High Score (148.0 pts)"),
        EarningsLedger(manager_id=1, team_id=1, season_year=2025, week=None, entry_type="CHAMPION", amount=Decimal("500.00"), description="2025 Champion"),
        EarningsLedger(manager_id=1, team_id=1, season_year=2025, week=None, entry_type="REGULAR_SEASON_MOST_POINTS", amount=Decimal("30.00"), description="2025 Most Points (1850.0 pts)"),
    ])

    # Matchups:
    # Week 1: Team 4 (underdog projected 85) upsets Team 1 (favorite projected 125) -> 40pt deficit!
    # Week 2: Team 2 (fumble week! actual 50 vs optimal 120 = 41.7% optimal, loses to Team 1 who scored 110 -> would have won!)
    # Week 15: WINNERS_BRACKET Championship Team 1 vs Team 2; LOSERS_CONSOLATION_LADDER Team 3 vs Team 4
    session.add_all([
        Matchup(
            season_year=2025, week=1, espn_matchup_id=1, matchup_type="REGULAR",
            home_team_id=1, away_team_id=4,
            home_score=Decimal("112.00"), away_score=Decimal("128.00"),
            home_projected=Decimal("112.00"), away_projected=Decimal("128.00"),  # Simulated ESPN converged live proj
            winner_team_id=4, is_completed=True,
        ),
        Matchup(
            season_year=2025, week=2, espn_matchup_id=2, matchup_type="REGULAR",
            home_team_id=2, away_team_id=1,
            home_score=Decimal("50.00"), away_score=Decimal("110.00"),
            winner_team_id=1, is_completed=True,
        ),
        Matchup(
            season_year=2025, week=15, espn_matchup_id=15, matchup_type="WINNERS_BRACKET",
            home_team_id=1, away_team_id=2,
            home_score=Decimal("140.00"), away_score=Decimal("120.00"),
            winner_team_id=1, is_completed=True,
        ),
        Matchup(
            season_year=2025, week=15, espn_matchup_id=16, matchup_type="LOSERS_CONSOLATION_LADDER",
            home_team_id=3, away_team_id=4,
            home_score=Decimal("100.00"), away_score=Decimal("90.00"),
            winner_team_id=3, is_completed=True,
        ),
    ])

    # Waiver pickups:
    # Team 1 picks up Waiver Hero WR (105) in Wk 2 ($22 FAAB): scores 35 regular + 30 playoff = 65 starter + 15 PO bonus = 80 weighted
    # Team 3 picks up Waiver Reg WR (106) in Wk 2 ($5 FAAB): scores 70 regular + 30 consolation (NOT winners bracket) = 70 + 30 = 100? Wait: let's test playoff bonus cleanly!
    # Make Waiver Hero WR (105) score 45 regular + 30 WINNERS_BRACKET playoff = 75 starter + 15 PO bonus = 90.0 weighted
    # Make Waiver Reg WR (106) score 50 regular + 30 LOSERS_CONSOLATION = 80 starter + 0 PO bonus = 80.0 weighted -> 105 wins due to WINNERS_BRACKET playoff bonus!
    tx_w1 = Transaction(
        season_year=2025, week=2, scoring_period=2, espn_transaction_id="tx-w1",
        transaction_type="WAIVER", status="EXECUTED", team_id=1, bid_amount=22,
    )
    tx_w2 = Transaction(
        season_year=2025, week=2, scoring_period=2, espn_transaction_id="tx-w2",
        transaction_type="WAIVER", status="EXECUTED", team_id=4, bid_amount=5,
    )
    tx_fa_b = Transaction(
        season_year=2025, week=3, scoring_period=3, espn_transaction_id="tx-fa-b",
        transaction_type="FREE_AGENT", status="EXECUTED", team_id=2, bid_amount=0,
    )
    session.add_all([tx_w1, tx_w2, tx_fa_b])
    session.flush()

    session.add_all([
        TransactionItem(transaction_id=tx_w1.id, player_id=105, to_team_id=1, item_type="ADD"),
        TransactionItem(transaction_id=tx_w2.id, player_id=106, to_team_id=4, item_type="ADD"),
    ])

    # Two lopsided trades (both A+ vs D): Trade 2 involves MUCH MORE total points than Trade 1 -> Trade 2 must win Biggest Fleece!
    tx_t1 = Transaction(
        season_year=2025, week=1, scoring_period=1, espn_transaction_id="tx-trade-1",
        transaction_type="TRADE", status="EXECUTED", team_id=1, executed_at=datetime(2025, 9, 10, tzinfo=UTC),
    )
    tx_t2 = Transaction(
        season_year=2025, week=1, scoring_period=1, espn_transaction_id="tx-trade-2",
        transaction_type="TRADE", status="EXECUTED", team_id=2, executed_at=datetime(2025, 9, 11, tzinfo=UTC),
    )
    session.add_all([tx_t1, tx_t2])
    session.flush()

    session.add_all([
        TransactionItem(transaction_id=tx_t1.id, player_id=113, from_team_id=4, to_team_id=1, item_type="TRADE"),
        TransactionItem(transaction_id=tx_t1.id, player_id=114, from_team_id=1, to_team_id=4, item_type="TRADE"),
        TransactionItem(transaction_id=tx_t2.id, player_id=115, from_team_id=4, to_team_id=2, item_type="TRADE"),
        TransactionItem(transaction_id=tx_t2.id, player_id=116, from_team_id=2, to_team_id=4, item_type="TRADE"),
    ])
    session.add_all([
        Trade(
            season_year=2025, week=1, espn_transaction_id="tx-trade-1",
            proposing_team_id=1, accepting_team_id=4, executed_at=datetime(2025, 9, 10, tzinfo=UTC),
        ),
        Trade(
            season_year=2025, week=1, espn_transaction_id="tx-trade-2",
            proposing_team_id=2, accepting_team_id=4, executed_at=datetime(2025, 9, 11, tzinfo=UTC),
        ),
    ])

    # Weekly Lineups
    lineups: list[WeeklyLineup] = [
        # Week 1 Upset: Team 1 projected 125.0 (101: 65, 104: 60), Team 4 projected 85.0 (103: 45, 108: 40)
        # Actuals: Team 4 scores 128 (103: 78, 108: 50) -> 103 is top hero!
        WeeklyLineup(season_year=2025, week=1, team_id=1, player_id=101, slot_position="QB", is_starter=True, actual_points=Decimal("55.00"), projected_points=Decimal("65.00")),
        WeeklyLineup(season_year=2025, week=1, team_id=1, player_id=104, slot_position="WR", is_starter=True, actual_points=Decimal("57.00"), projected_points=Decimal("60.00")),
        WeeklyLineup(season_year=2025, week=1, team_id=4, player_id=103, slot_position="RB", is_starter=True, actual_points=Decimal("78.00"), projected_points=Decimal("45.00")),
        WeeklyLineup(season_year=2025, week=1, team_id=4, player_id=108, slot_position="D/ST", is_starter=True, actual_points=Decimal("50.00"), projected_points=Decimal("40.00")),

        # Week 2 Worst Manager Week (Team 2):
        # Starters: QB(101 no, use 107 TE=15, 117 RB=5, 112 WR=10, 109 K=20) -> actual 50.0
        # Bench: 118 RB=45.0 (SHOULD START), 119 WR=45.0 (SHOULD START), 110 WR=35.0 (FLEX SHOULD START) -> optimal = 15+45+45+35+20 = 160.0 -> 50/160 = 31.2%!
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=107, slot_position="TE", is_starter=True, actual_points=Decimal("15.00"), projected_points=Decimal("12.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=117, slot_position="RB", is_starter=True, actual_points=Decimal("5.00"), projected_points=Decimal("14.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=112, slot_position="WR", is_starter=True, actual_points=Decimal("10.00"), projected_points=Decimal("12.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=109, slot_position="K", is_starter=True, actual_points=Decimal("20.00"), projected_points=Decimal("9.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=118, slot_position="BE", is_starter=False, actual_points=Decimal("45.00"), projected_points=Decimal("11.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=119, slot_position="BE", is_starter=False, actual_points=Decimal("45.00"), projected_points=Decimal("10.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=110, slot_position="BE", is_starter=False, actual_points=Decimal("35.00"), projected_points=Decimal("8.00")),

        # Best Bench Warmer: 110 Pine Rider WR also sits on bench Wk 3 (40 pts) & Wk 4 (45 pts) -> 120 bench pts total (Peak Wk 4 = 45.0)
        WeeklyLineup(season_year=2025, week=3, team_id=2, player_id=110, slot_position="BE", is_starter=False, actual_points=Decimal("40.00"), projected_points=Decimal("9.00")),
        WeeklyLineup(season_year=2025, week=4, team_id=2, player_id=110, slot_position="BE", is_starter=False, actual_points=Decimal("45.00"), projected_points=Decimal("9.00")),

        # Best Keeper: 111 Keeper Stud RB started for Team 1 in Wk 3 (30), Wk 4 (35), Wk 15 playoff (40) -> 105 starter + 20 PO bonus = 125 weighted
        WeeklyLineup(season_year=2025, week=3, team_id=1, player_id=111, slot_position="RB", is_starter=True, actual_points=Decimal("30.00"), projected_points=Decimal("16.00")),
        WeeklyLineup(season_year=2025, week=4, team_id=1, player_id=111, slot_position="RB", is_starter=True, actual_points=Decimal("35.00"), projected_points=Decimal("16.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=1, player_id=111, slot_position="RB", is_starter=True, actual_points=Decimal("40.00"), projected_points=Decimal("18.00")),

        # Best Waiver Pickup comparison:
        # 105 Waiver Hero WR (Team 1): Wk 3 (45 reg) + Wk 15 WINNERS_BRACKET (30) -> 75 starter + 15 PO bonus = 90.0
        # 106 Waiver Reg WR (Team 4): Wk 3 (50 reg) + Wk 15 LOSERS_CONSOLATION (30) -> 80 starter + 0 PO bonus = 80.0
        WeeklyLineup(season_year=2025, week=3, team_id=1, player_id=105, slot_position="WR", is_starter=True, actual_points=Decimal("45.00"), projected_points=Decimal("12.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=1, player_id=105, slot_position="WR", is_starter=True, actual_points=Decimal("30.00"), projected_points=Decimal("14.00")),
        WeeklyLineup(season_year=2025, week=3, team_id=4, player_id=106, slot_position="WR", is_starter=True, actual_points=Decimal("50.00"), projected_points=Decimal("11.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=4, player_id=106, slot_position="WR", is_starter=True, actual_points=Decimal("30.00"), projected_points=Decimal("11.00")),

        # Positional MVP RB playoff weighting check:
        # 102 Playoff RB (Team 1): 80 reg + 60 WINNERS_BRACKET = 140 starter + 30 PO bonus = 170 weighted
        # 103 Regular RB (Team 4): 78 (wk1) + 72 (wk3) = 150 starter + 0 PO bonus = 150 weighted -> 102 beats 103!
        WeeklyLineup(season_year=2025, week=3, team_id=1, player_id=102, slot_position="RB", is_starter=True, actual_points=Decimal("80.00"), projected_points=Decimal("20.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=1, player_id=102, slot_position="RB", is_starter=True, actual_points=Decimal("60.00"), projected_points=Decimal("20.00")),
        WeeklyLineup(season_year=2025, week=3, team_id=4, player_id=103, slot_position="RB", is_starter=True, actual_points=Decimal("72.00"), projected_points=Decimal("18.00")),

        # Elite WR (104) additional points so he wins Best WR
        WeeklyLineup(season_year=2025, week=3, team_id=1, player_id=104, slot_position="WR", is_starter=True, actual_points=Decimal("60.00"), projected_points=Decimal("20.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=1, player_id=104, slot_position="WR", is_starter=True, actual_points=Decimal("35.00"), projected_points=Decimal("20.00")),

        # Trade 1 assets (smaller A+ / D fleece): 113 gets 55 pts on Team 1, 114 gets 2 pts on Team 4
        WeeklyLineup(season_year=2025, week=2, team_id=1, player_id=113, slot_position="WR", is_starter=True, actual_points=Decimal("55.00"), projected_points=Decimal("14.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=4, player_id=114, slot_position="RB", is_starter=True, actual_points=Decimal("2.00"), projected_points=Decimal("6.00")),

        # Trade 2 assets (HUGE A+ / D fleece with MORE points): 115 gets 120 pts on Team 2, 116 gets 5 pts on Team 4
        WeeklyLineup(season_year=2025, week=3, team_id=2, player_id=115, slot_position="RB", is_starter=True, actual_points=Decimal("60.00"), projected_points=Decimal("18.00")),
        WeeklyLineup(season_year=2025, week=4, team_id=2, player_id=115, slot_position="RB", is_starter=True, actual_points=Decimal("60.00"), projected_points=Decimal("18.00")),
        WeeklyLineup(season_year=2025, week=3, team_id=4, player_id=116, slot_position="WR", is_starter=True, actual_points=Decimal("5.00"), projected_points=Decimal("6.00")),
    ]
    session.add_all(lineups)
    session.commit()
    return {"season_year": 2025}


def test_all_trophy_room_accolades_and_tiebreakers() -> None:
    """Verifies every Trophy Room accolade, playoff weighting, and tie-breaking invariant."""
    session, _ = _make_session()
    _seed_trophy_room_fixture(session)

    acc = compute_season_accolades(session, 2025)
    assert acc is not None
    assert acc["season_year"] == 2025
    assert acc["is_in_progress"] is False

    # 1. Lamar Jackson MVP -> Bravo Bombers (3 bounties: 2 HI + 1 HSL, $30)
    lamar = acc["lamar_jackson_mvp"]
    assert lamar is not None
    assert lamar["team_name"] == "Bravo Bombers"
    assert lamar["total_bounties"] == 3
    assert lamar["high_score_bounties"] == 2
    assert lamar["high_score_loss_bounties"] == 1
    assert lamar["total_bounty_cash"] == 30.0
    assert len(lamar["bounty_receipts"]) == 3

    # 2. Best Waiver Pickup -> Waiver Hero WR (105) beats 106 via WINNERS_BRACKET 1.5x bonus
    waiver = acc["best_waiver_pickup"]
    assert waiver is not None
    assert waiver["player_id"] == 105
    assert waiver["full_name"] == "Waiver Hero WR"
    assert waiver["starter_points"] == 75.0
    assert waiver["playoff_starter_points"] == 30.0
    assert waiver["playoff_bonus_points"] == 15.0
    assert waiver["weighted_score"] == 90.0
    assert waiver["faab_spent"] == 22

    # 3. Least Active Manager -> Charlie Couch (0 trades, 0 waivers, 0 FA, $95 FAAB left -> score 0.5)
    lazy = acc["least_active_manager"]
    assert lazy is not None
    assert lazy["team_name"] == "Charlie Couch"
    assert lazy["trades_count"] == 0
    assert lazy["waiver_pickups"] == 0
    assert lazy["free_agent_pickups"] == 0
    assert lazy["faab_remaining"] == 95
    assert lazy["activity_score"] == 0.5
    assert lazy["league_avg_activity_score"] > lazy["activity_score"]

    # 4. Biggest Fleece -> Trade 2 (115 vs 116, more total points involved than Trade 1)
    fleece = acc["biggest_fleece"]
    assert fleece is not None
    assert fleece["winner_team_name"] == "Bravo Bombers"
    assert fleece["loser_team_name"] == "Delta Dogs"
    assert fleece["winner_starter_points"] == 120.0
    assert fleece["total_points_involved"] >= 125.0

    # 5. Positional MVPs -> All 6 positions present in order; Playoff RB (102) beats Regular RB (103)
    pos_mvps = acc["positional_mvps"]
    assert [p["position"] for p in pos_mvps] == ["QB", "RB", "WR", "TE", "D/ST", "K"]
    pos_map = {p["position"]: p for p in pos_mvps}
    assert pos_map["QB"]["player_id"] == 101
    assert pos_map["RB"]["player_id"] == 102
    assert pos_map["RB"]["playoff_bonus_points"] == 30.0
    assert pos_map["RB"]["weighted_score"] == 170.0
    assert pos_map["WR"]["player_id"] == 104
    assert pos_map["TE"]["player_id"] == 107
    assert pos_map["D/ST"]["player_id"] == 108
    assert pos_map["K"]["player_id"] == 109

    # 6. Worst Manager Week -> Bravo Bombers Week 2 (actual 50 vs optimal 160, would have beaten 110!)
    fumble = acc["worst_manager_week"]
    assert fumble is not None
    assert fumble["week"] == 2
    assert fumble["team_name"] == "Bravo Bombers"
    assert fumble["actual_score"] == 50.0
    assert fumble["optimal_score"] == 160.0
    assert fumble["starter_pct"] == 31.2
    assert fumble["points_left_on_bench"] == 110.0
    assert fumble["did_lose"] is True
    assert fumble["would_have_won"] is True
    assert len(fumble["starters"]) == 4
    assert len(fumble["bench"]) == 3
    bench_opt_ids = {p["player_id"] for p in fumble["bench"] if p["is_optimal"]}
    assert bench_opt_ids == {118, 119, 110}

    # 7. Best Bench Warmer -> Pine Rider WR (110) with 120 bench pts (peak Wk 4 = 45.0)
    bench = acc["best_bench_warmer"]
    assert bench is not None
    assert bench["player_id"] == 110
    assert bench["bench_points"] == 120.0
    assert bench["bench_weeks"] == 3
    assert bench["best_bench_week"] == 4
    assert bench["best_bench_week_points"] == 45.0

    # 8. Best Keeper -> Keeper Stud RB (111) kept Rd 5
    keeper = acc["best_keeper"]
    assert keeper is not None
    assert keeper["player_id"] == 111
    assert keeper["kept_round"] == 5
    assert keeper["kept_overall_pick"] == 17
    assert keeper["starter_points"] == 105.0
    assert keeper["total_points"] == 105.0
    assert keeper["playoff_bonus_points"] == 20.0

    # 9. Biggest Upset -> Week 1 Delta Dogs (proj 85.0, actual 128.0) over Alpha Aces (proj 125.0, actual 112.0)
    upset = acc["biggest_upset"]
    assert upset is not None
    assert upset["week"] == 1
    assert upset["underdog_team_name"] == "Delta Dogs"
    assert upset["favorite_team_name"] == "Alpha Aces"
    assert upset["underdog_projected"] == 85.0
    assert upset["favorite_projected"] == 125.0
    assert upset["projection_deficit"] == 40.0
    assert upset["actual_margin"] == 16.0
    assert upset["total_swing"] == 56.0
    assert upset["top_hero_name"] == "Regular RB"
    assert upset["top_hero_points"] == 78.0


def test_trophy_room_api_alias_and_in_progress_season() -> None:
    """Verifies /api/v1/trophy-room alias and active in-progress season accolade retrieval."""
    session, sf = _make_session()
    _seed_trophy_room_fixture(session)

    # Also add an active 2026 season with no champion yet
    active_season = Season(
        season_year=2026,
        league_id="999",
        league_name="Trophy Test League",
        is_active=True,
        is_completed=False,
        regular_season_weeks=14,
        current_week=4,
        faab_budget=100,
    )
    session.add(active_season)
    session.flush()
    t_a = Team(id=10, season_year=2026, espn_team_id=1, team_name="Live Alpha", manager_id=1, faab_remaining=80)
    t_b = Team(id=11, season_year=2026, espn_team_id=2, team_name="Live Bravo", manager_id=2, faab_remaining=100)
    session.add_all([t_a, t_b])
    session.flush()
    session.add(
        Matchup(
            season_year=2026, week=1, espn_matchup_id=1, matchup_type="REGULAR",
            home_team_id=10, away_team_id=11,
            home_score=Decimal("130.00"), away_score=Decimal("95.00"),
            winner_team_id=10, is_completed=True,
        )
    )
    session.commit()

    app = create_app({"TESTING": True, "SESSION_FACTORY": sf})
    client = app.test_client()

    # Alias matches /hall-of-fame
    r1 = client.get("/api/v1/hall-of-fame")
    r2 = client.get("/api/v1/trophy-room")
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.headers.get("Cache-Control") == "public, max-age=60"
    assert r1.get_json() == r2.get_json()

    data = r1.get_json()
    assert data["selected_season"] == 2025
    assert 2026 in data["available_seasons"]
    assert data["season_accolades"] is not None
    assert data["season_accolades"]["lamar_jackson_mvp"]["team_name"] == "Bravo Bombers"

    # Active season query returns featured_champion=None and live accolades with fallback bounty winner
    r_live = client.get("/api/v1/trophy-room?season=2026")
    assert r_live.status_code == 200
    live_data = r_live.get_json()
    assert live_data["selected_season"] == 2026
    assert live_data["featured_champion"] is None
    live_acc = live_data["season_accolades"]
    assert live_acc is not None
    assert live_acc["is_in_progress"] is True
    assert live_acc["lamar_jackson_mvp"]["team_name"] == "Live Alpha"
    assert live_acc["least_active_manager"]["team_name"] == "Live Bravo"
