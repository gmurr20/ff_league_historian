<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import LoadingState from '@/components/ui/LoadingState.vue';
import EmptyState from '@/components/ui/EmptyState.vue';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import AlliancesFlowView from '@/components/trades/AlliancesFlowView.vue';
import TraderRoiLeaderboard from '@/components/trades/TraderRoiLeaderboard.vue';
import TradeAutopsyCard from '@/components/trades/TradeAutopsyCard.vue';
import TradeAutopsyDrawer from '@/components/trades/TradeAutopsyDrawer.vue';
import CommissionerTradeEditor from '@/components/trades/CommissionerTradeEditor.vue';
import TransactionAuditFeed from '@/components/waivers/TransactionAuditFeed.vue';
import { useTradesData } from '@/components/trades/composables/useTradesData';
import { Search, X, ChevronDown, Lock, ArrowLeft } from 'lucide-vue-next';

type TradeTab = 'trades' | 'partners' | 'leaderboard' | 'waivers' | 'admin';
const VALID_TABS: TradeTab[] = ['trades', 'partners', 'leaderboard', 'waivers', 'admin'];

const tabs: { id: Exclude<TradeTab, 'admin'>; label: string }[] = [
  { id: 'trades', label: 'Trades' },
  { id: 'partners', label: 'Alliances Flow' },
  { id: 'leaderboard', label: 'Trader ROI' },
  { id: 'waivers', label: 'Waivers & Activity' },
];

const route = useRoute();
const router = useRouter();

const {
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
  resetTradeFilters,
} = useTradesData();

function parseTab(raw: unknown): TradeTab | null {
  return typeof raw === 'string' && (VALID_TABS as string[]).includes(raw)
    ? (raw as TradeTab)
    : null;
}

const activeTab = ref<TradeTab>(parseTab(route.query.tab) ?? 'trades');

watch(
  () => route.query.tab,
  (newTab) => {
    const parsed = parseTab(newTab);
    if (parsed) activeTab.value = parsed;
  }
);

function setActiveTab(tab: TradeTab) {
  activeTab.value = tab;
  router.replace({ query: { ...route.query, tab } });
}

const tabSubtitle = computed<string>(() => {
  switch (activeTab.value) {
    case 'partners':
      return 'Interactive map of league trade partners — drag, pan & zoom';
    case 'leaderboard':
      return 'Whole-body-of-work grades & realized net points';
    case 'waivers':
      return 'Waiver claims, FAAB bids and roster moves';
    case 'admin':
      return 'Commissioner tools';
    default:
      return 'Graded on starter points, total ROS points & ROS positional rank';
  }
});
</script>

