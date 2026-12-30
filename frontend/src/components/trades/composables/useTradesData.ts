import { ref, computed, watch, onMounted } from 'vue';
import { useLeagueMeta } from '@/composables/useLeagueMeta';
import { fetchTradeTrends, fetchTransactionsSummary } from '@/api/client';
import type {
  TradesTrendsResponse,
  TradeDetail,
  TransactionsSummaryResponse,
  ActiveTrader,
  ManagerEfficiency,
} from '@/types/api';

export interface TeamFilterOption {
  manager_id: number;
  team_name: string;
  manager_name: string;
  logo_url: string | null;
  total_trades: number;
  executed_waivers: number;
  free_agent_adds: number;
  overall_grade: string | null;
}

export function useTradesData() {
  const { selectedSeason, availableSeasons, managers, setSelectedSeason } = useLeagueMeta();

  const loading = ref(false);
  const error = ref<string | null>(null);
  const tradeTrends = ref<TradesTrendsResponse | null>(null);
  const transactionsSummary = ref<TransactionsSummaryResponse | null>(null);

  const selectedTrade = ref<TradeDetail | null>(null);
  const drawerOpen = ref(false);

  const searchQuery = ref('');
  const selectedManagerFilter = ref<number | null>(null);

  const isAllTime = computed(() => selectedSeason.value === null);
  const scopeLabel = computed(() =>
    selectedSeason.value === null ? 'All-Time Career' : `Season ${selectedSeason.value}`
  );

  const lacksTransactionData = computed(() => {
    if (tradeTrends.value && !tradeTrends.value.has_transaction_data) return true;
    if (selectedSeason.value !== null) {
      const season = availableSeasons.value.find((s) => s.season_year === selectedSeason.value);
      if (season && !season.has_transaction_data) return true;
    }
    return false;
  });

  const latestSeasonWithTransactions = computed<number | null>(() => {
    const years = availableSeasons.value
      .filter((s) => s.has_transaction_data)
      .map((s) => s.season_year);
    return years.length ? Math.max(...years) : null;
  });

  async function loadData(silent = false): Promise<void> {
    if (!silent) loading.value = true;
    error.value = null;
    try {
      const [trendsData, txData] = await Promise.all([
        fetchTradeTrends(selectedSeason.value, silent),
        fetchTransactionsSummary(selectedSeason.value, silent).catch(() => null),
      ]);
      tradeTrends.value = trendsData;
      transactionsSummary.value = txData;

      if (selectedTrade.value && trendsData.trades) {
        const refreshed = trendsData.trades.find((t) => t.trade_id === selectedTrade.value?.trade_id);
        if (refreshed) selectedTrade.value = refreshed;
      }
    } catch (err: unknown) {
      if (!silent) {
        error.value = err instanceof Error ? err.message : 'Failed to load trade records';
      }
      console.error('Error fetching trade trends:', err);
    } finally {
      if (!silent) loading.value = false;
    }
  }

  watch(selectedSeason, () => {
    selectedManagerFilter.value = null;
    loadData();
  });

  onMounted(() => {
    loadData();
  });

  function openTrade(trade: TradeDetail): void {
    selectedTrade.value = trade;
    drawerOpen.value = true;
  }

  function openTradeById(tradeId: number | null | undefined): void {
    if (tradeId == null) return;
    const match = (tradeTrends.value?.trades ?? []).find((t) => t.trade_id === tradeId);
    if (match) openTrade(match);
  }

  const teamFilterOptions = computed<TeamFilterOption[]>(() => {
    const traderMap = new Map<number, ActiveTrader>();
    for (const tr of tradeTrends.value?.active_traders ?? []) {
      traderMap.set(tr.manager_id, tr);
    }

    const effMap = new Map<number, ManagerEfficiency>();
    for (const me of transactionsSummary.value?.manager_efficiency ?? []) {
      effMap.set(me.manager_id, me);
    }

    const managerIds = new Set<number>();
    if (transactionsSummary.value?.manager_efficiency?.length) {
      for (const me of transactionsSummary.value.manager_efficiency) managerIds.add(me.manager_id);
    } else {
      for (const tr of tradeTrends.value?.active_traders ?? []) managerIds.add(tr.manager_id);
      for (const m of managers.value) {
        if (selectedSeason.value === null || m.is_active) managerIds.add(m.id);
      }
    }

    const items: TeamFilterOption[] = [];
    for (const mid of managerIds) {
      const trader = traderMap.get(mid);
      const eff = effMap.get(mid);
      const metaMgr = managers.value.find((m) => m.id === mid);
      const grade = trader?.overall_grade ?? null;

      items.push({
        manager_id: mid,
        team_name: trader?.team_name || eff?.team_name || metaMgr?.display_name || `Franchise ${mid}`,
        manager_name: trader?.display_name || eff?.display_name || metaMgr?.display_name || '',
        logo_url: trader?.avatar_url || eff?.logo_url || metaMgr?.avatar_url || null,
        total_trades: trader?.total_trades ?? 0,
        executed_waivers: eff?.executed_waivers ?? trader?.executed_waivers ?? 0,
        free_agent_adds: eff?.free_agent_adds ?? trader?.free_agent_adds ?? 0,
        overall_grade: grade,
      });
    }

    items.sort((a, b) => b.total_trades - a.total_trades || b.executed_waivers - a.executed_waivers);
    return items;
  });

  const activeFilteredTeam = computed<TeamFilterOption | null>(() => {
    if (selectedManagerFilter.value === null) return null;
    return teamFilterOptions.value.find((t) => t.manager_id === selectedManagerFilter.value) ?? null;
  });

  const allTrades = computed<TradeDetail[]>(() => tradeTrends.value?.trades ?? []);

  const filteredTrades = computed<TradeDetail[]>(() => {
    let list = allTrades.value;
    if (selectedManagerFilter.value !== null) {
      list = list.filter((trade) =>
        trade.sides.some((s) => s.manager_id === selectedManagerFilter.value)
      );
    }

    const q = searchQuery.value.trim().toLowerCase();
    if (!q) return list;

    return list.filter((trade) => {
      const managerMatch = trade.sides.some(
        (side) =>
          side.manager_name.toLowerCase().includes(q) ||
          side.team_name.toLowerCase().includes(q)
      );
      if (managerMatch) return true;

      return trade.sides.some((side) =>
        side.assets_received.some(
          (asset) =>
            asset.full_name.toLowerCase().includes(q) ||
            asset.pro_team.toLowerCase().includes(q) ||
            asset.default_position.toLowerCase().includes(q) ||
            (asset.drafted_player_name && asset.drafted_player_name.toLowerCase().includes(q))
        )
      );
    });
  });

  const topPartners = computed(() => tradeTrends.value?.top_partners ?? []);
  const activeTraders = computed(() => tradeTrends.value?.active_traders ?? []);

  function resetTradeFilters(): void {
    searchQuery.value = '';
    selectedManagerFilter.value = null;
  }

  return {
    selectedSeason,
    isAllTime,
    scopeLabel,
    setSelectedSeason,
    loading,
    error,
    tradeTrends,
    transactionsSummary,
    lacksTransactionData,
    latestSeasonWithTransactions,
    selectedTrade,
    drawerOpen,
    searchQuery,
    selectedManagerFilter,
    teamFilterOptions,
    activeFilteredTeam,
    allTrades,
    filteredTrades,
    topPartners,
    activeTraders,
    loadData,
    openTrade,
    openTradeById,
    resetTradeFilters,
  };
}
