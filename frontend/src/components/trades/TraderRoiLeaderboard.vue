<script setup lang="ts">
import { ref, computed } from 'vue';
import type { ActiveTrader, TradeDetail } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import TraderScoutingAccordion from '@/components/trades/TraderScoutingAccordion.vue';
import { Award, Flame, Zap, Info, ChevronDown } from 'lucide-vue-next';
import {
  signed,
  signedClass,
  gradeTileClass,
  gradeRank,
  weekLabel,
} from '@/components/trades/tradeUi';
import { useLeagueMeta } from '@/composables/useLeagueMeta';

const props = withDefaults(
  defineProps<{
    traders: ActiveTrader[];
    trades?: TradeDetail[];
    seasonLabel?: string;
    isAllTime?: boolean;
  }>(),
  {
    trades: () => [],
    seasonLabel: 'All-Time Career',
    isAllTime: true,
  }
);

const emit = defineEmits<{
  (e: 'select-trade', trade: TradeDetail): void;
}>();

const { isManagerActive } = useLeagueMeta();

type SortCol = 'rank' | 'franchise' | 'grade' | 'starters' | 'ros' | 'record';
type MobileMetric = 'starters' | 'ros' | 'record';

const sortCol = ref<SortCol>('grade');
const sortAsc = ref<boolean>(false);
const mobileMetric = ref<MobileMetric>('starters');
const expandedId = ref<number | null>(null);

function isActive(t: ActiveTrader): boolean {
  return t.is_active ?? isManagerActive(t.manager_id);
}

function toggleSort(col: SortCol) {
  if (sortCol.value === col) {
    sortAsc.value = !sortAsc.value;
  } else {
    sortCol.value = col;
    sortAsc.value = col === 'rank' || col === 'franchise';
  }
}

function selectMobileMetric(metric: MobileMetric) {
  mobileMetric.value = metric;
  sortCol.value = metric;
  sortAsc.value = false;
}

const sortedTraders = computed<ActiveTrader[]>(() => {
  const list = [...props.traders];
  list.sort((a, b) => {
    let diff = 0;
    switch (sortCol.value) {
      case 'starters':
        diff = a.net_starter_points_gained - b.net_starter_points_gained || a.net_trade_value - b.net_trade_value;
        break;
      case 'ros':
        diff = a.net_ros_points_gained - b.net_ros_points_gained || a.net_starter_points_gained - b.net_starter_points_gained;
        break;
      case 'record':
        diff = a.win_rate - b.win_rate || a.trades_won - b.trades_won || a.total_trades - b.total_trades;
        break;
      case 'franchise': {
        const nameA = a.team_name || a.display_name;
        const nameB = b.team_name || b.display_name;
        diff = nameA.localeCompare(nameB);
        return sortAsc.value ? diff : -diff;
      }
      case 'rank':
      case 'grade':
      default:
        diff =
          gradeRank(a.overall_grade) - gradeRank(b.overall_grade) ||
          a.net_trade_value - b.net_trade_value ||
          a.net_starter_points_gained - b.net_starter_points_gained;
        break;
    }
    return sortAsc.value ? diff : -diff;
  });
  return list;
});

// Top KPI highlights
const topDealMaker = computed<ActiveTrader | null>(() => {
  const graded = props.traders.filter((t) => t.graded_trades > 0);
  if (!graded.length) return null;
  return [...graded].sort(
    (a, b) =>
      gradeRank(b.overall_grade) - gradeRank(a.overall_grade) ||
      b.net_trade_value - a.net_trade_value
  )[0];
});

const mostActiveGm = computed<ActiveTrader | null>(() => {
  if (!props.traders.length) return null;
  return [...props.traders].sort(
    (a, b) => b.total_trades - a.total_trades || b.net_starter_points_gained - a.net_starter_points_gained
  )[0];
});

const biggestSingleSteal = computed<{ trade: TradeDetail; winnerName: string; margin: number } | null>(() => {
  let best: { trade: TradeDetail; winnerName: string; margin: number } | null = null;
  for (const t of props.trades) {
    if (t.scored_weeks_count === 0 || t.sides.length < 2) continue;
    const diff = Math.abs(t.score_differential);
    if (!best || diff > best.margin) {
      const winner =
        t.sides.find((s) => s.manager_id === t.winner_manager_id) ??
        (t.sides[0].total_trade_score >= t.sides[1].total_trade_score ? t.sides[0] : t.sides[1]);
      best = { trade: t, winnerName: winner.team_name || winner.manager_name, margin: diff };
    }
  }
  return best && best.margin >= 10 ? best : null;
});