<template>
  <div class="space-y-4 pb-20">
    <!-- Page header -->
    <header class="flex items-start justify-between gap-3">
      <div class="min-w-0">
        <h2 class="text-xl font-black uppercase tracking-tight text-slate-100 leading-none">
          Trades
          <span class="ml-1 text-xs font-mono font-semibold tracking-normal text-slate-500 normal-case align-middle">
            {{ selectedSeason ?? 'All time' }}
          </span>
        </h2>
        <p class="text-xs text-slate-500 mt-1.5">{{ tabSubtitle }}</p>
      </div>

      <button
        v-if="activeTab !== 'admin'"
        type="button"
        class="shrink-0 inline-flex items-center gap-1.5 min-h-[44px] px-3.5 rounded-xl text-xs font-medium text-slate-400 hover:text-slate-100 hover:bg-slate-900 border border-slate-800 transition-colors cursor-pointer"
        @click="setActiveTab('admin')"
      >
        <Lock class="w-3.5 h-3.5" />
        <span>Commish</span>
      </button>
      <button
        v-else
        type="button"
        class="shrink-0 inline-flex items-center gap-1.5 min-h-[44px] px-3.5 rounded-xl text-xs font-medium text-slate-300 hover:text-white hover:bg-slate-900 border border-slate-800 transition-colors cursor-pointer"
        @click="setActiveTab('trades')"
      >
        <ArrowLeft class="w-3.5 h-3.5" />
        <span>Back</span>
      </button>
    </header>

    <!-- Segmented tab control -->
    <nav
      v-if="activeTab !== 'admin'"
      role="tablist"
      aria-label="Trades sections"
      class="grid grid-cols-4 gap-1 p-1 rounded-xl bg-slate-900/80 border border-slate-800/80 text-center"
    >
      <button
        v-for="t in tabs"
        :key="t.id"
        type="button"
        role="tab"
        :aria-selected="activeTab === t.id"
        class="min-h-[44px] py-1 px-1 rounded-lg text-[11px] sm:text-xs font-semibold leading-tight transition-colors cursor-pointer flex items-center justify-center text-center"
        :class="
          activeTab === t.id
            ? 'bg-slate-700/80 text-white shadow-sm'
            : 'text-slate-400 hover:text-slate-200'
        "
        @click="setActiveTab(t.id)"
      >
        <span>{{ t.label }}</span>
      </button>
    </nav>

    <!-- ESPN archival limitation notice -->
    <div
      v-if="lacksTransactionData && activeTab !== 'admin'"
      class="rounded-xl border-l-2 border-amber-500/70 bg-amber-500/5 px-3.5 py-3 text-xs text-amber-100/90 leading-relaxed"
    >
      <p>ESPN purges transaction logs for archived seasons, so trades here may be incomplete.</p>
      <div class="flex items-center gap-4 mt-2 font-semibold">
        <button type="button" class="text-amber-300 hover:text-white cursor-pointer" @click="setSelectedSeason(null)">
          View all-time
        </button>
        <button type="button" class="text-amber-300 hover:text-white cursor-pointer" @click="setActiveTab('admin')">
          Add a trade manually
        </button>
      </div>
    </div>

    <!-- Loading / Error States -->
    <LoadingState v-if="loading" variant="cards" :rows="3" message="Loading trades..." />
    <EmptyState
      v-else-if="error"
      title="Couldn't load trades"
      :description="error"
      :is-error="true"
      action-text="Retry"
      @action="() => loadData(false)"
    />

    <!-- Main Tab Views -->
    <div v-else-if="tradeTrends" class="space-y-4">
      <!-- TAB 1: Trades Feed -->
      <div v-show="activeTab === 'trades'" class="space-y-3">
        <div class="flex flex-col sm:flex-row gap-2">
          <div class="relative flex-1 min-w-0">
            <Search class="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              v-model="searchQuery"
              type="search"
              placeholder="Search players, teams, managers"
              class="w-full h-11 bg-slate-900/80 border border-slate-800 rounded-xl pl-9 pr-10 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-slate-600 transition-colors"
            />
            <button
              v-if="searchQuery"
              type="button"
              aria-label="Clear search"
              class="absolute right-0.5 top-1/2 -translate-y-1/2 w-10 h-10 flex items-center justify-center text-slate-500 hover:text-slate-200 cursor-pointer"
              @click="searchQuery = ''"
            >
              <X class="w-4 h-4" />
            </button>
          </div>

          <div class="flex items-center gap-2 sm:w-64 shrink-0">
            <label class="relative flex-1 min-w-0 h-11 flex items-center gap-2.5 px-3 rounded-xl bg-slate-900/80 border border-slate-800 hover:border-slate-700 transition-colors cursor-pointer">
              <TeamAvatar
                v-if="activeFilteredTeam"
                :src="activeFilteredTeam.logo_url"
                :name="activeFilteredTeam.team_name"
                size="xs"
                rounded="lg"
              />
              <span class="text-sm truncate" :class="activeFilteredTeam ? 'text-slate-100 font-medium' : 'text-slate-400'">
                {{ activeFilteredTeam ? activeFilteredTeam.team_name : 'All teams' }}
              </span>
              <ChevronDown class="w-4 h-4 text-slate-500 ml-auto shrink-0" />
              <select
                v-model="selectedManagerFilter"
                aria-label="Filter by team"
                class="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
              >
                <option :value="null">All teams</option>
                <option v-for="t in teamFilterOptions" :key="t.manager_id" :value="t.manager_id">
                  {{ t.team_name }} ({{ t.total_trades }})
                </option>
              </select>
            </label>
            <button
              v-if="activeFilteredTeam"
              type="button"
              aria-label="Clear team filter"
              class="w-11 h-11 shrink-0 rounded-xl border border-slate-800 text-slate-400 hover:text-white hover:bg-slate-900 flex items-center justify-center cursor-pointer"
              @click="selectedManagerFilter = null"
            >
              <X class="w-4 h-4" />
            </button>
          </div>
        </div>

        <div class="flex items-baseline justify-between px-0.5 pt-1">
          <h3 class="text-[11px] font-bold uppercase tracking-wider text-slate-400">
            {{ filteredTrades.length }} {{ filteredTrades.length === 1 ? 'trade' : 'trades' }}
          </h3>
          <span v-if="activeFilteredTeam && activeFilteredTeam.overall_grade" class="text-[11px] text-slate-500">
            Overall grade <span class="text-slate-200 font-semibold font-mono">{{ activeFilteredTeam.overall_grade }}</span>
          </span>
        </div>

        <div v-if="filteredTrades.length > 0" class="space-y-3">
          <TradeAutopsyCard
            v-for="trade in filteredTrades"
            :key="trade.trade_id"
            :trade="trade"
            @select="openTrade"
          />
        </div>

        <div
          v-else-if="activeFilteredTeam && activeFilteredTeam.total_trades === 0 && !searchQuery"
          class="rounded-2xl border border-slate-800/80 px-5 py-8 text-center"
        >
          <p class="text-sm font-semibold text-slate-200">{{ activeFilteredTeam.team_name }} hasn't made a trade</p>
          <p class="text-xs text-slate-500 mt-1">
            {{ activeFilteredTeam.executed_waivers }} waiver claims and {{ activeFilteredTeam.free_agent_adds }} free-agent adds in {{ scopeLabel.toLowerCase() }}.
          </p>
          <button
            type="button"
            class="mt-4 h-9 px-4 rounded-lg text-xs font-semibold text-slate-200 bg-slate-800 hover:bg-slate-700 cursor-pointer"
            @click="selectedManagerFilter = null"
          >
            Show all trades
          </button>
        </div>

        <EmptyState
          v-else
          title="No trades"
          :description="
            searchQuery || selectedManagerFilter !== null
              ? 'Nothing matches the current search or team filter.'
              : selectedSeason != null
                ? `No trades were made in ${selectedSeason}.`
                : 'No trades have been recorded yet.'
          "
          :action-text="searchQuery || selectedManagerFilter !== null ? 'Reset filters' : undefined"
          @action="resetTradeFilters"
        />
      </div>

      <!-- TAB 2: Interactive Alliances Flow Diagram -->
      <div v-if="activeTab === 'partners'">
        <AlliancesFlowView
          v-if="topPartners.length > 0 || allTrades.length > 0"
          :partners="topPartners"
          :trades="allTrades"
          :season-label="scopeLabel"
          :is-all-time="isAllTime"
          @select-trade="openTrade"
        />
        <EmptyState
          v-else
          title="No trade partners yet"
          description="Not enough trades in this scope to map who deals with whom."
        />
      </div>

      <!-- TAB 3: Trader ROI -->
      <div v-show="activeTab === 'leaderboard'">
        <TraderRoiLeaderboard
          v-if="activeTraders.length > 0"
          :traders="activeTraders"
          :trades="allTrades"
          :season-label="scopeLabel"
          :is-all-time="isAllTime"
          @select-trade="openTrade"
        />
        <EmptyState v-else title="No traders" description="No trade data for this selection." />
      </div>

      <!-- TAB 4: Waivers & Activity -->
      <div v-show="activeTab === 'waivers'" class="space-y-4">
        <div
          v-if="transactionsSummary && !transactionsSummary.has_transaction_data"
          class="rounded-xl border-l-2 border-amber-500/70 bg-amber-500/5 px-3.5 py-3 text-xs text-amber-100/90 leading-relaxed"
        >
          <p>ESPN doesn't keep waiver or FAAB history for archived seasons.</p>
          <div class="flex items-center gap-4 mt-2 font-semibold">
            <button
              v-if="latestSeasonWithTransactions !== null && latestSeasonWithTransactions !== selectedSeason"
              type="button"
              class="text-amber-300 hover:text-white cursor-pointer"
              @click="setSelectedSeason(latestSeasonWithTransactions)"
            >
              Go to {{ latestSeasonWithTransactions }}
            </button>
            <button type="button" class="text-amber-300 hover:text-white cursor-pointer" @click="setSelectedSeason(null)">
              View all-time
            </button>
          </div>
        </div>

        <TransactionAuditFeed
          v-else
          :transactions="transactionsSummary?.transactions ?? []"
          :bidding-wars="transactionsSummary?.bidding_wars ?? []"
          :failure-reasons="transactionsSummary?.failure_reasons ?? []"
          :selected-manager-id="selectedManagerFilter"
          :page-size="50"
          initial-type-filter="WAIVER"
          @clear-manager-filter="selectedManagerFilter = null"
        />
      </div>

      <!-- Commissioner Trade Editor -->
      <div v-show="activeTab === 'admin'" class="space-y-4">
        <CommissionerTradeEditor
          :trades="allTrades"
          @updated="() => loadData(true)"
        />
      </div>
    </div>

    <!-- Trade Breakdown Drawer -->
    <TradeAutopsyDrawer v-model="drawerOpen" :trade="selectedTrade" />
  </div>
</template>
