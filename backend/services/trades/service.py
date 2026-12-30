"""backend/services/trades/service.py - Read-Only Trade Queries, Alliances & Trader ROI.

Shared read-only DB prefetching and aggregation for:
  - `get_trades_trends(session, season_filter)` (Trades, TopTradePartners, ActiveTraders ROI)
  - `get_deleted_trades(session)` (Commissioner deleted trades archive)

Invariants:
  - Strictly read-only on GET (zero DB writes/commits).
  - Eager-loads `TransactionItem.traded_pick` to prevent N+1 queries.
  - Pre-fetches cross-season trades, draft picks, matchups (including multi-week
    `points_by_scoring_period`), and lineups for any future pick seasons so
    `?season=YYYY` and All-Time always agree 100%.
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload, load_only

from backend.models.draft import DraftPick, DraftSettings
from backend.models.lineup import WeeklyLineup
from backend.models.manager import Manager
from backend.models.matchup import Matchup
from backend.models.player import Player
from backend.models.season import Season
from backend.models.team import Team
from backend.models.trade import Trade, TradeOverride
from backend.models.transaction import Transaction, TransactionItem
from backend.services.trades.evaluator import TradeEvalContext, _utc_dt, evaluate_trade
from backend.services.trades.rankings import is_pick_player_id
from backend.services.trades.scoring import compute_portfolio_grade

PLAYOFF_MONEY_MATCHUP_TYPES = ("WINNERS_BRACKET", "WINNERS_CONSOLATION_LADDER")


def _extract_matchup_scoring_periods(matchup: Matchup) -> set[int]:
    """Extract all weekly scoring periods covered by a matchup (supporting 2-week playoff rounds)."""
    periods: set[int] = set()
    if matchup.week is not None and matchup.week > 0:
        periods.add(int(matchup.week))
    pbsp = matchup.points_by_scoring_period
    if isinstance(pbsp, dict):
        for key, val in pbsp.items():
            try:
                p_int = int(key)
                if p_int > 0:
                    periods.add(p_int)
            except (TypeError, ValueError):
                if isinstance(val, dict):
                    for sub_key in val:
                        try:
                            sp_int = int(sub_key)
                            if sp_int > 0:
                                periods.add(sp_int)
                        except (TypeError, ValueError):
                            continue
    return periods


def _load_executed_trades_readonly(
    session: Session, season_filter: int | None
) -> list[Trade]:
    """Load executed Trade rows plus in-memory synthesis for any orphan executed trade Transactions.

    Never writes or commits to the database during read-only GET requests.
    """
    trades_query = session.query(Trade).filter(Trade.status == "EXECUTED")
    if season_filter is not None:
        trades_query = trades_query.filter(Trade.season_year == season_filter)
    existing_trades = trades_query.all()

    # Check if any executed TRADE transactions lack a Trade row (read-only synthesis)
    tx_query = (
        session.query(Transaction)
        .options(joinedload(Transaction.items))
        .filter(
            Transaction.transaction_type == "TRADE",
            Transaction.status == "EXECUTED",
        )
    )
    if season_filter is not None:
        tx_query = tx_query.filter(Transaction.season_year == season_filter)
    executed_txs = tx_query.all()

    if not executed_txs:
        return existing_trades

    existing_ids = {t.espn_transaction_id for t in existing_trades}
    superseded_ids = {
        str(tx.related_espn_transaction_id)
        for tx in executed_txs
        if tx.related_espn_transaction_id and tx.espn_transaction_id in existing_ids
    }

    deleted_ids: set[str] = set()
    try:
        ovr_query = session.query(TradeOverride.espn_transaction_id).filter(
            TradeOverride.is_deleted.is_(True)
        )
        if season_filter is not None:
            ovr_query = ovr_query.filter(TradeOverride.season_year == season_filter)
        deleted_ids = {row[0] for row in ovr_query.all()}
    except Exception:
        deleted_ids = set()

    result = list(existing_trades)
    synthetic_id = -1
    for tx in executed_txs:
        if tx.espn_transaction_id in deleted_ids or (
            tx.related_espn_transaction_id and tx.related_espn_transaction_id in deleted_ids
        ):
            continue
        if (
            tx.espn_transaction_id in existing_ids
            or tx.espn_transaction_id in superseded_ids
            or (
                tx.related_espn_transaction_id
                and tx.related_espn_transaction_id in existing_ids
            )
        ):
            continue

        from_tids = {it.from_team_id for it in tx.items if it.from_team_id}
        to_tids = {it.to_team_id for it in tx.items if it.to_team_id}
        all_tids = sorted(from_tids | to_tids)
        if len(all_tids) >= 2:
            prop_id = all_tids[0]
            acc_id = all_tids[1]
            if tx.team_id and tx.team_id in all_tids:
                prop_id = tx.team_id
                acc_id = next(tid for tid in all_tids if tid != prop_id)
            result.append(
                Trade(
                    id=synthetic_id,
                    season_year=tx.season_year,
                    week=tx.week if tx.week is not None else 1,
                    espn_transaction_id=tx.espn_transaction_id,
                    proposing_team_id=prop_id,
                    accepting_team_id=acc_id,
                    status="EXECUTED",
                    proposed_at=tx.proposed_at or tx.executed_at,
                    executed_at=tx.executed_at,
                    faab_from_proposer=0,
                    faab_from_accepter=0,
                    trade_summary={},
                )
            )
            synthetic_id -= 1
            existing_ids.add(tx.espn_transaction_id)

    return result


def _detect_referenced_pick_years(
    trade_items: list[TransactionItem], player_map: dict[int, Player]
) -> set[int]:
    """Identify any future draft years referenced by traded picks so their data is pre-fetched."""
    years: set[int] = set()
    for item in trade_items:
        try:
            tp = getattr(item, "traded_pick", None)
            if tp is not None and getattr(tp, "draft_year", None):
                years.add(int(tp.draft_year))
                continue
        except Exception:
            pass
        if is_pick_player_id(item.player_id):
            p = player_map.get(item.player_id)
            if p and p.full_name:
                m = re.search(r"\b(20\d\d)\b", p.full_name)
                if m:
                    years.add(int(m.group(1)))
    return years


def _resolve_trade_items(
    trade: Trade,
    tx: Transaction | None,
    items_by_tx_id: dict[int, list[TransactionItem]],
    transactions: list[Transaction],
) -> list[TransactionItem]:
    items = items_by_tx_id.get(tx.id, []) if tx else []
    if items:
        return items
    for cand_tx in transactions:
        if cand_tx.related_espn_transaction_id == trade.espn_transaction_id:
            cand_items = items_by_tx_id.get(cand_tx.id, [])
            if cand_items:
                return cand_items
    return []


def _dedupe_trades(
    trades_raw: list[Trade],
    tx_by_espn_id: dict[str, Transaction],
    items_by_tx_id: dict[int, list[TransactionItem]],
    transactions: list[Transaction],
) -> list[Trade]:
    """Deduplicate duplicate ESPN trade rows while preserving legitimate boomerang/reverse swaps.

    Signature includes `(season_year, week, teams, directed_moves)` so a Wk 3 `A->B`
    swap and a Wk 7 `B->A` reverse swap of the same players are both preserved.
    """
    trades_sorted = sorted(
        trades_raw,
        key=lambda t: len(
            _resolve_trade_items(
                t, tx_by_espn_id.get(t.espn_transaction_id), items_by_tx_id, transactions
            )
        ),
        reverse=True,
    )
    seen_signatures: set[
        tuple[int, int | None, frozenset[int], frozenset[tuple[int | None, int | None, int]]]
    ] = set()
    trades: list[Trade] = []
    for t in trades_sorted:
        t_tx = tx_by_espn_id.get(t.espn_transaction_id)
        t_items = _resolve_trade_items(t, t_tx, items_by_tx_id, transactions)
        directed_moves = frozenset(
            (it.from_team_id, it.to_team_id, it.player_id)
            for it in t_items
            if it.player_id is not None
        )
        if directed_moves:
            sig = (
                t.season_year,
                t.week,
                frozenset([t.proposing_team_id, t.accepting_team_id]),
                directed_moves,
            )
            if sig in seen_signatures:
                continue
            seen_signatures.add(sig)
        elif (t.faab_from_proposer or 0) == 0 and (t.faab_from_accepter or 0) == 0:
            continue
        trades.append(t)

    trades.sort(key=lambda t: (_utc_dt(t.executed_at), t.id or 0), reverse=True)
    return trades


def _fetch_tx_and_items(
    session: Session, trade_tx_ids: list[str]
) -> tuple[list[Transaction], dict[str, Transaction], dict[int, list[TransactionItem]]]:
    """Fetch trade Transactions and eager-loaded TransactionItems (with TradedDraftPick)."""
    if not trade_tx_ids:
        return [], {}, defaultdict(list)

    transactions = (
        session.query(Transaction)
        .filter(
            or_(
                Transaction.espn_transaction_id.in_(trade_tx_ids),
                Transaction.related_espn_transaction_id.in_(trade_tx_ids),
            )
        )
        .all()
    )
    tx_by_espn_id = {tx.espn_transaction_id: tx for tx in transactions}
    for tx in transactions:
        if tx.related_espn_transaction_id and tx.related_espn_transaction_id not in tx_by_espn_id:
            tx_by_espn_id[tx.related_espn_transaction_id] = tx

    tx_pks = [tx.id for tx in transactions]
    trade_items = (
        session.query(TransactionItem)
        .options(joinedload(TransactionItem.traded_pick))
        .filter(
            TransactionItem.transaction_id.in_(tx_pks),
            TransactionItem.item_type == "TRADE",
        )
        .all()
        if tx_pks
        else []
    )
    items_by_tx_id: dict[int, list[TransactionItem]] = defaultdict(list)
    for item in trade_items:
        items_by_tx_id[item.transaction_id].append(item)

    return transactions, tx_by_espn_id, items_by_tx_id


def _build_eval_bundle(
    session: Session,
    trades_raw: list[Trade],
    season_filter: int | None,
) -> tuple[
    TradeEvalContext,
    list[Trade],
    dict[str, Transaction],
    dict[int, list[TransactionItem]],
    list[Transaction],
    dict[int, Team],
    dict[int, bool],
]:
    """Shared read-only prefetch loader used by both `get_trades_trends` and `get_deleted_trades`."""
    seasons = session.query(Season).all()
    season_map = {s.season_year: s for s in seasons}

    teams = session.query(Team).order_by(Team.season_year.desc(), Team.id.desc()).all()
    team_map = {t.id: t for t in teams}
    teams_by_year: dict[int, list[Team]] = defaultdict(list)
    latest_team_by_mgr: dict[int, Team] = {}
    for t in teams:
        teams_by_year[t.season_year].append(t)
        if t.manager_id not in latest_team_by_mgr:
            latest_team_by_mgr[t.manager_id] = t

    league_size_by_year = {yr: len(t_list) for yr, t_list in teams_by_year.items()}

    active_season = next((s for s in seasons if s.is_active), None)
    active_mgr_ids: set[int] = set()
    if active_season:
        active_mgr_ids = {
            t.manager_id
            for t in teams_by_year.get(active_season.season_year, [])
            if t.manager_id
        } | {
            t.co_manager_id
            for t in teams_by_year.get(active_season.season_year, [])
            if t.co_manager_id
        }

    managers = session.query(Manager).all()
    mgr_map = {m.id: m.display_name for m in managers}
    mgr_avatar_map = {m.id: m.avatar_url for m in managers}
    mgr_active_map = {
        m.id: bool(m.is_active and (not active_season or m.id in active_mgr_ids))
        for m in managers
    }

    trade_tx_ids = [t.espn_transaction_id for t in trades_raw]
    transactions, tx_by_espn_id, items_by_tx_id = _fetch_tx_and_items(session, trade_tx_ids)

    players_all = session.query(Player).all()
    player_map = {p.espn_player_id: p for p in players_all}

    all_fetched_items = [it for lst in items_by_tx_id.values() for it in lst]
    extra_pick_years = _detect_referenced_pick_years(all_fetched_items, player_map)

    target_seasons: set[int] | None = None
    if season_filter is not None:
        target_seasons = {season_filter} | extra_pick_years

    # Deduplicate primary trades first
    deduped_trades = _dedupe_trades(trades_raw, tx_by_espn_id, items_by_tx_id, transactions)

    # Also fetch executed trades in any extra future pick seasons so future drafted
    # rookies flipped in their rookie season evaluate identically on `?season=YYYY` and All-Time!
    chain_trades_deduped = list(deduped_trades)
    chain_tx_by_espn = dict(tx_by_espn_id)
    chain_items_by_tx = dict(items_by_tx_id)
    chain_transactions = list(transactions)

    if season_filter is not None and extra_pick_years - {season_filter}:
        extra_years = extra_pick_years - {season_filter}
        extra_trades_raw = (
            session.query(Trade)
            .filter(Trade.status == "EXECUTED", Trade.season_year.in_(extra_years))
            .all()
        )
        if extra_trades_raw:
            ex_txs, ex_tx_map, ex_items_map = _fetch_tx_and_items(
                session, [t.espn_transaction_id for t in extra_trades_raw]
            )
            ex_deduped = _dedupe_trades(extra_trades_raw, ex_tx_map, ex_items_map, ex_txs)
            chain_trades_deduped.extend(ex_deduped)
            chain_tx_by_espn.update(ex_tx_map)
            chain_items_by_tx.update(ex_items_map)
            chain_transactions.extend(ex_txs)

    # Draft picks & draft settings
    dp_query = session.query(DraftPick)
    ds_query = session.query(DraftSettings)
    if target_seasons is not None:
        dp_query = dp_query.filter(DraftPick.season_year.in_(target_seasons))
        ds_query = ds_query.filter(DraftSettings.season_year.in_(target_seasons))
    draft_pick_map = {(dp.season_year, dp.overall_pick): dp for dp in dp_query.all()}
    draft_settings_map = {ds.season_year: ds for ds in ds_query.all()}

    # Playoff money games lookup (WINNERS_BRACKET & WINNERS_CONSOLATION_LADDER, non-bye,
    # covering all scoring periods in multi-week playoff matchups!)
    matchup_query = session.query(Matchup).options(
        load_only(
            Matchup.season_year,
            Matchup.week,
            Matchup.matchup_type,
            Matchup.home_team_id,
            Matchup.away_team_id,
            Matchup.points_by_scoring_period,
        )
    )
    if target_seasons is not None:
        matchup_query = matchup_query.filter(Matchup.season_year.in_(target_seasons))
    playoff_money_weeks: set[tuple[int, int, int]] = set()
    seasons_with_matchups: set[int] = set()
    for m in matchup_query.all():
        seasons_with_matchups.add(m.season_year)
        if m.matchup_type in PLAYOFF_MONEY_MATCHUP_TYPES and m.away_team_id is not None:
            for wk in _extract_matchup_scoring_periods(m):
                playoff_money_weeks.add((m.season_year, wk, m.home_team_id))
                playoff_money_weeks.add((m.season_year, wk, m.away_team_id))

    # Weekly lineups with projected columns & strict scored weeks (`any(actual != 0.0)`)
    lineup_query = session.query(WeeklyLineup).options(
        load_only(
            WeeklyLineup.id,
            WeeklyLineup.season_year,
            WeeklyLineup.week,
            WeeklyLineup.team_id,
            WeeklyLineup.player_id,
            WeeklyLineup.slot_position,
            WeeklyLineup.is_starter,
            WeeklyLineup.actual_points,
            WeeklyLineup.projected_points,
            WeeklyLineup.weekly_stats,
        )
    )
    if target_seasons is not None:
        lineup_query = lineup_query.filter(WeeklyLineup.season_year.in_(target_seasons))
    all_lineups = lineup_query.all()

    scored_weeks: set[tuple[int, int]] = set()
    all_player_lineups_by_pid: dict[int, list[WeeklyLineup]] = defaultdict(list)
    for wl in all_lineups:
        all_player_lineups_by_pid[wl.player_id].append(wl)
        if float(wl.actual_points or 0.0) != 0.0:
            scored_weeks.add((wl.season_year, wl.week))

    player_lineups: dict[tuple[int, int], list[WeeklyLineup]] = defaultdict(list)
    for wl in all_lineups:
        if (wl.season_year, wl.week) in scored_weeks:
            player_lineups[(wl.season_year, wl.player_id)].append(wl)

    # Build deduplicated all_season_trades for flip-chain tracing across target_seasons
    all_season_trades: list[tuple[Trade, list[TransactionItem]]] = []
    for tr in chain_trades_deduped:
        tr_tx = chain_tx_by_espn.get(tr.espn_transaction_id)
        tr_items = _resolve_trade_items(tr, tr_tx, chain_items_by_tx, chain_transactions)
        all_season_trades.append((tr, tr_items))

    ctx = TradeEvalContext(
        team_map=team_map,
        mgr_map=mgr_map,
        mgr_avatar_map=mgr_avatar_map,
        scored_weeks=scored_weeks,
        player_lineups=player_lineups,
        player_map=player_map,
        draft_pick_map=draft_pick_map,
        draft_settings_map=draft_settings_map,
        playoff_money_weeks=playoff_money_weeks,
        seasons_with_matchups=seasons_with_matchups,
        league_size_by_year=league_size_by_year,
        season_map=season_map,
        all_season_trades=all_season_trades,
        all_player_lineups_by_pid=all_player_lineups_by_pid,
    )

    return (
        ctx,
        deduped_trades,
        tx_by_espn_id,
        items_by_tx_id,
        transactions,
        latest_team_by_mgr,
        mgr_active_map,
    )


def get_trades_trends(
    session: Session, season_filter: int | None = None
) -> dict[str, Any]:
    """Return evaluated trades, partner alliances, and whole-body-of-work Trader ROI."""
    seasons = session.query(Season).all()
    season_map = {s.season_year: s for s in seasons}
    if season_filter is not None and season_filter in season_map:
        has_transaction_data = bool(season_map[season_filter].has_transaction_data)
    else:
        has_transaction_data = (
            any(s.has_transaction_data for s in seasons) if seasons else True
        )

    trades_raw = _load_executed_trades_readonly(session, season_filter)

    (
        ctx,
        trades,
        tx_by_espn_id,
        items_by_tx_id,
        transactions,
        latest_team_by_mgr,
        mgr_active_map,
    ) = _build_eval_bundle(session, trades_raw, season_filter)

    # Executed waivers and free-agent adds per manager
    tx_waiver_query = session.query(
        Transaction.team_id, Transaction.transaction_type, func.count(Transaction.id)
    ).filter(
        Transaction.status == "EXECUTED",
        Transaction.transaction_type.in_(["WAIVER", "FREE_AGENT"]),
    )
    if season_filter is not None:
        tx_waiver_query = tx_waiver_query.filter(Transaction.season_year == season_filter)

    mgr_waivers: dict[int, int] = defaultdict(int)
    mgr_fa_adds: dict[int, int] = defaultdict(int)
    for tid, txtype, cnt in tx_waiver_query.group_by(
        Transaction.team_id, Transaction.transaction_type
    ).all():
        if tid is not None and tid in ctx.team_map:
            mid = ctx.team_map[tid].manager_id
            if txtype == "WAIVER":
                mgr_waivers[mid] += cnt
            elif txtype == "FREE_AGENT":
                mgr_fa_adds[mid] += cnt

    def _mgr_team_name(mid: int) -> str:
        if mid in latest_team_by_mgr:
            return latest_team_by_mgr[mid].team_name
        return ctx.mgr_map.get(mid, "")

    def _mgr_avatar(mid: int) -> str | None:
        if mid in latest_team_by_mgr and latest_team_by_mgr[mid].logo_url:
            return latest_team_by_mgr[mid].logo_url
        return ctx.mgr_avatar_map.get(mid)

    partner_stats: dict[tuple[int, int], dict[str, Any]] = defaultdict(
        lambda: {
            "trade_count": 0,
            "total_assets_exchanged": 0,
            "total_trade_score_volume": 0.0,
            "net_score_mgr_a": 0.0,
            "net_starter_mgr_a": 0.0,
        }
    )

    trader_stats: dict[int, dict[str, Any]] = defaultdict(
        lambda: {
            "total_trades": 0,
            "graded_trades": 0,
            "trades_won": 0,
            "trades_lost": 0,
            "trades_tied": 0,
            "players_acquired": 0,
            "players_traded_away": 0,
            "picks_acquired": 0,
            "picks_traded_away": 0,
            "faab_net": 0,
            "net_starter_points_gained": 0.0,
            "net_ros_points_gained": 0.0,
            "net_trade_value": 0.0,
            "total_trade_volume": 0.0,
            "best_trade_id": None,
            "best_trade_margin": None,
            "worst_trade_id": None,
            "worst_trade_margin": None,
        }
    )

    trade_details: list[dict[str, Any]] = []
    for trade in trades:
        tx = tx_by_espn_id.get(trade.espn_transaction_id)
        items = _resolve_trade_items(trade, tx, items_by_tx_id, transactions)
        detail = evaluate_trade(trade, items, ctx)
        if not detail:
            continue

        trade_details.append(detail)
        side_a, side_b = detail["sides"][0], detail["sides"][1]
        is_pending = bool(detail["is_projected"])

        # Partner alliance accumulation
        mgr_prop = side_a["manager_id"]
        mgr_acc = side_b["manager_id"]
        mgr_a = min(mgr_prop, mgr_acc)
        mgr_b = max(mgr_prop, mgr_acc)
        p_stat = partner_stats[(mgr_a, mgr_b)]
        p_stat["trade_count"] += 1
        p_stat["total_assets_exchanged"] += len(side_a["assets_received"]) + len(
            side_b["assets_received"]
        )
        if not is_pending:
            p_stat["total_trade_score_volume"] += (
                abs(side_a["total_trade_score"]) + abs(side_b["total_trade_score"])
            )
            sc_a = side_a["total_trade_score"] if mgr_prop == mgr_a else side_b["total_trade_score"]
            sc_b = side_b["total_trade_score"] if mgr_prop == mgr_a else side_a["total_trade_score"]
            st_a = (
                side_a["total_starter_points_gained"]
                if mgr_prop == mgr_a
                else side_b["total_starter_points_gained"]
            )
            st_b = (
                side_b["total_starter_points_gained"]
                if mgr_prop == mgr_a
                else side_a["total_starter_points_gained"]
            )
            p_stat["net_score_mgr_a"] += sc_a - sc_b
            p_stat["net_starter_mgr_a"] += st_a - st_b

        # Whole-body-of-work Trader ROI accumulation for both managers
        winner_id = detail["winner_manager_id"]
        for my_side, opp_side in ((side_a, side_b), (side_b, side_a)):
            mid = my_side["manager_id"]
            t_stat = trader_stats[mid]
            t_stat["total_trades"] += 1
            t_stat["players_acquired"] += sum(
                1 for a in my_side["assets_received"] if a["asset_type"] == "PLAYER"
            )
            t_stat["players_traded_away"] += sum(
                1 for a in opp_side["assets_received"] if a["asset_type"] == "PLAYER"
            )
            t_stat["picks_acquired"] += sum(
                1 for a in my_side["assets_received"] if a["asset_type"] == "PICK"
            )
            t_stat["picks_traded_away"] += sum(
                1 for a in opp_side["assets_received"] if a["asset_type"] == "PICK"
            )
            t_stat["faab_net"] += my_side["faab_received"] - opp_side["faab_received"]

            if is_pending:
                continue

            t_stat["graded_trades"] += 1
            margin = round(my_side["total_trade_score"] - opp_side["total_trade_score"], 2)
            if winner_id == mid:
                t_stat["trades_won"] += 1
                if t_stat["best_trade_margin"] is None or margin > t_stat["best_trade_margin"]:
                    t_stat["best_trade_id"] = detail["trade_id"]
                    t_stat["best_trade_margin"] = margin
            elif winner_id is not None:
                t_stat["trades_lost"] += 1
                if t_stat["worst_trade_margin"] is None or margin < t_stat["worst_trade_margin"]:
                    t_stat["worst_trade_id"] = detail["trade_id"]
                    t_stat["worst_trade_margin"] = margin
            else:
                t_stat["trades_tied"] += 1

            t_stat["net_starter_points_gained"] += (
                my_side["total_starter_points_gained"] - opp_side["total_starter_points_gained"]
            )
            t_stat["net_ros_points_gained"] += (
                my_side["total_ros_points_gained"] - opp_side["total_ros_points_gained"]
            )
            t_stat["net_trade_value"] += margin
            t_stat["total_trade_volume"] += (
                abs(my_side["total_trade_score"]) + abs(opp_side["total_trade_score"])
            )

    # Serialize TopTradePartners
    top_partners: list[dict[str, Any]] = []
    for (mgr_a, mgr_b), p_stat in sorted(
        partner_stats.items(),
        key=lambda item: (-item[1]["trade_count"], -item[1]["total_trade_score_volume"]),
    ):
        net_score = p_stat["net_score_mgr_a"]
        if abs(net_score) < 1.0:
            net_winner: int | None = None
            net_diff = 0.0
        elif net_score > 0:
            net_winner = mgr_a
            net_diff = round(net_score, 2)
        else:
            net_winner = mgr_b
            net_diff = round(abs(net_score), 2)

        top_partners.append(
            {
                "manager_a_id": mgr_a,
                "manager_a_name": ctx.mgr_map.get(mgr_a, ""),
                "manager_a_team_name": _mgr_team_name(mgr_a),
                "manager_a_avatar_url": _mgr_avatar(mgr_a),
                "manager_b_id": mgr_b,
                "manager_b_name": ctx.mgr_map.get(mgr_b, ""),
                "manager_b_team_name": _mgr_team_name(mgr_b),
                "manager_b_avatar_url": _mgr_avatar(mgr_b),
                "trade_count": p_stat["trade_count"],
                "total_assets_exchanged": p_stat["total_assets_exchanged"],
                "total_trade_score_volume": round(p_stat["total_trade_score_volume"], 2),
                "net_winner_manager_id": net_winner,
                "net_score_differential": net_diff,
                "net_starter_points_differential": round(p_stat["net_starter_mgr_a"], 2),
            }
        )

    # Serialize ActiveTraders (Whole-Body-of-Work ROI)
    active_traders: list[dict[str, Any]] = []
    for mid, t_data in sorted(
        trader_stats.items(),
        key=lambda item: (
            item[1]["graded_trades"] == 0,
            -item[1]["net_trade_value"],
            -item[1]["total_trades"],
        ),
    ):
        graded = t_data["graded_trades"]
        win_rate = round(t_data["trades_won"] / graded, 3) if graded > 0 else 0.0
        net_val = round(t_data["net_trade_value"], 2)
        tot_vol = round(t_data["total_trade_volume"], 2)
        active_traders.append(
            {
                "manager_id": mid,
                "display_name": ctx.mgr_map.get(mid, ""),
                "team_name": _mgr_team_name(mid),
                "avatar_url": _mgr_avatar(mid),
                "is_active": mgr_active_map.get(mid, True),
                "total_trades": t_data["total_trades"],
                "graded_trades": graded,
                "trades_won": t_data["trades_won"],
                "trades_lost": t_data["trades_lost"],
                "trades_tied": t_data["trades_tied"],
                "win_rate": win_rate,
                "players_acquired": t_data["players_acquired"],
                "players_traded_away": t_data["players_traded_away"],
                "picks_acquired": t_data["picks_acquired"],
                "picks_traded_away": t_data["picks_traded_away"],
                "faab_net": t_data["faab_net"],
                "net_starter_points_gained": round(t_data["net_starter_points_gained"], 2),
                "net_ros_points_gained": round(t_data["net_ros_points_gained"], 2),
                "net_trade_value": net_val,
                "total_trade_volume": tot_vol,
                "overall_grade": compute_portfolio_grade(net_val, tot_vol, graded),
                "best_trade_id": t_data["best_trade_id"],
                "best_trade_margin": (
                    round(t_data["best_trade_margin"], 2)
                    if t_data["best_trade_margin"] is not None
                    else None
                ),
                "worst_trade_id": t_data["worst_trade_id"],
                "worst_trade_margin": (
                    round(t_data["worst_trade_margin"], 2)
                    if t_data["worst_trade_margin"] is not None
                    else None
                ),
                "executed_waivers": mgr_waivers[mid],
                "free_agent_adds": mgr_fa_adds[mid],
            }
        )

    return {
        "season_filter": season_filter,
        "has_transaction_data": has_transaction_data,
        "top_partners": top_partners,
        "active_traders": active_traders,
        "trades": trade_details,
    }


def get_deleted_trades(session: Session) -> list[dict[str, Any]]:
    """Return evaluated TradeDetail payloads for commissioner soft-deleted trades."""
    deleted_raw = (
        session.query(Trade)
        .filter(Trade.status == "DELETED")
        .order_by(Trade.executed_at.desc(), Trade.id.desc())
        .all()
    )
    if not deleted_raw:
        return []

    ctx, _, tx_by_espn_id, items_by_tx_id, transactions, _, _ = _build_eval_bundle(
        session, deleted_raw, season_filter=None
    )

    deleted_details: list[dict[str, Any]] = []
    for trade in deleted_raw:
        tx = tx_by_espn_id.get(trade.espn_transaction_id)
        items = _resolve_trade_items(trade, tx, items_by_tx_id, transactions)
        detail = evaluate_trade(trade, items, ctx)
        if detail:
            deleted_details.append(detail)
    return deleted_details