function toggleRow(managerId: number) {
  expandedId.value = expandedId.value === managerId ? null : managerId;
}

function recordShort(t: ActiveTrader): string {
  const ties = t.trades_tied > 0 ? `-${t.trades_tied}` : '';
  return `${t.trades_won}-${t.trades_lost}${ties}`;
}
</script>

<template>
  <div class="space-y-4">
    <!-- Top KPI Highlight Strip -->
    <div v-if="topDealMaker || mostActiveGm" class="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
      <div
        v-if="topDealMaker"
        class="rounded-xl border border-slate-800/90 bg-slate-900/60 p-3 flex items-center justify-between gap-2 min-w-0"
      >
        <div class="min-w-0">
          <div class="flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-amber-400">
            <Award class="w-3 h-3 shrink-0" />
            <span class="truncate">Top Trader</span>
          </div>
          <div class="text-xs sm:text-sm font-bold text-slate-100 truncate mt-1">
            {{ topDealMaker.team_name || topDealMaker.display_name }}
          </div>
          <div
            v-if="topDealMaker.net_starter_points_gained < 0 && topDealMaker.net_trade_value > 0"
            class="text-[11px] font-mono tabular-nums mt-0.5 text-emerald-400 truncate"
          >
            {{ signed(topDealMaker.net_trade_value) }} net val
          </div>
          <div
            v-else
            class="text-[11px] font-mono tabular-nums mt-0.5 truncate"
            :class="signedClass(topDealMaker.net_starter_points_gained)"
          >
            {{ signed(topDealMaker.net_starter_points_gained) }} start pts
          </div>
        </div>
        <span
          class="w-9 h-9 rounded-lg flex items-center justify-center text-sm font-black font-mono shrink-0"
          :class="gradeTileClass(topDealMaker.overall_grade)"
        >
          {{ topDealMaker.overall_grade }}
        </span>
      </div>

      <div
        v-if="mostActiveGm"
        class="rounded-xl border border-slate-800/90 bg-slate-900/60 p-3 flex items-center justify-between gap-2 min-w-0"
      >
        <div class="min-w-0">
          <div class="flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-sky-400">
            <Flame class="w-3 h-3 shrink-0" />
            <span class="truncate">Most Active</span>
          </div>
          <div class="text-xs sm:text-sm font-bold text-slate-100 truncate mt-1">
            {{ mostActiveGm.team_name || mostActiveGm.display_name }}
          </div>
          <div class="text-[11px] font-mono text-slate-400 tabular-nums mt-0.5">
            {{ mostActiveGm.total_trades }} {{ mostActiveGm.total_trades === 1 ? 'deal' : 'deals' }} · {{ recordShort(mostActiveGm) }}
          </div>
        </div>
        <TeamAvatar :src="mostActiveGm.avatar_url" :name="mostActiveGm.team_name" size="sm" />
      </div>

      <button
        v-if="biggestSingleSteal"
        type="button"
        class="col-span-2 sm:col-span-1 rounded-xl border border-emerald-500/25 bg-slate-900/60 hover:bg-slate-900 p-3 text-left flex items-center justify-between gap-2 min-w-0 transition-colors cursor-pointer"
        @click="emit('select-trade', biggestSingleSteal.trade)"
      >
        <div class="min-w-0">
          <div class="flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-emerald-400">
            <Zap class="w-3 h-3 shrink-0" />
            <span>Biggest Steal</span>
          </div>
          <div class="text-xs sm:text-sm font-bold text-slate-100 truncate mt-1">
            {{ biggestSingleSteal.winnerName }}
          </div>
          <div class="text-[11px] font-mono text-emerald-400 tabular-nums mt-0.5">
            +{{ biggestSingleSteal.margin.toFixed(1) }} val · {{ biggestSingleSteal.trade.season_year }} {{ weekLabel(biggestSingleSteal.trade.week) }}
          </div>
        </div>
        <span class="text-[10px] font-semibold text-slate-400 shrink-0">View ›</span>
      </button>
    </div>

    <!-- Mobile Metric Switcher (< sm) with 44px touch targets -->
    <div class="flex sm:hidden items-center justify-between gap-2">
      <span class="text-[11px] font-bold uppercase tracking-wider text-slate-400">Metric</span>
      <div class="inline-flex items-center rounded-xl bg-slate-900 border border-slate-800 p-0.5 text-xs font-semibold">
        <button
          type="button"
          class="min-h-[44px] px-3 rounded-lg transition-colors cursor-pointer"
          :class="mobileMetric === 'starters' ? 'bg-slate-700 text-white' : 'text-slate-400'"
          @click="selectMobileMetric('starters')"
        >
          Starter Pts
        </button>
        <button
          type="button"
          class="min-h-[44px] px-3 rounded-lg transition-colors cursor-pointer"
          :class="mobileMetric === 'ros' ? 'bg-slate-700 text-white' : 'text-slate-400'"
          @click="selectMobileMetric('ros')"
        >
          Total ROS
        </button>
        <button
          type="button"
          class="min-h-[44px] px-3 rounded-lg transition-colors cursor-pointer"
          :class="mobileMetric === 'record' ? 'bg-slate-700 text-white' : 'text-slate-400'"
          @click="selectMobileMetric('record')"
        >
          Record
        </button>
      </div>
    </div>

    <!-- Leaderboard Table -->
    <div class="rounded-xl border border-slate-800/90 bg-[#0b101b] overflow-hidden shadow-lg">
      <!-- Column Headers: 4 spacious cols on mobile (44px tap height), 6 cols on sm+ -->
      <div
        class="grid items-center px-3 sm:px-4 bg-slate-900/90 border-b border-slate-800/90 text-[10px] font-mono uppercase tracking-wider text-slate-400 select-none grid-cols-[22px_1fr_54px_82px] sm:grid-cols-[28px_1fr_76px_96px_92px_92px] gap-2"
      >
        <button
          type="button"
          class="min-h-[44px] flex items-center text-left font-bold cursor-pointer"
          :class="sortCol === 'rank' ? 'text-amber-400' : 'hover:text-slate-200'"
          @click="toggleSort('rank')"
        >
          #
        </button>

        <button
          type="button"
          class="min-h-[44px] flex items-center text-left font-bold truncate cursor-pointer"
          :class="sortCol === 'franchise' ? 'text-amber-400' : 'hover:text-slate-200'"
          @click="toggleSort('franchise')"
        >
          Franchise<span v-if="sortCol === 'franchise'" class="ml-0.5">{{ sortAsc ? '▲' : '▼' }}</span>
        </button>

        <button
          type="button"
          class="min-h-[44px] flex items-center justify-center font-bold whitespace-nowrap cursor-pointer"
          :class="sortCol === 'grade' ? 'text-amber-400' : 'hover:text-slate-200'"
          @click="toggleSort('grade')"
          title="Whole-Body-of-Work Overall Grade"
        >
          Grade<span v-if="sortCol === 'grade'" class="ml-0.5">{{ sortAsc ? '▲' : '▼' }}</span>
        </button>

        <!-- Mobile dynamic column header (clickable to toggle sort direction) -->
        <button
          type="button"
          class="sm:hidden min-h-[44px] flex items-center justify-end text-right font-bold whitespace-nowrap cursor-pointer"
          :class="sortCol === mobileMetric ? 'text-emerald-400' : 'text-slate-300'"
          @click="toggleSort(mobileMetric)"
        >
          <span>{{ mobileMetric === 'starters' ? 'Starter' : mobileMetric === 'ros' ? 'ROS Pts' : 'Record' }}</span>
          <span v-if="sortCol === mobileMetric" class="ml-0.5">{{ sortAsc ? '▲' : '▼' }}</span>
        </button>

        <!-- Desktop full columns -->
        <button
          type="button"
          class="hidden sm:flex min-h-[44px] items-center justify-end text-right font-bold cursor-pointer"
          :class="sortCol === 'starters' ? 'text-emerald-400' : 'hover:text-slate-200'"
          @click="toggleSort('starters')"
        >
          Starter Pts<span v-if="sortCol === 'starters'" class="ml-0.5">{{ sortAsc ? '▲' : '▼' }}</span>
        </button>

        <button
          type="button"
          class="hidden sm:flex min-h-[44px] items-center justify-end text-right font-bold cursor-pointer"
          :class="sortCol === 'ros' ? 'text-sky-400' : 'hover:text-slate-200'"
          @click="toggleSort('ros')"
        >
          Total ROS<span v-if="sortCol === 'ros'" class="ml-0.5">{{ sortAsc ? '▲' : '▼' }}</span>
        </button>

        <button
          type="button"
          class="hidden sm:flex min-h-[44px] items-center justify-end text-right font-bold cursor-pointer"
          :class="sortCol === 'record' ? 'text-amber-400' : 'hover:text-slate-200'"
          @click="toggleSort('record')"
        >
          Record<span v-if="sortCol === 'record'" class="ml-0.5">{{ sortAsc ? '▲' : '▼' }}</span>
        </button>
      </div>

      <!-- Trader Rows -->
      <div class="divide-y divide-slate-800/60">
        <template v-for="(trader, idx) in sortedTraders" :key="trader.manager_id">
          <div
            role="button"
            tabindex="0"
            :aria-expanded="expandedId === trader.manager_id"
            class="relative transition-colors cursor-pointer select-none active:bg-slate-800/70 hover:bg-slate-900/70"
            :class="[
              isAllTime && !isActive(trader) ? 'opacity-65 hover:opacity-100 bg-slate-950/40' : '',
              expandedId === trader.manager_id ? 'bg-slate-800/40' : '',
            ]"
            @click="toggleRow(trader.manager_id)"
            @keydown.enter="toggleRow(trader.manager_id)"
            @keydown.space.prevent="toggleRow(trader.manager_id)"
          >
            <!-- Left podium accent -->
            <span
              class="absolute left-0 inset-y-0 w-[3px]"
              :class="
                isAllTime && !isActive(trader)
                  ? 'bg-transparent'
                  : idx === 0
                    ? 'bg-amber-400'
                    : idx < 3
                      ? 'bg-emerald-500/80'
                      : 'bg-transparent'
              "
            />

            <div
              class="grid items-center min-h-[54px] px-3 sm:px-4 py-2.5 grid-cols-[22px_1fr_54px_82px] sm:grid-cols-[28px_1fr_76px_96px_92px_92px] gap-2"
            >
              <!-- Rank -->
              <span
                class="font-mono text-xs font-bold tabular-nums"
                :class="idx === 0 ? 'text-amber-300' : idx === 1 ? 'text-slate-300' : idx === 2 ? 'text-amber-600' : 'text-slate-500'"
              >
                {{ idx + 1 }}
              </span>

              <!-- Franchise -->
              <div class="flex items-center gap-2.5 min-w-0">
                <TeamAvatar
                  :src="trader.avatar_url"
                  :name="trader.team_name || trader.display_name"
                  size="sm"
                  rounded="lg"
                />
                <div class="min-w-0 flex-1">
                  <div class="flex items-center gap-1.5 min-w-0">
                    <span class="text-xs sm:text-sm font-semibold text-slate-100 truncate leading-tight">
                      {{ trader.team_name || trader.display_name }}
                    </span>
                    <span
                      v-if="isAllTime && !isActive(trader)"
                      class="text-[8px] font-mono font-bold uppercase px-1 py-0.2 rounded bg-slate-800 text-slate-400 border border-slate-700/80 shrink-0"
                    >
                      Inactive
                    </span>
                  </div>
                  <div class="flex items-center gap-1.5 text-[10px] text-slate-400 truncate mt-0.5">
                    <span class="truncate">{{ trader.display_name }}</span>
                    <span
                      v-if="trader.graded_trades === 1"
                      class="hidden sm:inline-block px-1 rounded bg-slate-800/90 text-slate-400 font-mono text-[9px] shrink-0"
                      title="Small sample size: only 1 graded trade"
                    >
                      1 deal
                    </span>
                  </div>
                  <div class="sm:hidden flex items-center gap-1.5 text-[10px] font-mono text-slate-500 mt-0.5">
                    <span>{{ recordShort(trader) }}</span>
                    <span>·</span>
                    <span>{{ trader.total_trades }} {{ trader.total_trades === 1 ? 'deal' : 'deals' }}</span>
                  </div>
                </div>
              </div>

              <!-- Overall Grade -->
              <div class="flex items-center justify-center">
                <span
                  class="w-9 h-7 rounded-md flex items-center justify-center text-xs font-black font-mono tracking-tight"
                  :class="gradeTileClass(trader.overall_grade)"
                  :title="`Overall Body-of-Work Grade: ${trader.overall_grade}`"
                >
                  {{ trader.overall_grade || '–' }}
                </span>
              </div>

              <!-- Mobile dynamic metric value -->
              <div class="sm:hidden text-right font-mono tabular-nums flex items-center justify-end gap-1">
                <span
                  v-if="mobileMetric === 'starters'"
                  class="text-xs font-bold"
                  :class="signedClass(trader.net_starter_points_gained)"
                >
                  {{ signed(trader.net_starter_points_gained) }}
                </span>
                <span
                  v-else-if="mobileMetric === 'ros'"
                  class="text-xs font-bold"
                  :class="signedClass(trader.net_ros_points_gained)"
                >
                  {{ signed(trader.net_ros_points_gained) }}
                </span>
                <span v-else class="text-xs font-bold text-slate-200">
                  {{ Math.round(trader.win_rate * 100) }}%
                </span>
                <ChevronDown
                  class="w-3.5 h-3.5 text-slate-600 transition-transform shrink-0"
                  :class="expandedId === trader.manager_id ? 'rotate-180 text-slate-300' : ''"
                />
              </div>

              <!-- Desktop Starter Pts -->
              <div
                class="hidden sm:block text-right font-mono font-bold tabular-nums text-sm"
                :class="signedClass(trader.net_starter_points_gained)"
              >
                {{ signed(trader.net_starter_points_gained) }}
              </div>

              <!-- Desktop Total ROS Pts -->
              <div
                class="hidden sm:block text-right font-mono font-semibold tabular-nums text-sm"
                :class="signedClass(trader.net_ros_points_gained)"
              >
                {{ signed(trader.net_ros_points_gained) }}
              </div>

              <!-- Desktop Record + Trade Count -->
              <div class="hidden sm:flex items-center justify-end gap-1.5 font-mono tabular-nums text-xs text-slate-200">
                <span class="font-semibold">{{ recordShort(trader) }}</span>
                <span class="text-slate-500">({{ trader.total_trades }})</span>
                <ChevronDown
                  class="w-3.5 h-3.5 text-slate-600 transition-transform shrink-0"
                  :class="expandedId === trader.manager_id ? 'rotate-180 text-slate-300' : ''"
                />
              </div>
            </div>
          </div>

          <!-- Expanded Scouting Drawer -->
          <TraderScoutingAccordion
            v-if="expandedId === trader.manager_id"
            :trader="trader"
            :trades="trades"
            @select-trade="emit('select-trade', $event)"
          />
        </template>
      </div>
    </div>

    <!-- Plain-English Glossary Footer -->
    <footer class="rounded-xl border border-slate-800/90 bg-slate-900/40 p-3.5 sm:p-4 space-y-3">
      <div class="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-300">
        <Info class="w-4 h-4 text-emerald-400 shrink-0" />
        <span>How Trader ROI Works</span>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs">
        <div class="p-3 rounded-lg bg-slate-950/60 border border-slate-800/70 space-y-1">
          <div class="font-semibold text-amber-300 text-[11px] uppercase tracking-wide font-mono">
            Overall Grade
          </div>
          <p class="text-slate-400 text-[11px] leading-relaxed">
            Grades your whole body of work as one portfolio. Blockbuster deals count more than minor bench swaps, and single-trade samples stay near neutral.
          </p>
        </div>

        <div class="p-3 rounded-lg bg-slate-950/60 border border-slate-800/70 space-y-1">
          <div class="font-semibold text-emerald-300 text-[11px] uppercase tracking-wide font-mono">
            Net Starter Pts
          </div>
          <p class="text-slate-400 text-[11px] leading-relaxed">
            Real lineup impact: points scored in your starting lineup by acquired players minus starter points scored by players you sent away.
          </p>
        </div>

        <div class="p-3 rounded-lg bg-slate-950/60 border border-slate-800/70 space-y-1">
          <div class="font-semibold text-sky-300 text-[11px] uppercase tracking-wide font-mono">
            Net Total ROS Pts
          </div>
          <p class="text-slate-400 text-[11px] leading-relaxed">
            Total rest-of-season fantasy points (starts + bench) produced by incoming assets versus outgoing assets after each deal.
          </p>
        </div>
      </div>
    </footer>
  </div>
</template>
