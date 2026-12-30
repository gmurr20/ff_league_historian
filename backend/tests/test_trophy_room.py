"""backend/tests/test_trophy_room.py - Comprehensive Tests for Trophy Room Accolades.

Covers every Trophy Room accolade, drilldown payload, Championship-Week gating, and API route:
  - Most Bounties (separate from Most Points For; enriched receipts w/ opponent & result)
  - Most Points For (separate scoring champion w/ weekly scoring log & competition league_rank)
  - Best Waiver Pickup & Best Non-QB Waiver Pickup (excluding QBs AND legacy 'FLEX' QBs)
  - Best Bench Warmer & Best Non-QB Bench Warmer (excluding QBs AND legacy 'FLEX' QBs)
  - Universal Player Weekly Game Logs (`START` / `BENCH` / `IR` / `BYE`, `is_playoff`, `is_acquisition_week`)
  - Biggest Fleece (3-pillar grade gap + embedded full `trade_detail`)
  - Biggest Upset (largest projection deficit won + full Underdog & Favorite starters/bench lineups)
  - Positional MVPs, Worst Manager Week, Best Keeper, Least Active Manager
  - Championship-Week Gate (active mid-season year omitted & returns `season_accolades=None`;
    active Championship Week goes live with `is_in_progress=True`; `?season=all` returns Rafters only)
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
from backend.services.trophy_room_service import (
    compute_season_accolades,
    is_season_eligible_for_trophy_room,
)


def _make_session() -> tuple[Session, sessionmaker[Session]]:
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    sf = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return sf(), sf


def _seed_trophy_room_fixture(session: Session) -> dict[str, Any]:
    """Build a rich, deterministic 4-team completed season exercising every Trophy Room accolade."""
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
        # Legacy 'FLEX'-labeled QB (must be inferred as QB via slot/passing_yards and excluded from Non-QB!)
        Player(espn_player_id=120, full_name="Waiver Stream QB", default_position="FLEX", pro_team="MIN"),
        # Backup QB dominating raw bench points (must be excluded from Non-QB Bench Warmer!)
        Player(espn_player_id=121, full_name="Bench Backup QB", default_position="QB", pro_team="BUF"),
    ]
    session.add_all(players)
    session.flush()

    session.add_all([
        DraftPick(season_year=2025, round=5, round_pick=1, overall_pick=17, team_id=1, player_id=111, is_keeper=True),
        DraftPick(season_year=2025, round=3, round_pick=2, overall_pick=10, team_id=2, player_id=112, is_keeper=True),
        DraftPick(season_year=2025, round=1, round_pick=1, overall_pick=1, team_id=1, player_id=101, is_keeper=False),
    ])

    # Bounties winner = Bravo Bombers (3 bounties); Points For winner = Alpha Aces (1850 pts) — DIFFERENT managers!
    session.add_all([
        EarningsLedger(manager_id=2, team_id=2, season_year=2025, week=1, entry_type="WEEKLY_HIGH_SCORE", amount=Decimal("10.00"), description="Wk 1 High Score (155.4 pts)"),
        EarningsLedger(manager_id=2, team_id=2, season_year=2025, week=2, entry_type="WEEKLY_HIGH_SCORE", amount=Decimal("10.00"), description="Wk 2 High Score (161.2 pts)"),
        EarningsLedger(manager_id=2, team_id=2, season_year=2025, week=3, entry_type="WEEKLY_HIGH_SCORE_LOSS", amount=Decimal("10.00"), description="Wk 3 High Score Loss (142.8 pts)"),
        EarningsLedger(manager_id=1, team_id=1, season_year=2025, week=4, entry_type="WEEKLY_HIGH_SCORE", amount=Decimal("10.00"), description="Wk 4 High Score (150.0 pts)"),
        EarningsLedger(manager_id=1, team_id=1, season_year=2025, week=5, entry_type="WEEKLY_HIGH_SCORE", amount=Decimal("10.00"), description="Wk 5 High Score (148.0 pts)"),
        EarningsLedger(manager_id=1, team_id=1, season_year=2025, week=None, entry_type="CHAMPION", amount=Decimal("500.00"), description="2025 Champion"),
        EarningsLedger(manager_id=1, team_id=1, season_year=2025, week=None, entry_type="REGULAR_SEASON_MOST_POINTS", amount=Decimal("30.00"), description="2025 Most Points (1850.0 pts)"),
    ])

    session.add_all([
        Matchup(
            season_year=2025, week=1, espn_matchup_id=1, matchup_type="REGULAR",
            home_team_id=1, away_team_id=4,
            home_score=Decimal("112.00"), away_score=Decimal("128.00"),
            home_projected=Decimal("112.00"), away_projected=Decimal("128.00"),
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
    # 120 Waiver Stream QB (legacy 'FLEX', inferred QB): 100 starter pts -> wins OVERALL Best Waiver!
    # 105 Waiver Hero WR: 45 reg + 30 WINNERS_BRACKET = 75 + 15 PO bonus = 90.0 -> wins Best NON-QB Waiver!
    # 106 Waiver Reg WR: 50 reg + 30 LOSERS_CONSOLATION = 80.0 (loses to 105)
    tx_w1 = Transaction(season_year=2025, week=2, scoring_period=2, espn_transaction_id="tx-w1", transaction_type="WAIVER", status="EXECUTED", team_id=1, bid_amount=22)
    tx_w2 = Transaction(season_year=2025, week=2, scoring_period=2, espn_transaction_id="tx-w2", transaction_type="WAIVER", status="EXECUTED", team_id=4, bid_amount=5)
    tx_w3 = Transaction(season_year=2025, week=2, scoring_period=2, espn_transaction_id="tx-w3", transaction_type="WAIVER", status="EXECUTED", team_id=2, bid_amount=15)
    tx_fa_b = Transaction(season_year=2025, week=3, scoring_period=3, espn_transaction_id="tx-fa-b", transaction_type="FREE_AGENT", status="EXECUTED", team_id=2, bid_amount=0)
    session.add_all([tx_w1, tx_w2, tx_w3, tx_fa_b])
    session.flush()

    session.add_all([
        TransactionItem(transaction_id=tx_w1.id, player_id=105, to_team_id=1, item_type="ADD"),
        TransactionItem(transaction_id=tx_w1.id, player_id=117, from_team_id=1, item_type="DROP"),
        TransactionItem(transaction_id=tx_w2.id, player_id=106, to_team_id=4, item_type="ADD"),
        TransactionItem(transaction_id=tx_w2.id, player_id=116, from_team_id=4, item_type="DROP"),
        TransactionItem(transaction_id=tx_w3.id, player_id=120, to_team_id=2, item_type="ADD"),
    ])

    tx_t1 = Transaction(season_year=2025, week=1, scoring_period=1, espn_transaction_id="tx-trade-1", transaction_type="TRADE", status="EXECUTED", team_id=1, executed_at=datetime(2025, 9, 10, tzinfo=UTC))
    tx_t2 = Transaction(season_year=2025, week=1, scoring_period=1, espn_transaction_id="tx-trade-2", transaction_type="TRADE", status="EXECUTED", team_id=2, executed_at=datetime(2025, 9, 11, tzinfo=UTC))
    session.add_all([tx_t1, tx_t2])
    session.flush()

    session.add_all([
        TransactionItem(transaction_id=tx_t1.id, player_id=113, from_team_id=4, to_team_id=1, item_type="TRADE"),
        TransactionItem(transaction_id=tx_t1.id, player_id=114, from_team_id=1, to_team_id=4, item_type="TRADE"),
        TransactionItem(transaction_id=tx_t2.id, player_id=115, from_team_id=4, to_team_id=2, item_type="TRADE"),
        TransactionItem(transaction_id=tx_t2.id, player_id=116, from_team_id=2, to_team_id=4, item_type="TRADE"),
    ])
    session.add_all([
        Trade(season_year=2025, week=1, espn_transaction_id="tx-trade-1", proposing_team_id=1, accepting_team_id=4, executed_at=datetime(2025, 9, 10, tzinfo=UTC)),
        Trade(season_year=2025, week=1, espn_transaction_id="tx-trade-2", proposing_team_id=2, accepting_team_id=4, executed_at=datetime(2025, 9, 11, tzinfo=UTC)),
    ])

    lineups: list[WeeklyLineup] = [
        # Week 1 Upset (both starters AND bench for full lineup drawer!)
        WeeklyLineup(season_year=2025, week=1, team_id=1, player_id=101, slot_position="QB", is_starter=True, actual_points=Decimal("55.00"), projected_points=Decimal("65.00")),
        WeeklyLineup(season_year=2025, week=1, team_id=1, player_id=104, slot_position="WR", is_starter=True, actual_points=Decimal("57.00"), projected_points=Decimal("60.00")),
        WeeklyLineup(season_year=2025, week=1, team_id=1, player_id=102, slot_position="BE", is_starter=False, actual_points=Decimal("18.50"), projected_points=Decimal("14.00")),
        WeeklyLineup(season_year=2025, week=1, team_id=4, player_id=103, slot_position="RB", is_starter=True, actual_points=Decimal("78.00"), projected_points=Decimal("45.00")),
        WeeklyLineup(season_year=2025, week=1, team_id=4, player_id=108, slot_position="D/ST", is_starter=True, actual_points=Decimal("50.00"), projected_points=Decimal("40.00")),
        WeeklyLineup(season_year=2025, week=1, team_id=4, player_id=114, slot_position="BE", is_starter=False, actual_points=Decimal("11.20"), projected_points=Decimal("9.00")),

        # Week 2 Worst Manager Week (Team 2)
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=107, slot_position="TE", is_starter=True, actual_points=Decimal("15.00"), projected_points=Decimal("12.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=117, slot_position="RB", is_starter=True, actual_points=Decimal("5.00"), projected_points=Decimal("14.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=112, slot_position="WR", is_starter=True, actual_points=Decimal("10.00"), projected_points=Decimal("12.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=109, slot_position="K", is_starter=True, actual_points=Decimal("20.00"), projected_points=Decimal("9.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=118, slot_position="BE", is_starter=False, actual_points=Decimal("45.00"), projected_points=Decimal("11.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=119, slot_position="BE", is_starter=False, actual_points=Decimal("45.00"), projected_points=Decimal("10.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=110, slot_position="BE", is_starter=False, actual_points=Decimal("35.00"), projected_points=Decimal("8.00")),

        # Bench Warmer race:
        # 121 Bench Backup QB scores 150 bench pts -> wins OVERALL Best Bench Warmer!
        # 110 Pine Rider WR scores 120 bench pts (35+40+45) + 1 BYE wk + 1 IR wk -> wins Best NON-QB Bench Warmer!
        WeeklyLineup(season_year=2025, week=3, team_id=1, player_id=121, slot_position="BE", is_starter=False, actual_points=Decimal("75.00"), projected_points=Decimal("18.00")),
        WeeklyLineup(season_year=2025, week=4, team_id=1, player_id=121, slot_position="BE", is_starter=False, actual_points=Decimal("75.00"), projected_points=Decimal("18.00")),
        WeeklyLineup(season_year=2025, week=3, team_id=2, player_id=110, slot_position="BE", is_starter=False, actual_points=Decimal("40.00"), projected_points=Decimal("9.00")),
        WeeklyLineup(season_year=2025, week=4, team_id=2, player_id=110, slot_position="BE", is_starter=False, actual_points=Decimal("45.00"), projected_points=Decimal("9.00")),
        WeeklyLineup(season_year=2025, week=5, team_id=2, player_id=110, slot_position="BE", is_starter=False, actual_points=Decimal("0.00"), projected_points=Decimal("0.00")),  # BYE
        WeeklyLineup(season_year=2025, week=6, team_id=2, player_id=110, slot_position="IR", is_starter=False, actual_points=Decimal("0.00"), projected_points=Decimal("0.00")),  # IR

        # Waiver Stream QB (120, legacy 'FLEX' -> inferred QB via passing_yards + QB slot)
        WeeklyLineup(season_year=2025, week=3, team_id=2, player_id=120, slot_position="QB", is_starter=True, actual_points=Decimal("50.00"), projected_points=Decimal("19.00"), weekly_stats={"passing_yards": 310}),
        WeeklyLineup(season_year=2025, week=4, team_id=2, player_id=120, slot_position="QB", is_starter=True, actual_points=Decimal("50.00"), projected_points=Decimal("19.00"), weekly_stats={"passing_yards": 290}),

        # Best Keeper: 111
        WeeklyLineup(season_year=2025, week=3, team_id=1, player_id=111, slot_position="RB", is_starter=True, actual_points=Decimal("30.00"), projected_points=Decimal("16.00")),
        WeeklyLineup(season_year=2025, week=4, team_id=1, player_id=111, slot_position="RB", is_starter=True, actual_points=Decimal("35.00"), projected_points=Decimal("16.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=1, player_id=111, slot_position="RB", is_starter=True, actual_points=Decimal("40.00"), projected_points=Decimal("18.00")),

        # Best Non-QB Waiver: 105 (45 reg + 30 PO = 90 weighted) vs 106 (50 + 30 consolation = 80)
        WeeklyLineup(season_year=2025, week=2, team_id=1, player_id=105, slot_position="BE", is_starter=False, actual_points=Decimal("12.00"), projected_points=Decimal("9.00")),
        WeeklyLineup(season_year=2025, week=3, team_id=1, player_id=105, slot_position="WR", is_starter=True, actual_points=Decimal("45.00"), projected_points=Decimal("12.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=1, player_id=105, slot_position="WR", is_starter=True, actual_points=Decimal("30.00"), projected_points=Decimal("14.00")),
        WeeklyLineup(season_year=2025, week=3, team_id=4, player_id=106, slot_position="WR", is_starter=True, actual_points=Decimal("50.00"), projected_points=Decimal("11.00")),
        # Wk 15 Toilet Bowl (LOSERS_CONSOLATION_LADDER): Team 4 loses with massive shortfall on 106 -> MUST be excluded from Avatar!
        WeeklyLineup(season_year=2025, week=15, team_id=4, player_id=106, slot_position="WR", is_starter=True, actual_points=Decimal("30.00"), projected_points=Decimal("65.00")),

        # Wk 15 Championship Matchup (WINNERS_BRACKET): Team 1 beats Team 2 (140-120)
        # Champion (Team 1) bench + underperforming starter (101) -> MUST be excluded from Avatar because Team 1 WON!
        WeeklyLineup(season_year=2025, week=15, team_id=1, player_id=101, slot_position="QB", is_starter=True, actual_points=Decimal("5.00"), projected_points=Decimal("33.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=1, player_id=113, slot_position="BE", is_starter=False, actual_points=Decimal("14.50"), projected_points=Decimal("10.00")),
        # Runner-up (Team 2, LOSER of Championship):
        # 107 Super TE: proj 22.50, actual 2.10 -> shortfall 20.40 -> WINS Avatar: The Last Airbender!
        # 112 Keeper Bust WR: proj 14.00, actual 6.00 -> shortfall 8.00 -> #2 on Avatar leaderboard!
        # 118 bench player: proj 25.00, actual 0.00 -> bench -> MUST be excluded from Avatar!
        WeeklyLineup(season_year=2025, week=15, team_id=2, player_id=107, slot_position="TE", is_starter=True, actual_points=Decimal("2.10"), projected_points=Decimal("22.50")),
        WeeklyLineup(season_year=2025, week=15, team_id=2, player_id=112, slot_position="WR", is_starter=True, actual_points=Decimal("6.00"), projected_points=Decimal("14.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=2, player_id=118, slot_position="BE", is_starter=False, actual_points=Decimal("0.00"), projected_points=Decimal("25.00")),

        # Positional MVP RB: 102 beats 103 via playoff bonus
        WeeklyLineup(season_year=2025, week=3, team_id=1, player_id=102, slot_position="RB", is_starter=True, actual_points=Decimal("80.00"), projected_points=Decimal("20.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=1, player_id=102, slot_position="RB", is_starter=True, actual_points=Decimal("60.00"), projected_points=Decimal("20.00")),
        WeeklyLineup(season_year=2025, week=3, team_id=4, player_id=103, slot_position="RB", is_starter=True, actual_points=Decimal("72.00"), projected_points=Decimal("18.00")),

        # Elite WR (104)
        WeeklyLineup(season_year=2025, week=3, team_id=1, player_id=104, slot_position="WR", is_starter=True, actual_points=Decimal("60.00"), projected_points=Decimal("20.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=1, player_id=104, slot_position="WR", is_starter=True, actual_points=Decimal("35.00"), projected_points=Decimal("20.00")),

        # Trades
        WeeklyLineup(season_year=2025, week=2, team_id=1, player_id=113, slot_position="WR", is_starter=True, actual_points=Decimal("55.00"), projected_points=Decimal("14.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=4, player_id=114, slot_position="RB", is_starter=True, actual_points=Decimal("2.00"), projected_points=Decimal("6.00")),
        WeeklyLineup(season_year=2025, week=3, team_id=2, player_id=115, slot_position="RB", is_starter=True, actual_points=Decimal("60.00"), projected_points=Decimal("18.00")),
        WeeklyLineup(season_year=2025, week=4, team_id=2, player_id=115, slot_position="RB", is_starter=True, actual_points=Decimal("60.00"), projected_points=Decimal("18.00")),
        WeeklyLineup(season_year=2025, week=3, team_id=4, player_id=116, slot_position="WR", is_starter=True, actual_points=Decimal("5.00"), projected_points=Decimal("6.00")),
    ]
    session.add_all(lineups)
    session.commit()
    return {"season_year": 2025}


def test_all_trophy_room_accolades_and_drilldowns() -> None:
    """Verifies separated Bounties/PF, Non-QB Waiver & Bench, game logs, upset lineups, and embedded fleece trade."""
    session, _ = _make_session()
    _seed_trophy_room_fixture(session)

    acc = compute_season_accolades(session, 2025)
    assert acc is not None
    assert acc["season_year"] == 2025
    assert acc["is_in_progress"] is False

    # 1a. Most Bounties -> Bravo Bombers (3 bounties, enriched receipts)
    bounties = acc["most_bounties"]
    assert bounties is not None
    assert bounties["team_name"] == "Bravo Bombers"
    assert bounties["total_bounties"] == 3
    assert bounties["high_score_bounties"] == 2
    assert bounties["high_score_loss_bounties"] == 1
    assert bounties["total_bounty_cash"] == 30.0
    wk2_receipt = next(r for r in bounties["bounty_receipts"] if r["week"] == 2)
    assert wk2_receipt["opponent_team_name"] == "Alpha Aces"
    assert wk2_receipt["result"] == "LOSS"

    # 1b. Most Points For -> Alpha Aces (SEPARATE manager from Most Bounties!)
    pf = acc["most_points_for"]
    assert pf is not None
    assert pf["team_name"] == "Alpha Aces"
    assert pf["points_for"] == 1850.0
    assert pf["payout_amount"] == 30.0
    assert len(pf["weekly_scores"]) == 3
    wk2_score = next(w for w in pf["weekly_scores"] if w["week"] == 2)
    assert wk2_score["points"] == 110.0
    assert wk2_score["league_rank"] == 1
    assert wk2_score["was_weekly_high_score"] is True
    assert wk2_score["opponent_team_name"] == "Bravo Bombers"
    assert wk2_score["result"] == "WIN"

    # 2a. Best Waiver Pickup (overall) -> Waiver Stream QB (120, inferred QB from 'FLEX') + leaderboard
    waiver_all = acc["best_waiver_pickup"]
    assert waiver_all is not None
    assert waiver_all["player_id"] == 120
    assert waiver_all["default_position"] == "QB"
    assert waiver_all["weighted_score"] == 100.0
    assert len(waiver_all["weekly_log"]) == 2
    assert len(waiver_all["leaderboard"]) == 3
    assert [e["player_id"] for e in waiver_all["leaderboard"]] == [120, 105, 106]
    assert waiver_all["leaderboard"][0]["rank"] == 1
    assert len(waiver_all["leaderboard"][1]["weekly_log"]) == 3

    # 2b. Best Non-QB Waiver Pickup -> Waiver Hero WR (105) with full game log & Top 12 leaderboard
    waiver_non_qb = acc["best_non_qb_waiver_pickup"]
    assert waiver_non_qb is not None
    assert waiver_non_qb["player_id"] == 105
    assert waiver_non_qb["default_position"] == "WR"
    assert waiver_non_qb["starter_points"] == 75.0
    assert waiver_non_qb["playoff_bonus_points"] == 15.0
    assert waiver_non_qb["weighted_score"] == 90.0
    assert waiver_non_qb["bench_weeks"] == 1
    assert waiver_non_qb["high_week"] == 3
    assert waiver_non_qb["high_week_points"] == 45.0
    assert [w["status"] for w in waiver_non_qb["weekly_log"]] == ["BENCH", "START", "START"]
    assert waiver_non_qb["weekly_log"][0]["is_acquisition_week"] is True
    assert waiver_non_qb["weekly_log"][2]["is_playoff"] is True
    assert [e["player_id"] for e in waiver_non_qb["leaderboard"]] == [105, 106]
    assert waiver_non_qb["leaderboard"][0]["primary_value"] == 75.0
    assert waiver_non_qb["leaderboard"][0]["primary_label"] == "75.0 pts"
    assert waiver_non_qb["leaderboard"][0]["secondary_label"] == "2 st · 30.0 PO"
    assert all("Wtd Pts" not in e["primary_label"] for e in waiver_all["leaderboard"])
    assert all(e["default_position"] != "QB" for e in waiver_non_qb["leaderboard"])

    # 3. Least Active Manager -> Charlie Couch + W-L-T record, drops, and full league leaderboard
    lazy = acc["least_active_manager"]
    assert lazy is not None
    assert lazy["team_name"] == "Charlie Couch"
    assert lazy["wins"] == 5
    assert lazy["losses"] == 9
    assert lazy["ties"] == 0
    assert lazy["final_standing"] == 3
    assert lazy["points_for"] == 1400.0
    assert lazy["drops"] == 0
    assert lazy["activity_score"] == 0.5
    assert len(lazy["leaderboard"]) == 4
    assert lazy["leaderboard"][0]["rank"] == 1
    assert lazy["leaderboard"][0]["team_name"] == "Charlie Couch"
    assert lazy["leaderboard"][0]["total_moves"] == 0
    # Sorted by total_moves asc: Charlie (0) < Alpha (2) < Bravo (3, $75) <= Delta (3, $60 -> wait Delta $60 < Bravo $75!)
    assert [e["team_name"] for e in lazy["leaderboard"]] == [
        "Charlie Couch",
        "Alpha Aces",
        "Delta Dogs",
        "Bravo Bombers",
    ]
    alpha_act = next(e for e in lazy["leaderboard"] if e["team_name"] == "Alpha Aces")
    assert alpha_act["drops"] == 1
    assert alpha_act["wins"] == 11
    assert alpha_act["final_standing"] == 1

    # 4. Biggest Fleece -> Trade 2 with embedded 3-pillar TradeDetail!
    fleece = acc["biggest_fleece"]
    assert fleece is not None
    assert fleece["winner_team_name"] == "Bravo Bombers"
    assert fleece["loser_team_name"] == "Delta Dogs"
    td = fleece["trade_detail"]
    assert td["trade_id"] == fleece["trade_id"]
    assert len(td["sides"]) == 2
    assert "grade_summary" in td
    assert "weekly_trajectory" in td

    # 5. Positional MVPs -> All 6 positions, ranked PURELY by total_points + Top 12 leaderboards
    pos_mvps = acc["positional_mvps"]
    assert [p["position"] for p in pos_mvps] == ["QB", "RB", "WR", "TE", "D/ST", "K"]
    rb_mvp = next(p for p in pos_mvps if p["position"] == "RB")
    assert rb_mvp["player_id"] == 102
    assert rb_mvp["total_points"] == 158.5
    assert rb_mvp["weighted_score"] == rb_mvp["total_points"]
    assert rb_mvp["playoff_points"] == 60.0
    assert rb_mvp["playoff_bonus_points"] == 0.0
    assert len(rb_mvp["weekly_log"]) == 3
    assert len(rb_mvp["leaderboard"]) >= 4
    assert rb_mvp["leaderboard"][0]["player_id"] == 102
    assert rb_mvp["leaderboard"][0]["primary_value"] == 158.5
    assert rb_mvp["leaderboard"][0]["primary_label"] == "158.5 pts"
    assert rb_mvp["leaderboard"][0]["secondary_label"] == "60.0 PO · 3 gms"
    assert rb_mvp["leaderboard"][1]["player_id"] == 103
    assert len(rb_mvp["leaderboard"][1]["weekly_log"]) == 2

    # 6. Worst Manager Week -> Bravo Bombers Wk 2
    fumble = acc["worst_manager_week"]
    assert fumble is not None
    assert fumble["week"] == 2
    assert fumble["starter_pct"] == 31.2
    assert fumble["would_have_won"] is True

    # 7a. Best Bench Warmer (overall) -> Bench Backup QB (121) + leaderboard
    bench_all = acc["best_bench_warmer"]
    assert bench_all is not None
    assert bench_all["player_id"] == 121
    assert bench_all["default_position"] == "QB"
    assert bench_all["bench_points"] == 150.0
    assert bench_all["leaderboard"][0]["player_id"] == 121
    assert bench_all["leaderboard"][0]["primary_label"] == "150.0 bn"
    assert bench_all["leaderboard"][0]["secondary_label"] == "2 wks · Hi 75.0"
    assert bench_all["leaderboard"][1]["player_id"] == 110
    assert len(bench_all["leaderboard"][1]["weekly_log"]) == 5

    # 7b. Best Non-QB Bench Warmer -> Pine Rider WR (110) with START/BENCH/BYE/IR log statuses & leaderboard!
    bench_non_qb = acc["best_non_qb_bench_warmer"]
    assert bench_non_qb is not None
    assert bench_non_qb["player_id"] == 110
    assert bench_non_qb["default_position"] == "WR"
    assert bench_non_qb["bench_points"] == 120.0
    assert [w["status"] for w in bench_non_qb["weekly_log"]] == [
        "BENCH",
        "BENCH",
        "BENCH",
        "BYE",
        "IR",
    ]
    assert bench_non_qb["leaderboard"][0]["player_id"] == 110
    assert all(e["default_position"] != "QB" for e in bench_non_qb["leaderboard"])

    # 8. Best Keeper -> Keeper Stud RB (111) with weekly_log & leaderboard
    keeper = acc["best_keeper"]
    assert keeper is not None
    assert keeper["player_id"] == 111
    assert keeper["kept_round"] == 5
    assert len(keeper["weekly_log"]) == 3
    assert [e["player_id"] for e in keeper["leaderboard"]] == [111, 112]
    assert keeper["leaderboard"][0]["primary_value"] == 105.0
    assert keeper["leaderboard"][0]["primary_label"] == "105.0 pts"
    assert keeper["leaderboard"][0]["secondary_label"] == "Rd 5 · 40.0 PO"
    assert keeper["leaderboard"][0]["acquisition_label"] == "Rd 5 Keeper"
    assert keeper["leaderboard"][1]["acquisition_label"] == "Rd 3 Keeper"

    # 9. Biggest Upset -> Full starters + bench lineups for BOTH teams!
    upset = acc["biggest_upset"]
    assert upset is not None
    assert upset["matchup_id"] > 0
    assert upset["week"] == 1
    assert upset["underdog_team_name"] == "Delta Dogs"
    assert upset["favorite_team_name"] == "Alpha Aces"
    assert upset["projection_deficit"] == 40.0
    assert len(upset["underdog_starters"]) == 2
    assert len(upset["underdog_bench"]) == 1
    assert upset["underdog_bench_points"] == 11.2
    assert len(upset["favorite_starters"]) == 2
    assert len(upset["favorite_bench"]) == 1
    assert upset["favorite_bench_points"] == 18.5

    # 10. Avatar: The Last Airbender -> Super TE (107) on losing Championship team (Team 2)!
    # Winning starter 101 (shortfall 28), Toilet Bowl starter 106 (shortfall 35), and bench 118 MUST be excluded!
    avatar = acc["avatar_last_airbender"]
    assert avatar is not None
    assert avatar["player_id"] == 107
    assert avatar["full_name"] == "Super TE"
    assert avatar["team_name"] == "Bravo Bombers"
    assert avatar["opponent_team_name"] == "Alpha Aces"
    assert avatar["week"] == 15
    assert avatar["playoff_round_label"] == "Championship"
    assert avatar["projected_points"] == 22.5
    assert avatar["actual_points"] == 2.1
    assert avatar["points_shortfall"] == 20.4
    assert avatar["team_score"] == 120.0
    assert avatar["opponent_score"] == 140.0
    assert avatar["loss_margin"] == 20.0
    assert len(avatar["weekly_log"]) >= 2
    assert [e["player_id"] for e in avatar["leaderboard"]] == [107, 112]
    assert avatar["leaderboard"][0]["rank"] == 1
    assert avatar["leaderboard"][1]["points_shortfall"] == 8.0


def test_championship_week_gate_and_all_time_rafters() -> None:
    """Verifies active mid-season year is hidden, Championship Week goes live, and ?season=all returns Rafters only."""
    session, sf = _make_session()
    _seed_trophy_room_fixture(session)

    # Add an active 2026 season at Week 7 (mid-season < Week 17 championship week!)
    active_season = Season(
        season_year=2026,
        league_id="999",
        league_name="Trophy Test League",
        is_active=True,
        is_completed=False,
        regular_season_weeks=14,
        current_week=7,
        playoff_team_count=8,
        playoff_matchup_length=1,
        faab_budget=100,
    )
    session.add(active_season)
    session.flush()
    t_a = Team(id=10, season_year=2026, espn_team_id=1, team_name="Live Alpha", manager_id=1, points_for=Decimal("820.00"), faab_remaining=80)
    t_b = Team(id=11, season_year=2026, espn_team_id=2, team_name="Live Bravo", manager_id=2, points_for=Decimal("780.00"), faab_remaining=100)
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

    assert is_season_eligible_for_trophy_room(active_season) is False
    assert compute_season_accolades(session, 2026) is None

    app = create_app({"TESTING": True, "SESSION_FACTORY": sf})
    client = app.test_client()

    # 1. Default route during mid-season hides 2026 and defaults to latest completed (2025)
    r_default = client.get("/api/v1/trophy-room")
    assert r_default.status_code == 200
    d_default = r_default.get_json()
    assert d_default["selected_season"] == 2025
    assert 2026 not in d_default["available_seasons"]
    assert d_default["season_accolades"] is not None

    # 2. Explicitly querying mid-season ?season=2026 returns 200 OK with accolades=None (no premature stats!)
    r_mid = client.get("/api/v1/trophy-room?season=2026")
    assert r_mid.status_code == 200
    d_mid = r_mid.get_json()
    assert d_mid["selected_season"] == 2026
    assert d_mid["featured_champion"] is None
    assert d_mid["season_accolades"] is None
    assert 2026 not in d_mid["available_seasons"]
    assert len(d_mid["banners"]) == 1

    # 3. ?season=all returns All-Time Rafters (banners only, selected_season=None, accolades=None)
    r_all = client.get("/api/v1/hall-of-fame?season=all")
    assert r_all.status_code == 200
    d_all = r_all.get_json()
    assert d_all["selected_season"] is None
    assert d_all["featured_champion"] is None
    assert d_all["season_accolades"] is None
    assert len(d_all["banners"]) == 1

    # 4. Advance 2026 to Championship Week (Week 17) -> 2026 GOES LIVE with is_in_progress=True!
    active_season.current_week = 17
    session.commit()
    assert is_season_eligible_for_trophy_room(active_season) is True

    r_champ_wk = client.get("/api/v1/trophy-room")
    assert r_champ_wk.status_code == 200
    d_live = r_champ_wk.get_json()
    assert 2026 in d_live["available_seasons"]
    assert d_live["selected_season"] == 2026  # Defaults to live Championship Week season!
    assert d_live["featured_champion"] is None
    assert d_live["season_accolades"] is not None
    assert d_live["season_accolades"]["is_in_progress"] is True
    assert d_live["season_accolades"]["most_bounties"]["team_name"] == "Live Alpha"
    assert d_live["season_accolades"]["most_points_for"]["team_name"] == "Live Alpha"


def test_featured_champion_full_championship_matchup_lineups_and_two_week_final() -> None:
    """Verifies featured_champion.championship_matchup includes full starters/bench and 2-week finals."""
    session, sf = _make_session()
    _seed_trophy_room_fixture(session)

    app = create_app({"TESTING": True, "SESSION_FACTORY": sf})
    client = app.test_client()

    res = client.get("/api/v1/trophy-room?season=2025")
    assert res.status_code == 200
    data = res.get_json()
    cm = data["featured_champion"]["championship_matchup"]
    assert cm["week"] == 15
    assert cm["weeks"] == [15]
    assert cm["champion_team_name"] == "Alpha Aces"
    assert cm["champion_manager_name"] == "Alpha Mgr"
    assert cm["champion_score"] == 140.0
    assert cm["winning_score"] == 140.0
    assert cm["runner_up_team_name"] == "Bravo Bombers"
    assert cm["runner_up_score"] == 120.0
    assert cm["margin"] == 20.0
    assert cm["margin_of_victory"] == 20.0
    assert len(cm["champion_starters"]) == 5  # 101, 102, 104, 105, 111
    assert len(cm["champion_bench"]) == 1  # 113
    assert cm["champion_bench_points"] == 14.5
    assert len(cm["runner_up_starters"]) == 2  # 107, 112
    assert len(cm["runner_up_bench"]) == 1  # 118
    assert cm["runner_up_projected_score"] == 36.5

    # Now test a 2-week championship final (Weeks 16 & 17)
    champ_m = (
        session.query(Matchup)
        .filter(Matchup.season_year == 2025, Matchup.matchup_type == "WINNERS_BRACKET")
        .one()
    )
    champ_m.week = 16
    champ_m.points_by_scoring_period = {"home": {"15": 140.0, "16": 110.0}, "away": {"15": 120.0, "16": 100.0}}
    champ_m.home_score = Decimal("250.00")
    champ_m.away_score = Decimal("220.00")
    session.add_all([
        WeeklyLineup(season_year=2025, week=16, team_id=1, player_id=101, slot_position="QB", is_starter=True, actual_points=Decimal("25.00"), projected_points=Decimal("20.00")),
        WeeklyLineup(season_year=2025, week=16, team_id=2, player_id=107, slot_position="TE", is_starter=True, actual_points=Decimal("10.00"), projected_points=Decimal("12.00")),
    ])
    session.commit()

    res_2wk = client.get("/api/v1/trophy-room?season=2025")
    assert res_2wk.status_code == 200
    cm2 = res_2wk.get_json()["featured_champion"]["championship_matchup"]
    assert cm2["weeks"] == [15, 16]
    p101 = next(p for p in cm2["champion_starters"] if p["player_id"] == 101)
    assert p101["actual_points"] == 30.0  # 5.0 (Wk 15) + 25.0 (Wk 16)
    assert p101["projected_points"] == 53.0  # 33.0 + 20.0
    p107 = next(p for p in cm2["runner_up_starters"] if p["player_id"] == 107)
    assert p107["actual_points"] == 12.1  # 2.1 + 10.0


def test_positional_mvp_pure_total_points_and_leaderboard_cap_12() -> None:
    """Verifies Positional MVPs rank strictly by total_points (bench included, tie-break PO pts) and cap at 12."""
    session, _ = _make_session()
    season = Season(
        season_year=2025, league_id="999", league_name="Pure Pts League",
        is_active=False, is_completed=True, regular_season_weeks=14,
        current_week=17, playoff_team_count=4, faab_budget=100,
    )
    session.add(season)
    session.add(Manager(id=1, espn_member_id="{M1}", display_name="Mgr 1", is_active=True))
    session.add(Team(id=1, season_year=2025, espn_team_id=1, team_name="Team 1", manager_id=1, points_for=Decimal("1000.00"), final_standing=1))
    session.flush()

    # Create 15 WRs:
    # - WR #1 (pid 500): 200 total pts (ALL on bench) -> MUST beat WR #2 (pid 501) who has 190 starter pts!
    # - WR #3 (pid 502): 190 total pts with 40 playoff pts -> MUST beat WR #2 (190 total pts, 10 playoff pts)!
    # - Plus 12 more WRs -> verify leaderboard caps at 12!
    for i in range(15):
        session.add(Player(espn_player_id=500 + i, full_name=f"WR Player {i}", default_position="WR", pro_team="NFL"))
    session.flush()

    session.add_all([
        WeeklyLineup(season_year=2025, week=1, team_id=1, player_id=500, slot_position="BE", is_starter=False, actual_points=Decimal("200.00"), projected_points=Decimal("15.00")),
        WeeklyLineup(season_year=2025, week=1, team_id=1, player_id=501, slot_position="WR", is_starter=True, actual_points=Decimal("180.00"), projected_points=Decimal("15.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=1, player_id=501, slot_position="WR", is_starter=True, actual_points=Decimal("10.00"), projected_points=Decimal("15.00")),
        WeeklyLineup(season_year=2025, week=1, team_id=1, player_id=502, slot_position="WR", is_starter=True, actual_points=Decimal("150.00"), projected_points=Decimal("15.00")),
        WeeklyLineup(season_year=2025, week=15, team_id=1, player_id=502, slot_position="WR", is_starter=True, actual_points=Decimal("40.00"), projected_points=Decimal("15.00")),
    ])
    for i in range(3, 15):
        session.add(
            WeeklyLineup(
                season_year=2025, week=1, team_id=1, player_id=500 + i,
                slot_position="BE", is_starter=False,
                actual_points=Decimal(str(100 - i)), projected_points=Decimal("10.00"),
            )
        )
    session.commit()

    acc = compute_season_accolades(session, 2025)
    assert acc is not None
    wr_mvp = next(p for p in acc["positional_mvps"] if p["position"] == "WR")
    assert wr_mvp["player_id"] == 500  # 200 bench pts beats 190 starter pts!
    assert wr_mvp["total_points"] == 200.0
    assert wr_mvp["weighted_score"] == 200.0
    assert len(wr_mvp["leaderboard"]) == 12  # Strictly capped at 12!
    assert [e["player_id"] for e in wr_mvp["leaderboard"][:3]] == [500, 502, 501]
    assert wr_mvp["leaderboard"][1]["playoff_points"] == 40.0
    assert wr_mvp["leaderboard"][2]["playoff_points"] == 10.0


def test_taco_award_detection_and_zero_false_positive_guardrails() -> None:
    """Verifies Taco Award detects empty slots, OUT/IR/SUSP, BYE/INACTIVE, and blocks healthy 0-pt duds."""
    session, _ = _make_session()
    season = Season(
        season_year=2025,
        league_id="999",
        league_name="Taco Test League",
        is_active=False,
        is_completed=True,
        regular_season_weeks=14,
        current_week=17,
        playoff_team_count=2,
        faab_budget=100,
        roster_slots={"QB": 1, "RB": 2, "WR": 1},  # 4 required starter slots
    )
    session.add(season)
    session.add_all([
        Manager(id=1, espn_member_id="{M1}", display_name="Taco Mgr", is_active=True),
        Manager(id=2, espn_member_id="{M2}", display_name="Clean Mgr", is_active=True),
    ])
    session.add_all([
        Team(id=1, season_year=2025, espn_team_id=1, team_name="Taco Town", manager_id=1, wins=4, losses=10, points_for=Decimal("1200.00"), final_standing=2),
        Team(id=2, season_year=2025, espn_team_id=2, team_name="Sharp Squad", manager_id=2, wins=10, losses=4, points_for=Decimal("1600.00"), final_standing=1),
    ])
    session.add_all([
        Player(espn_player_id=1, full_name="QB One", default_position="QB", pro_team="BUF"),
        Player(espn_player_id=2, full_name="RB One", default_position="RB", pro_team="SF"),
        Player(espn_player_id=3, full_name="RB Hurt", default_position="RB", pro_team="NYG"),
        Player(espn_player_id=4, full_name="WR Bye", default_position="WR", pro_team="MIA"),
        Player(espn_player_id=5, full_name="QB Two", default_position="QB", pro_team="KC"),
        Player(espn_player_id=6, full_name="RB Two", default_position="RB", pro_team="DET"),
        Player(espn_player_id=7, full_name="RB Three", default_position="RB", pro_team="PHI"),
        Player(espn_player_id=8, full_name="WR Dud", default_position="WR", pro_team="NYJ"),
    ])
    session.flush()

    # Completed matchups Weeks 6 & 7: Sharp Squad beats Taco Town both weeks
    session.add_all([
        Matchup(
            season_year=2025, week=6, espn_matchup_id=60, matchup_type="REGULAR",
            home_team_id=1, away_team_id=2,
            home_score=Decimal("50.00"), away_score=Decimal("100.00"),
            winner_team_id=2, is_completed=True,
        ),
        Matchup(
            season_year=2025, week=7, espn_matchup_id=70, matchup_type="REGULAR",
            home_team_id=1, away_team_id=2,
            home_score=Decimal("60.00"), away_score=Decimal("110.00"),
            winner_team_id=2, is_completed=True,
        ),
    ])

    session.add_all([
        # Week 6: Sharp Squad starts all 4 (mode=4); WR Dud has proj=11.5, actual=0.0 -> MUST NOT be flagged!
        # Plus RB Three has stale retroactive injury_status="OUT" with proj=14.0, actual=0.0 -> MUST NOT be flagged!
        WeeklyLineup(season_year=2025, week=6, team_id=2, player_id=5, slot_position="QB", is_starter=True, actual_points=Decimal("25.00"), projected_points=Decimal("22.00")),
        WeeklyLineup(season_year=2025, week=6, team_id=2, player_id=6, slot_position="RB", is_starter=True, actual_points=Decimal("20.00"), projected_points=Decimal("16.00")),
        WeeklyLineup(season_year=2025, week=6, team_id=2, player_id=7, slot_position="RB", is_starter=True, actual_points=Decimal("0.00"), projected_points=Decimal("14.00"), weekly_stats={"injury_status": "OUT"}),
        WeeklyLineup(season_year=2025, week=6, team_id=2, player_id=8, slot_position="WR", is_starter=True, actual_points=Decimal("0.00"), projected_points=Decimal("11.50")),

        # Week 6: Taco Town starts ONLY 3/4 starters (missing 2nd RB -> EMPTY_SLOT!) AND starts WR Bye on BYE (proj=0, act=0, has_game_started=False)!
        WeeklyLineup(season_year=2025, week=6, team_id=1, player_id=1, slot_position="QB", is_starter=True, actual_points=Decimal("20.00"), projected_points=Decimal("19.00")),
        WeeklyLineup(season_year=2025, week=6, team_id=1, player_id=2, slot_position="RB", is_starter=True, actual_points=Decimal("15.00"), projected_points=Decimal("15.00")),
        WeeklyLineup(season_year=2025, week=6, team_id=1, player_id=4, slot_position="WR", is_starter=True, actual_points=Decimal("0.00"), projected_points=Decimal("0.00"), weekly_stats={"has_game_started": False}),

        # Week 7: Sharp Squad WINS (110-60) while strategically leaving 1 starter slot empty (3/4 starters)!
        # Strategic EMPTY_SLOT in a WIN MUST be excluded!
        WeeklyLineup(season_year=2025, week=7, team_id=2, player_id=5, slot_position="QB", is_starter=True, actual_points=Decimal("28.00"), projected_points=Decimal("22.00")),
        WeeklyLineup(season_year=2025, week=7, team_id=2, player_id=6, slot_position="RB", is_starter=True, actual_points=Decimal("22.00"), projected_points=Decimal("16.00")),
        WeeklyLineup(season_year=2025, week=7, team_id=2, player_id=8, slot_position="WR", is_starter=True, actual_points=Decimal("12.00"), projected_points=Decimal("11.00")),

        # Week 7: Taco Town starts all 4, but RB Hurt is explicitly OUT with proj=0, act=0!
        WeeklyLineup(season_year=2025, week=7, team_id=1, player_id=1, slot_position="QB", is_starter=True, actual_points=Decimal("20.00"), projected_points=Decimal("19.00")),
        WeeklyLineup(season_year=2025, week=7, team_id=1, player_id=2, slot_position="RB", is_starter=True, actual_points=Decimal("15.00"), projected_points=Decimal("15.00")),
        WeeklyLineup(season_year=2025, week=7, team_id=1, player_id=3, slot_position="RB", is_starter=True, actual_points=Decimal("0.00"), projected_points=Decimal("0.00"), weekly_stats={"injury_status": "OUT", "injured": True}),
        WeeklyLineup(season_year=2025, week=7, team_id=1, player_id=4, slot_position="WR", is_starter=True, actual_points=Decimal("14.00"), projected_points=Decimal("12.00")),
    ])
    session.commit()

    acc = compute_season_accolades(session, 2025)
    assert acc is not None
    taco = acc["taco_award"]
    assert taco is not None
    assert taco["team_name"] == "Taco Town"
    assert taco["total_incidents"] == 3
    assert taco["weeks_affected"] == 2
    assert taco["empty_slots"] == 1
    assert taco["out_ir_starts"] == 1
    assert taco["bye_inactive_starts"] == 1
    assert taco["losses_with_taco"] == 2
    assert [(i["week"], i["reason"], i["player_name"]) for i in taco["incidents"]] == [
        (6, "EMPTY_SLOT", "Empty RB Slot"),
        (6, "BYE", "WR Bye"),
        (7, "OUT", "RB Hurt"),
    ]
    assert len(taco["leaderboard"]) == 2
    assert taco["leaderboard"][0]["rank"] == 1
    assert taco["leaderboard"][0]["team_name"] == "Taco Town"
    assert taco["leaderboard"][1]["rank"] == 2
    assert taco["leaderboard"][1]["team_name"] == "Sharp Squad"
    assert taco["leaderboard"][1]["total_incidents"] == 0  # Zero false positives on WR Dud & stale OUT!


def test_taco_award_projectionless_season_and_clean_zero_incidents() -> None:
    """Verifies projection-less legacy seasons skip the proj==0 rule and 0-incident seasons return None."""
    session, _ = _make_session()
    season = Season(
        season_year=2019, league_id="999", league_name="Legacy League",
        is_active=False, is_completed=True, regular_season_weeks=14,
        current_week=17, playoff_team_count=2, faab_budget=100,
        roster_slots={"QB": 1, "WR": 1},
    )
    session.add(season)
    session.add_all([
        Manager(id=1, espn_member_id="{M1}", display_name="Mgr 1", is_active=True),
        Manager(id=2, espn_member_id="{M2}", display_name="Mgr 2", is_active=True),
    ])
    session.add_all([
        Team(id=1, season_year=2019, espn_team_id=1, team_name="Team 1", manager_id=1, points_for=Decimal("100.00")),
        Team(id=2, season_year=2019, espn_team_id=2, team_name="Team 2", manager_id=2, points_for=Decimal("90.00")),
    ])
    session.add_all([
        Player(espn_player_id=1, full_name="QB A", default_position="QB", pro_team="BUF"),
        Player(espn_player_id=2, full_name="WR Goose", default_position="WR", pro_team="NYJ"),
        Player(espn_player_id=3, full_name="QB B", default_position="QB", pro_team="KC"),
        Player(espn_player_id=4, full_name="WR B", default_position="WR", pro_team="SF"),
    ])
    session.flush()
    session.add(
        Matchup(
            season_year=2019, week=6, espn_matchup_id=60, matchup_type="REGULAR",
            home_team_id=1, away_team_id=2,
            home_score=Decimal("20.00"), away_score=Decimal("30.00"),
            winner_team_id=2, is_completed=True,
        )
    )
    # All projected_points == 0 (legacy DB without projections), and WR Goose scored 0.0 -> MUST NOT be flagged!
    session.add_all([
        WeeklyLineup(season_year=2019, week=6, team_id=1, player_id=1, slot_position="QB", is_starter=True, actual_points=Decimal("20.00"), projected_points=Decimal("0.00")),
        WeeklyLineup(season_year=2019, week=6, team_id=1, player_id=2, slot_position="WR", is_starter=True, actual_points=Decimal("0.00"), projected_points=Decimal("0.00")),
        WeeklyLineup(season_year=2019, week=6, team_id=2, player_id=3, slot_position="QB", is_starter=True, actual_points=Decimal("18.00"), projected_points=Decimal("0.00")),
        WeeklyLineup(season_year=2019, week=6, team_id=2, player_id=4, slot_position="WR", is_starter=True, actual_points=Decimal("12.00"), projected_points=Decimal("0.00")),
    ])
    session.commit()

    acc = compute_season_accolades(session, 2019)
    assert acc is not None
    assert acc["taco_award"] is None  # Clean season with 0 incidents -> None!
