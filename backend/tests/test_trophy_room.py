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
from backend.models.raw_snapshot import RawEspnSnapshot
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

    # 3. Least Active Manager -> Charlie Couch + W-L-T record, drops, and weighted activity_score leaderboard
    # Formula: 5*Trade + 2*Waiver + 1*FA + 0.1*FAAB
    # Charlie: 0.5 | Bravo: 5+2+1+7.5=15.5 | Alpha: 5+2+0+9.0=16.0 | Delta: 10+2+0+6.0=18.0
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
    assert [e["team_name"] for e in lazy["leaderboard"]] == [
        "Charlie Couch",
        "Bravo Bombers",
        "Alpha Aces",
        "Delta Dogs",
    ]
    assert [e["activity_score"] for e in lazy["leaderboard"]] == [0.5, 15.5, 16.0, 18.0]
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

    # 11. Best Loser -> Bravo Bombers (Wk 3 WEEKLY_HIGH_SCORE_LOSS, 142.8 pts, $10)
    best_loser = acc["best_loser"]
    assert best_loser is not None
    assert best_loser["team_name"] == "Bravo Bombers"
    assert best_loser["high_loss_count"] == 1
    assert best_loser["total_cash_won"] == 10.0
    assert best_loser["highest_loss_week"] == 3
    assert best_loser["highest_loss_points"] == 142.8
    assert len(best_loser["leaderboard"]) == 4
    assert best_loser["leaderboard"][0]["rank"] == 1
    assert best_loser["leaderboard"][0]["team_name"] == "Bravo Bombers"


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
    t_a.playoff_seed = 2
    t_a.wins = 10
    t_a.losses = 4
    t_b.playoff_seed = 1
    t_b.wins = 11
    t_b.losses = 3
    session.add(
        Matchup(
            season_year=2026, week=17, espn_matchup_id=99, matchup_type="WINNERS_BRACKET",
            home_team_id=10, away_team_id=11,
            home_score=Decimal("84.50"), away_score=Decimal("91.20"),
            home_projected=Decimal("124.00"), away_projected=Decimal("131.50"),
            is_completed=False,
        )
    )
    session.commit()
    assert is_season_eligible_for_trophy_room(active_season) is True

    r_champ_wk = client.get("/api/v1/trophy-room")
    assert r_champ_wk.status_code == 200
    d_live = r_champ_wk.get_json()
    assert 2026 in d_live["available_seasons"]
    assert d_live["selected_season"] == 2026  # Defaults to live Championship Week season!
    assert d_live["featured_champion"] is None
    # Banner Pending Championship Matchup populated with both finalists (Seed #1 first!)
    cp = d_live["championship_pending"]
    assert cp is not None
    assert cp["season_year"] == 2026
    assert cp["week"] == 17
    assert cp["weeks"] == [17]
    assert cp["team_a"]["team_name"] == "Live Bravo"
    assert cp["team_a"]["playoff_seed"] == 1
    assert cp["team_a"]["score"] == 91.2
    assert cp["team_a"]["projected_score"] == 131.5
    assert cp["team_b"]["team_name"] == "Live Alpha"
    assert cp["team_b"]["playoff_seed"] == 2
    assert cp["team_b"]["score"] == 84.5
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

    # Completed matchups Weeks 6 & 7: Sharp Squad beats Taco Town both weeks (scores match starter sums!)
    session.add_all([
        Matchup(
            season_year=2025, week=6, espn_matchup_id=60, matchup_type="REGULAR",
            home_team_id=1, away_team_id=2,
            home_score=Decimal("35.00"), away_score=Decimal("45.00"),
            winner_team_id=2, is_completed=True,
        ),
        Matchup(
            season_year=2025, week=7, espn_matchup_id=70, matchup_type="REGULAR",
            home_team_id=1, away_team_id=2,
            home_score=Decimal("49.00"), away_score=Decimal("62.00"),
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


def test_waiver_excludes_preseason_week0_and_non_qb_bench_excludes_flex_qbs() -> None:
    """Regression (#101):
    1. Preseason/keeper week=0 FA ADD (Malik Nabers bug) & drafted Wk 1 FA ADD with no drop
       MUST NOT win Best Waiver Pickup.
    2. Backup QBs stored as default_position='FLEX' who only sat on BE (detected via cross-season
       QB slot OR 0.04/yd passing decimal fingerprint like 22.44 pts) MUST NOT sneak into
       Best Non-QB Bench Warmer Top 12.
    """
    session, _ = _make_session()
    session.add_all([
        Season(
            season_year=2024, league_id="999", league_name="Test",
            is_active=False, is_completed=True, regular_season_weeks=14,
            current_week=17, playoff_team_count=2, faab_budget=100,
        ),
        Season(
            season_year=2025, league_id="999", league_name="Test",
            is_active=False, is_completed=True, regular_season_weeks=14,
            current_week=17, playoff_team_count=2, faab_budget=100,
        ),
    ])
    session.add(Manager(id=1, espn_member_id="{M1}", display_name="Mgr 1", is_active=True))
    session.add_all([
        Team(id=1, season_year=2024, espn_team_id=1, team_name="T 2024", manager_id=1, points_for=Decimal("1000.00")),
        Team(id=2, season_year=2025, espn_team_id=1, team_name="T 2025", manager_id=1, points_for=Decimal("1000.00")),
    ])
    session.add_all([
        Player(espn_player_id=901, full_name="Malik Nabers", default_position="WR", pro_team="NYG"),
        Player(espn_player_id=902, full_name="Drafted Star WR", default_position="WR", pro_team="CIN"),
        Player(espn_player_id=903, full_name="True Waiver WR", default_position="WR", pro_team="LAR"),
        # FLEX backup QB #1: sat on BE all 2025, started QB in 2024 (cross-season signal!)
        Player(espn_player_id=904, full_name="CrossSeason Flex QB", default_position="FLEX", pro_team="MIN"),
        # FLEX backup QB #2: sat on BE all 2025 with empty weekly_stats, scored 22.44 (0.04/yd pass fingerprint!)
        Player(espn_player_id=905, full_name="DecimalFp Flex QB", default_position="FLEX", pro_team="SEA"),
        # Genuine Non-QB Bench Warmer
        Player(espn_player_id=906, full_name="True Bench WR", default_position="WR", pro_team="GB"),
    ])
    session.flush()

    # 902 was drafted by Team 2
    session.add(DraftPick(season_year=2025, round=1, round_pick=1, overall_pick=1, team_id=2, player_id=902, is_keeper=False))

    # Transactions:
    # - 901 Malik Nabers: week=0, scoring_period=0 FREE_AGENT ADD (preseason load -> MUST BE EXCLUDED!)
    # - 902 Drafted Star WR: week=1 FREE_AGENT ADD with NO prior drop -> MUST BE EXCLUDED!
    # - 903 True Waiver WR: week=2 WAIVER ADD ($12) -> MUST WIN!
    tx_pre = Transaction(season_year=2025, week=0, scoring_period=0, espn_transaction_id="tx-pre", transaction_type="FREE_AGENT", status="EXECUTED", team_id=2, bid_amount=0)
    tx_fix = Transaction(season_year=2025, week=1, scoring_period=1, espn_transaction_id="tx-fix", transaction_type="FREE_AGENT", status="EXECUTED", team_id=2, bid_amount=0)
    tx_real = Transaction(season_year=2025, week=2, scoring_period=2, espn_transaction_id="tx-real", transaction_type="WAIVER", status="EXECUTED", team_id=2, bid_amount=12)
    session.add_all([tx_pre, tx_fix, tx_real])
    session.flush()
    session.add_all([
        TransactionItem(transaction_id=tx_pre.id, player_id=901, to_team_id=2, item_type="ADD"),
        TransactionItem(transaction_id=tx_fix.id, player_id=902, to_team_id=2, item_type="ADD"),
        TransactionItem(transaction_id=tx_real.id, player_id=903, to_team_id=2, item_type="ADD"),
    ])

    session.add_all([
        # Cross-season 2024 QB start for 904
        WeeklyLineup(season_year=2024, week=1, team_id=1, player_id=904, slot_position="QB", is_starter=True, actual_points=Decimal("18.00")),
        # 2025 starters for waiver check
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=901, slot_position="WR", is_starter=True, actual_points=Decimal("95.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=902, slot_position="WR", is_starter=True, actual_points=Decimal("85.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=903, slot_position="WR", is_starter=True, actual_points=Decimal("42.00")),
        # 2025 bench warmers: both FLEX QBs outscore True Bench WR, but MUST be excluded from Non-QB Bench Warmer!
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=904, slot_position="BE", is_starter=False, actual_points=Decimal("30.00")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=905, slot_position="BE", is_starter=False, actual_points=Decimal("22.44")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=906, slot_position="BE", is_starter=False, actual_points=Decimal("15.50")),
    ])
    session.commit()

    acc = compute_season_accolades(session, 2025)
    assert acc is not None

    # Best Waiver (overall & non-QB) must ONLY be True Waiver WR (903), NOT Nabers (901) or Drafted Star (902)!
    waiver = acc["best_non_qb_waiver_pickup"]
    assert waiver is not None
    assert waiver["player_id"] == 903
    assert [e["player_id"] for e in waiver["leaderboard"]] == [903]

    # Best Bench Warmer (overall) has 904 & 905 inferred as QB!
    bw_all = acc["best_bench_warmer"]
    assert bw_all is not None
    assert bw_all["player_id"] == 904
    assert bw_all["default_position"] == "QB"
    assert [e["default_position"] for e in bw_all["leaderboard"]] == ["QB", "QB", "WR"]

    # Best Non-QB Bench Warmer strictly excludes BOTH FLEX QBs (904 & 905)!
    bw_non_qb = acc["best_non_qb_bench_warmer"]
    assert bw_non_qb is not None
    assert bw_non_qb["player_id"] == 906
    assert [e["player_id"] for e in bw_non_qb["leaderboard"]] == [906]
    assert all(e["default_position"] != "QB" for e in bw_non_qb["leaderboard"])


def test_taco_award_excludes_in_game_injuries_and_deep_parser_preserves_projection() -> None:
    """Regression (#108 Omar Cooper bug):
    1. `deep_parsers.upsert_weekly_lineups_from_payload` MUST record `games_played=1` and
       preserve pre-game `projected_points` when a player suited up (`stat 210 == 1.0`),
       got injured in-game (`actual == 0.0`), and was later marked `OUT`/`IR` on ESPN.
    2. `_compute_taco_award` MUST exclude in-game injuries via BOTH `weekly_stats["games_played"] >= 1`
       AND archived `raw_espn_snapshots` (`stat 210 == 1.0`) for pre-existing DB rows!
    """
    from backend.jobs.deep_parsers import upsert_weekly_lineups_from_payload

    session, _ = _make_session()
    season = Season(
        season_year=2026, league_id="999", league_name="Injury Test League",
        is_active=False, is_completed=True, regular_season_weeks=14,
        current_week=17, playoff_team_count=2, faab_budget=100,
        roster_slots={"QB": 1, "WR": 2},
    )
    session.add(season)
    session.add_all([
        Manager(id=1, espn_member_id="{M1}", display_name="Greg", is_active=True),
        Manager(id=2, espn_member_id="{M2}", display_name="Opp", is_active=True),
    ])
    t1 = Team(id=1, season_year=2026, espn_team_id=1, team_name="Greg FC", manager_id=1, wins=7, losses=7, points_for=Decimal("1500.00"))
    t2 = Team(id=2, season_year=2026, espn_team_id=2, team_name="Opp FC", manager_id=2, wins=7, losses=7, points_for=Decimal("1500.00"))
    session.add_all([t1, t2])
    session.add_all([
        Player(espn_player_id=4723820, full_name="Omar Cooper Jr.", default_position="WR", pro_team="NYJ"),
        Player(espn_player_id=4723821, full_name="PreGame Out WR", default_position="WR", pro_team="MIA"),
        Player(espn_player_id=4723822, full_name="SnapInGame Hurt WR", default_position="WR", pro_team="LAR"),
        Player(espn_player_id=4723823, full_name="Healthy QB", default_position="QB", pro_team="BUF"),
        Player(espn_player_id=4723824, full_name="Opp QB", default_position="QB", pro_team="KC"),
        Player(espn_player_id=4723825, full_name="Opp WR1", default_position="WR", pro_team="CIN"),
        Player(espn_player_id=4723826, full_name="Opp WR2", default_position="WR", pro_team="DAL"),
    ])
    session.flush()
    session.add(
        Matchup(
            season_year=2026, week=6, espn_matchup_id=60, matchup_type="REGULAR",
            home_team_id=1, away_team_id=2,
            home_score=Decimal("22.00"), away_score=Decimal("43.00"),
            winner_team_id=2, is_completed=True,
        )
    )

    # 1. Verify deep_parsers preserves projection & sets games_played=1 for Omar Cooper (210=1.0, OUT post-game)
    #    while zeroing projection & setting games_played=0 for PreGame Out WR (empty stats={}, OUT pre-game)!
    boxscore_payload = {
        "schedule": [
            {
                "matchupPeriodId": 6,
                "home": {
                    "teamId": 1,
                    "rosterForCurrentScoringPeriod": {
                        "entries": [
                            {
                                "lineupSlotId": 0,  # QB
                                "playerId": 4723823,
                                "playerPoolEntry": {
                                    "appliedStatTotal": 22.0,
                                    "player": {
                                        "id": 4723823,
                                        "fullName": "Healthy QB",
                                        "defaultPositionId": 1,
                                        "injuryStatus": "ACTIVE",
                                        "stats": [
                                            {"scoringPeriodId": 6, "statSourceId": 0, "statSplitTypeId": 1, "appliedTotal": 22.0, "stats": {"210": 1.0, "3": 280}},
                                            {"scoringPeriodId": 6, "statSourceId": 1, "statSplitTypeId": 1, "appliedTotal": 20.5, "stats": {}},
                                        ],
                                    },
                                },
                            },
                            {
                                "lineupSlotId": 4,  # WR - Omar Cooper Jr. (played & got hurt play #1!)
                                "playerId": 4723820,
                                "playerPoolEntry": {
                                    "appliedStatTotal": 0.0,
                                    "player": {
                                        "id": 4723820,
                                        "fullName": "Omar Cooper Jr.",
                                        "defaultPositionId": 3,
                                        "injuryStatus": "OUT",
                                        "injured": True,
                                        "stats": [
                                            {"scoringPeriodId": 6, "statSourceId": 0, "statSplitTypeId": 1, "appliedTotal": 0.0, "stats": {"210": 1.0, "156": 1.0}},
                                            {"scoringPeriodId": 6, "statSourceId": 1, "statSplitTypeId": 1, "appliedTotal": 11.4, "stats": {}},
                                        ],
                                    },
                                },
                            },
                            {
                                "lineupSlotId": 4,  # WR - PreGame Out WR (truly OUT pre-game, stats={})
                                "playerId": 4723821,
                                "playerPoolEntry": {
                                    "appliedStatTotal": 0.0,
                                    "player": {
                                        "id": 4723821,
                                        "fullName": "PreGame Out WR",
                                        "defaultPositionId": 3,
                                        "injuryStatus": "OUT",
                                        "injured": True,
                                        "stats": [
                                            {"scoringPeriodId": 6, "statSourceId": 0, "statSplitTypeId": 1, "appliedTotal": 0.0, "stats": {}},
                                            {"scoringPeriodId": 6, "statSourceId": 1, "statSplitTypeId": 1, "appliedTotal": 9.8, "stats": {}},
                                        ],
                                    },
                                },
                            },
                        ]
                    },
                },
                "away": {"teamId": 2, "rosterForCurrentScoringPeriod": {"entries": []}},
            }
        ]
    }
    upsert_weekly_lineups_from_payload(session, season, boxscore_payload, {1: t1, 2: t2}, weeks=[6])

    omar_wl = session.query(WeeklyLineup).filter_by(season_year=2026, week=6, player_id=4723820).one()
    preout_wl = session.query(WeeklyLineup).filter_by(season_year=2026, week=6, player_id=4723821).one()
    assert float(omar_wl.projected_points) == 11.4  # Preserved! NOT wiped to 0.0!
    assert omar_wl.weekly_stats["games_played"] == 1
    assert float(preout_wl.projected_points) == 0.0  # Zeroed because truly OUT pre-game!
    assert preout_wl.weekly_stats["games_played"] == 0

    # 2. Also test legacy pre-fix DB row (proj wiped to 0.0 & no games_played key) rescued by raw_espn_snapshots!
    session.add_all([
        WeeklyLineup(season_year=2026, week=6, team_id=2, player_id=4723824, slot_position="QB", is_starter=True, actual_points=Decimal("25.00"), projected_points=Decimal("20.00")),
        WeeklyLineup(season_year=2026, week=6, team_id=2, player_id=4723825, slot_position="WR", is_starter=True, actual_points=Decimal("18.00"), projected_points=Decimal("15.00")),
        # Simulated old-parser row: proj wiped to 0.0, injury_status=INJURY_RESERVE, NO games_played key
        WeeklyLineup(season_year=2026, week=6, team_id=2, player_id=4723822, slot_position="WR", is_starter=True, actual_points=Decimal("0.00"), projected_points=Decimal("0.00"), weekly_stats={"injury_status": "INJURY_RESERVE", "injured": True}),
        RawEspnSnapshot(
            season_year=2026,
            view_name="mBoxscore",
            scoring_period=6,
            payload={
                "teams": [
                    {
                        "id": 2,
                        "roster": {
                            "entries": [
                                {
                                    "playerId": 4723822,
                                    "playerPoolEntry": {
                                        "player": {
                                            "id": 4723822,
                                            "stats": [
                                                {"scoringPeriodId": 6, "statSourceId": 0, "statSplitTypeId": 1, "appliedTotal": 0.0, "stats": {"210": 1.0}}
                                            ],
                                        }
                                    },
                                }
                            ]
                        },
                    }
                ]
            },
        ),
    ])
    session.commit()

    acc = compute_season_accolades(session, 2026)
    assert acc is not None
    taco = acc["taco_award"]
    assert taco is not None
    # ONLY PreGame Out WR (4723821) is flagged — Omar Cooper Jr. AND SnapInGame Hurt WR are BOTH excluded!
    assert taco["team_name"] == "Greg FC"
    assert taco["total_incidents"] == 1
    assert [i["player_name"] for i in taco["incidents"]] == ["PreGame Out WR"]
    opp_entry = next(e for e in taco["leaderboard"] if e["team_name"] == "Opp FC")
    assert opp_entry["total_incidents"] == 0


def test_taco_award_historical_2025_false_positive_guards() -> None:
    """Regression (#117):
    1. A historical week with missing projections (<80% of starters projected) MUST NOT trigger
       proj==0 Taco flags or retroactive end-of-season OUT/IR tags without DNP proof.
    2. An NFL D/ST scoring 0.0 outside bye weeks (Weeks 1-4, 15-18) is NEVER flagged.
    3. A healthy unprojected depth WR (proj=0, act=0, has_game_started=True, injured=False)
       is NOT flagged as INACTIVE without positive DNP proof.
    4. A partially-scraped week where <75% of teams have full starters skips EMPTY_SLOT.
    """
    session, _ = _make_session()
    season = Season(
        season_year=2025, league_id="999", league_name="Historical 2025",
        is_active=False, is_completed=True, regular_season_weeks=14,
        current_week=17, playoff_team_count=4, faab_budget=100,
        roster_slots={"QB": 1, "WR": 1, "D/ST": 1},  # 3 required starters
    )
    session.add(season)
    session.add_all([
        Manager(id=i, espn_member_id=f"{{M{i}}}", display_name=f"Mgr {i}", is_active=True)
        for i in range(1, 5)
    ])
    session.add_all([
        Team(id=i, season_year=2025, espn_team_id=i, team_name=f"Team {i}", manager_id=i, points_for=Decimal("1000.00"))
        for i in range(1, 5)
    ])
    session.add_all([
        Player(espn_player_id=10, full_name="QB 1", default_position="QB", pro_team="BUF"),
        Player(espn_player_id=11, full_name="WR RetroOut", default_position="WR", pro_team="NYJ"),
        Player(espn_player_id=-16001, full_name="Falcons D/ST", default_position="D/ST", pro_team="ATL"),
        Player(espn_player_id=12, full_name="QB 2", default_position="QB", pro_team="KC"),
        Player(espn_player_id=13, full_name="WR Depth", default_position="WR", pro_team="LAR"),
        Player(espn_player_id=-16002, full_name="Bills D/ST", default_position="D/ST", pro_team="BUF"),
        Player(espn_player_id=14, full_name="QB 3", default_position="QB", pro_team="PHI"),
        Player(espn_player_id=15, full_name="WR 3", default_position="WR", pro_team="DAL"),
        Player(espn_player_id=-16003, full_name="Bears D/ST", default_position="D/ST", pro_team="CHI"),
        Player(espn_player_id=16, full_name="QB 4", default_position="QB", pro_team="SF"),
        Player(espn_player_id=17, full_name="WR 4", default_position="WR", pro_team="MIA"),
        Player(espn_player_id=-16004, full_name="Bengals D/ST", default_position="D/ST", pro_team="CIN"),
    ])
    session.flush()
    session.add_all([
        # Week 1: Complete projections (for most) EXCEPT Falcons D/ST has proj=0, act=0 (non-bye Wk 1 -> MUST NOT flag!)
        # AND WR Depth has proj=0, act=0, has_game_started=True, injured=False -> MUST NOT flag!
        Matchup(season_year=2025, week=1, espn_matchup_id=1, matchup_type="REGULAR", home_team_id=1, away_team_id=2, home_score=Decimal("32"), away_score=Decimal("30"), winner_team_id=1, is_completed=True),
        Matchup(season_year=2025, week=1, espn_matchup_id=2, matchup_type="REGULAR", home_team_id=3, away_team_id=4, home_score=Decimal("39"), away_score=Decimal("49"), winner_team_id=4, is_completed=True),
        # Week 2: Missing projections (0% projected!) + only 2/4 teams have 3 starters (partially scraped -> skip EMPTY_SLOT!)
        # + WR RetroOut has stale end-of-season OUT with no DNP proof -> MUST NOT flag!
        Matchup(season_year=2025, week=2, espn_matchup_id=3, matchup_type="REGULAR", home_team_id=1, away_team_id=2, home_score=Decimal("20"), away_score=Decimal("40"), winner_team_id=2, is_completed=True),
        Matchup(season_year=2025, week=2, espn_matchup_id=4, matchup_type="REGULAR", home_team_id=3, away_team_id=4, home_score=Decimal("33"), away_score=Decimal("49"), winner_team_id=4, is_completed=True),
    ])
    session.add_all([
        # Week 1 (all 4 teams have 3 starters; 10/12 projected = 83.3% >= 80%)
        WeeklyLineup(season_year=2025, week=1, team_id=1, player_id=10, slot_position="QB", is_starter=True, actual_points=Decimal("20"), projected_points=Decimal("19")),
        WeeklyLineup(season_year=2025, week=1, team_id=1, player_id=11, slot_position="WR", is_starter=True, actual_points=Decimal("12"), projected_points=Decimal("12")),
        WeeklyLineup(season_year=2025, week=1, team_id=1, player_id=-16001, slot_position="D/ST", is_starter=True, actual_points=Decimal("0"), projected_points=Decimal("0")),
        WeeklyLineup(season_year=2025, week=1, team_id=2, player_id=12, slot_position="QB", is_starter=True, actual_points=Decimal("22"), projected_points=Decimal("20")),
        WeeklyLineup(season_year=2025, week=1, team_id=2, player_id=13, slot_position="WR", is_starter=True, actual_points=Decimal("0"), projected_points=Decimal("0"), weekly_stats={"has_game_started": True, "injured": False}),
        WeeklyLineup(season_year=2025, week=1, team_id=2, player_id=-16002, slot_position="D/ST", is_starter=True, actual_points=Decimal("8"), projected_points=Decimal("7")),
        WeeklyLineup(season_year=2025, week=1, team_id=3, player_id=14, slot_position="QB", is_starter=True, actual_points=Decimal("18"), projected_points=Decimal("18")),
        WeeklyLineup(season_year=2025, week=1, team_id=3, player_id=15, slot_position="WR", is_starter=True, actual_points=Decimal("15"), projected_points=Decimal("14")),
        WeeklyLineup(season_year=2025, week=1, team_id=3, player_id=-16003, slot_position="D/ST", is_starter=True, actual_points=Decimal("6"), projected_points=Decimal("7")),
        WeeklyLineup(season_year=2025, week=1, team_id=4, player_id=16, slot_position="QB", is_starter=True, actual_points=Decimal("24"), projected_points=Decimal("21")),
        WeeklyLineup(season_year=2025, week=1, team_id=4, player_id=17, slot_position="WR", is_starter=True, actual_points=Decimal("16"), projected_points=Decimal("13")),
        WeeklyLineup(season_year=2025, week=1, team_id=4, player_id=-16004, slot_position="D/ST", is_starter=True, actual_points=Decimal("9"), projected_points=Decimal("7")),
        # Week 2 (0% projected, Teams 1 & 3 only have 2/3 starters -> 50% < 75% complete -> skip EMPTY_SLOT!)
        WeeklyLineup(season_year=2025, week=2, team_id=1, player_id=10, slot_position="QB", is_starter=True, actual_points=Decimal("20"), projected_points=Decimal("0")),
        WeeklyLineup(season_year=2025, week=2, team_id=1, player_id=11, slot_position="WR", is_starter=True, actual_points=Decimal("0"), projected_points=Decimal("0"), weekly_stats={"injury_status": "OUT"}),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=12, slot_position="QB", is_starter=True, actual_points=Decimal("22"), projected_points=Decimal("0")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=13, slot_position="WR", is_starter=True, actual_points=Decimal("10"), projected_points=Decimal("0")),
        WeeklyLineup(season_year=2025, week=2, team_id=2, player_id=-16002, slot_position="D/ST", is_starter=True, actual_points=Decimal("8"), projected_points=Decimal("0")),
        WeeklyLineup(season_year=2025, week=2, team_id=3, player_id=14, slot_position="QB", is_starter=True, actual_points=Decimal("18"), projected_points=Decimal("0")),
        WeeklyLineup(season_year=2025, week=2, team_id=3, player_id=15, slot_position="WR", is_starter=True, actual_points=Decimal("15"), projected_points=Decimal("0")),
        WeeklyLineup(season_year=2025, week=2, team_id=4, player_id=16, slot_position="QB", is_starter=True, actual_points=Decimal("24"), projected_points=Decimal("0")),
        WeeklyLineup(season_year=2025, week=2, team_id=4, player_id=17, slot_position="WR", is_starter=True, actual_points=Decimal("16"), projected_points=Decimal("0")),
        WeeklyLineup(season_year=2025, week=2, team_id=4, player_id=-16004, slot_position="D/ST", is_starter=True, actual_points=Decimal("9"), projected_points=Decimal("0")),
    ])
    session.commit()

    acc = compute_season_accolades(session, 2025)
    assert acc is not None
    assert acc["taco_award"] is None  # ZERO false positives across all 4 historical failure modes!


def test_corrupt_weekly_lineups_mismatch_excluded_from_worst_week_and_taco() -> None:
    """Regression (#119 Gibbs & Tonic 24.6 vs 128.18 bug):
    1. When weekly_lineups starters sum to 24.6 while official matchup score is 128.18,
       BOTH Worst Manager Week AND Taco Award MUST skip that corrupt team-week!
    2. `deep_parsers.upsert_weekly_lineups_from_payload` MUST NOT stamp an end-of-season
       `teams[].roster` (scoringPeriodId=17) onto an earlier week (weeks=[8])!
    """
    from backend.jobs.deep_parsers import upsert_weekly_lineups_from_payload

    session, _ = _make_session()
    season = Season(
        season_year=2025, league_id="999", league_name="Integrity League",
        is_active=False, is_completed=True, regular_season_weeks=14,
        current_week=17, playoff_team_count=4, faab_budget=100,
        roster_slots={"QB": 1, "RB": 1, "WR": 1},
    )
    session.add(season)
    session.add_all([
        Manager(id=1, espn_member_id="{M1}", display_name="Gibbs", is_active=True),
        Manager(id=2, espn_member_id="{M2}", display_name="Mike", is_active=True),
    ])
    t1 = Team(id=1, season_year=2025, espn_team_id=1, team_name="Gibbs and Tonic", manager_id=1, points_for=Decimal("1500.00"))
    t2 = Team(id=2, season_year=2025, espn_team_id=2, team_name="Mike's Misfits", manager_id=2, points_for=Decimal("1400.00"))
    session.add_all([t1, t2])
    session.add_all([
        Player(espn_player_id=701, full_name="QB Starter", default_position="QB", pro_team="BUF"),
        Player(espn_player_id=702, full_name="RB Zeroed", default_position="RB", pro_team="DET"),
        Player(espn_player_id=703, full_name="WR Zeroed", default_position="WR", pro_team="CIN"),
        Player(espn_player_id=704, full_name="Bench Boom", default_position="RB", pro_team="SF"),
    ])
    session.flush()

    # Official matchup: Gibbs and Tonic WON 128.18 - 114.26!
    session.add(
        Matchup(
            season_year=2025, week=8, espn_matchup_id=88, matchup_type="REGULAR",
            home_team_id=1, away_team_id=2,
            home_score=Decimal("128.18"), away_score=Decimal("114.26"),
            winner_team_id=1, is_completed=True,
        )
    )
    # Corrupt weekly_lineups: starters only sum to 24.60 (while bench has 50.0 -> fake Worst Week & fake Taco!)
    session.add_all([
        WeeklyLineup(season_year=2025, week=8, team_id=1, player_id=701, slot_position="QB", is_starter=True, actual_points=Decimal("24.60"), projected_points=Decimal("20.00")),
        WeeklyLineup(season_year=2025, week=8, team_id=1, player_id=702, slot_position="RB", is_starter=True, actual_points=Decimal("0.00"), projected_points=Decimal("0.00"), weekly_stats={"injury_status": "OUT"}),
        WeeklyLineup(season_year=2025, week=8, team_id=1, player_id=703, slot_position="WR", is_starter=True, actual_points=Decimal("0.00"), projected_points=Decimal("0.00")),
        WeeklyLineup(season_year=2025, week=8, team_id=1, player_id=704, slot_position="BE", is_starter=False, actual_points=Decimal("50.00"), projected_points=Decimal("15.00")),
    ])
    session.commit()

    acc = compute_season_accolades(session, 2025)
    assert acc is not None
    assert acc["worst_manager_week"] is None  # Corrupt 24.6 vs 128.18 week MUST be rejected!
    assert acc["taco_award"] is None  # Corrupt 24.6 vs 128.18 week MUST be rejected!

    # Also verify deep_parsers refuses to stamp scoringPeriodId=17 teams[].roster into weeks=[9]
    stale_history_payload = {
        "scoringPeriodId": 17,
        "schedule": [],
        "teams": [
            {
                "id": 1,
                "roster": {
                    "entries": [
                        {
                            "playerId": 701,
                            "lineupSlotId": 0,
                            "playerPoolEntry": {"appliedStatTotal": 300.0, "player": {"id": 701, "fullName": "QB Starter", "defaultPositionId": 1}},
                        }
                    ]
                },
            }
        ],
    }
    written = upsert_weekly_lineups_from_payload(
        session, season, stale_history_payload, {1: t1, 2: t2}, weeks=[9]
    )
    assert written == []


def test_best_loser_and_regular_season_luckiest_unluckiest_teams() -> None:
    """Verifies Best Loser (high-loss ledger + tie-breaks + receipts) and Regular-Season
    Luckiest / Unluckiest Team (Actual vs Weekly Median, excluding playoffs).
    """
    session, _ = _make_session()
    season = Season(
        season_year=2025, league_id="999", league_name="Luck & Loser League",
        is_active=False, is_completed=True, regular_season_weeks=3,
        current_week=4, playoff_team_count=2, faab_budget=100,
    )
    session.add(season)
    session.add_all([
        Manager(id=i, espn_member_id=f"{{M{i}}}", display_name=f"Mgr {i}", is_active=True)
        for i in range(1, 5)
    ])
    session.add_all([
        Team(id=1, season_year=2025, espn_team_id=1, team_name="Lucky Clovers", manager_id=1, wins=3, losses=0, points_for=Decimal("305.00"), final_standing=1),
        Team(id=2, season_year=2025, espn_team_id=2, team_name="Cursed Clouds", manager_id=2, wins=0, losses=3, points_for=Decimal("385.00"), final_standing=4),
        Team(id=3, season_year=2025, espn_team_id=3, team_name="Steady Eddie", manager_id=3, wins=2, losses=1, points_for=Decimal("360.00"), final_standing=2),
        Team(id=4, season_year=2025, espn_team_id=4, team_name="Mid Pack", manager_id=4, wins=1, losses=2, points_for=Decimal("320.00"), final_standing=3),
    ])
    session.flush()

    # Regular Season Weeks 1-3:
    # Wk 1 scores: T1=95 (beats T4=80), T3=140 (beats T2=130) -> median = (95+130)/2 = 112.5
    #   T1: WIN actual, LOSS median (LUCKY WIN!) | T2: LOSS actual, WIN median (UNLUCKY LOSS!)
    # Wk 2 scores: T1=100 (beats T4=90), T3=135 (beats T2=125) -> median = (100+125)/2 = 112.5
    #   T1: WIN actual, LOSS median (LUCKY WIN!) | T2: LOSS actual, WIN median (UNLUCKY LOSS!)
    # Wk 3 scores: T1=110 (beats T3=85), T4=150 (beats T2=130) -> median = (110+130)/2 = 120.0
    #   T1: WIN actual, LOSS median (LUCKY WIN!) | T2: LOSS actual, WIN median (UNLUCKY LOSS!)
    # Plus Wk 4 Playoff WINNERS_BRACKET (MUST be excluded from regular-season luck!)
    session.add_all([
        Matchup(season_year=2025, week=1, espn_matchup_id=1, matchup_type="REGULAR", home_team_id=1, away_team_id=4, home_score=Decimal("95"), away_score=Decimal("80"), winner_team_id=1, is_completed=True),
        Matchup(season_year=2025, week=1, espn_matchup_id=2, matchup_type="REGULAR", home_team_id=3, away_team_id=2, home_score=Decimal("140"), away_score=Decimal("130"), winner_team_id=3, is_completed=True),
        Matchup(season_year=2025, week=2, espn_matchup_id=3, matchup_type="REGULAR", home_team_id=1, away_team_id=4, home_score=Decimal("100"), away_score=Decimal("90"), winner_team_id=1, is_completed=True),
        Matchup(season_year=2025, week=2, espn_matchup_id=4, matchup_type="REGULAR", home_team_id=3, away_team_id=2, home_score=Decimal("135"), away_score=Decimal("125"), winner_team_id=3, is_completed=True),
        Matchup(season_year=2025, week=3, espn_matchup_id=5, matchup_type="REGULAR", home_team_id=1, away_team_id=3, home_score=Decimal("110"), away_score=Decimal("85"), winner_team_id=1, is_completed=True),
        Matchup(season_year=2025, week=3, espn_matchup_id=6, matchup_type="REGULAR", home_team_id=4, away_team_id=2, home_score=Decimal("150"), away_score=Decimal("130"), winner_team_id=4, is_completed=True),
        Matchup(season_year=2025, week=4, espn_matchup_id=7, matchup_type="WINNERS_BRACKET", home_team_id=1, away_team_id=3, home_score=Decimal("60"), away_score=Decimal("160"), winner_team_id=3, is_completed=True),
    ])

    # Earnings ledger: Cursed Clouds (T2) wins 2 WEEKLY_HIGH_SCORE_LOSS bounties; Steady Eddie wins 1
    session.add_all([
        EarningsLedger(manager_id=2, team_id=2, season_year=2025, week=1, entry_type="WEEKLY_HIGH_SCORE_LOSS", amount=Decimal("10.00"), description="Wk 1 High Loss (130.0 pts)"),
        EarningsLedger(manager_id=2, team_id=2, season_year=2025, week=2, entry_type="WEEKLY_HIGH_SCORE_LOSS", amount=Decimal("10.00"), description="Wk 2 High Loss (125.0 pts)"),
        EarningsLedger(manager_id=3, team_id=3, season_year=2025, week=3, entry_type="WEEKLY_HIGH_SCORE_LOSS", amount=Decimal("10.00"), description="Wk 3 High Loss (85.0 pts)"),
    ])
    session.commit()

    acc = compute_season_accolades(session, 2025)
    assert acc is not None

    # Best Loser -> Cursed Clouds (2 high losses, $20 cash, avg 127.5 pts, highest Wk 1 = 130.0)
    bl = acc["best_loser"]
    assert bl is not None
    assert bl["team_name"] == "Cursed Clouds"
    assert bl["high_loss_count"] == 2
    assert bl["total_cash_won"] == 20.0
    assert bl["avg_loss_points"] == 127.5
    assert bl["highest_loss_week"] == 1
    assert bl["highest_loss_points"] == 130.0
    assert len(bl["receipts"]) == 2
    assert bl["receipts"][0]["opponent_team_name"] == "Steady Eddie"
    assert bl["receipts"][0]["opponent_points"] == 140.0
    assert bl["receipts"][0]["loss_margin"] == 10.0
    assert [e["team_name"] for e in bl["leaderboard"][:2]] == ["Cursed Clouds", "Steady Eddie"]
    assert len(bl["leaderboard"]) == 4

    # Luckiest Team -> Lucky Clovers (3-0 actual vs 0-3 median -> +3.0 wins, 3 lucky wins, excludes Wk 4 playoff!)
    lucky = acc["luckiest_team"]
    assert lucky is not None
    assert lucky["team_name"] == "Lucky Clovers"
    assert lucky["actual_wins"] == 3 and lucky["actual_losses"] == 0
    assert lucky["median_wins"] == 0 and lucky["median_losses"] == 3
    assert lucky["luck_wins_delta"] == 3.0
    assert lucky["lucky_wins"] == 3
    assert lucky["unlucky_losses"] == 0
    assert len(lucky["weekly_breakdown"]) == 3  # Playoff Wk 4 excluded!
    assert all(w["is_lucky_win"] for w in lucky["weekly_breakdown"])

    # Unluckiest Team -> Cursed Clouds (0-3 actual vs 3-0 median -> -3.0 wins, 3 unlucky losses)
    unlucky = acc["unluckiest_team"]
    assert unlucky is not None
    assert unlucky["team_name"] == "Cursed Clouds"
    assert unlucky["actual_wins"] == 0 and unlucky["actual_losses"] == 3
    assert unlucky["median_wins"] == 3 and unlucky["median_losses"] == 0
    assert unlucky["luck_wins_delta"] == -3.0
    assert unlucky["unlucky_losses"] == 3
    assert all(w["is_unlucky_loss"] for w in unlucky["weekly_breakdown"])
    assert unlucky["leaderboard"][0]["team_name"] == "Lucky Clovers"
    assert unlucky["leaderboard"][-1]["team_name"] == "Cursed Clouds"
    assert len(unlucky["leaderboard"]) == 4
