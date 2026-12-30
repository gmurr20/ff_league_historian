<script setup lang="ts">
import { ref, computed } from 'vue';
import type { ActiveTrader, TradeDetail } from '@/types/api';
import TradeAutopsyCard from '@/components/trades/TradeAutopsyCard.vue';
import { Trophy, TrendingDown, ExternalLink } from 'lucide-vue-next';
import { signed, signedClass, weekLabel } from '@/components/trades/tradeUi';

const props = defineProps<{
  trader: ActiveTrader;
  trades: TradeDetail[];
}>();

const emit = defineEmits<{
  (e: 'select-trade', trade: TradeDetail): void;
}>();

const expandedSeason = ref<number | null>(null);

const managerTrades = computed<TradeDetail[]>(() =>
  props.trades.filter((t) => t.sides.some((s) => s.manager_id === props.trader.manager_id))
);

const seasons = computed<number[]>(() =>
  Array.from(new Set(managerTrades.value.map((t) => t.season_year))).sort((a, b) => b - a)
);

const visibleTrades = computed<TradeDetail[]>(() =>
  expandedSeason.value == null
    ? managerTrades.value
    : managerTrades.value.filter((t) => t.season_year === expandedSeason.value)
);

const bestTrade = computed<TradeDetail | null>(() => {
  if (props.trader.best_trade_id == null) return null;
  return managerTrades.value.find((t) => t.trade_id === props.trader.best_trade_id) ?? null;
});

const worstTrade = computed<TradeDetail | null>(() => {
  if (props.trader.worst_trade_id == null) return null;
  return managerTrades.value.find((t) => t.trade_id === props.trader.worst_trade_id) ?? null;
});

const starterPerTrade = computed<number>(() => {
  const denom = props.trader.graded_trades || props.trader.total_trades;
  return denom > 0 ? props.trader.net_starter_points_gained / denom : 0;
});

const movementLine = computed<string>(() => {
  const t = props.trader;
  const parts = [`+${t.players_acquired}/\u2212${t.players_traded_away} players`];
  if (t.picks_acquired || t.picks_traded_away) {
    parts.push(`+${t.picks_acquired}/\u2212${t.picks_traded_away} picks`);
  }
  if (t.faab_net) {
    parts.push(`${t.faab_net > 0 ? '+' : '\u2212'}$${Math.abs(t.faab_net)} FAAB`);
  }
  return parts.join(' · ');
});

function tradeShortLabel(trade: TradeDetail): string {
  const wk = trade.week != null ? ` ${weekLabel(trade.week)}` : '';
  return `${trade.season_year}${wk}`;
}
</script>

<template>
  <div class="px-3 sm:px-4 py-3.5 space-y-3 bg-slate-950/70 border-t border-slate-800/70">
    <!-- 4-Tile Scouting Grid -->
    <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono tabular-nums">
      <div class="rounded-xl p-2.5 bg-slate-900/80 border border-slate-800">
        <div class="text-[10px] font-sans uppercase font-semibold text-slate-400">Net Starter Pts</div>
        <div class="text-sm font-black mt-0.5" :class="signedClass(trader.net_starter_points_gained)">
          {{ signed(trader.net_starter_points_gained) }}
        </div>
        <div class="text-[10px] text-slate-500 mt-0.5">{{ signed(starterPerTrade) }} / deal</div>
      </div>

      <div class="rounded-xl p-2.5 bg-slate-900/80 border border-slate-800">
        <div class="text-[10px] font-sans uppercase font-semibold text-slate-400">Net Total ROS</div>
        <div class="text-sm font-black mt-0.5" :class="signedClass(trader.net_ros_points_gained)">
          {{ signed(trader.net_ros_points_gained) }}
        </div>
        <div class="text-[10px] text-slate-500 mt-0.5">Starters + bench</div>
      </div>

      <div class="rounded-xl p-2.5 bg-slate-900/80 border border-slate-800">
        <div class="text-[10px] font-sans uppercase font-semibold text-slate-400">Trade Record</div>
        <div class="text-sm font-black text-slate-100 mt-0.5">
          {{ trader.trades_won }}W-{{ trader.trades_lost }}L<span v-if="trader.trades_tied">-{{ trader.trades_tied }}T</span>
        </div>
        <div class="text-[10px] text-slate-500 mt-0.5">
          {{ trader.graded_trades > 0 ? `${Math.round(trader.win_rate * 100)}% win rate` : 'Pending games' }}
        </div>
      </div>

      <div class="rounded-xl p-2.5 bg-slate-900/80 border border-slate-800">
        <div class="text-[10px] font-sans uppercase font-semibold text-slate-400">Net Trade Value</div>
        <div class="text-sm font-black mt-0.5" :class="signedClass(trader.net_trade_value)">
          {{ signed(trader.net_trade_value) }}
        </div>
        <div class="text-[10px] text-slate-500 mt-0.5">
          {{ trader.graded_trades }} graded / {{ trader.total_trades }} total
        </div>
      </div>
    </div>

    <!-- Signature Deals (Best Win / Worst Loss) + Asset Movement -->
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div class="flex flex-wrap items-center gap-2">
        <button
          v-if="bestTrade && trader.best_trade_margin != null && trader.best_trade_margin > 0"
          type="button"
          class="inline-flex items-center gap-1.5 min-h-[44px] px-3 rounded-xl text-xs font-mono bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 transition-colors cursor-pointer"
          @click="emit('select-trade', bestTrade)"
        >
          <Trophy class="w-3.5 h-3.5 text-emerald-400 shrink-0" />
          <span class="font-sans font-semibold">Best:</span>
          <span class="font-bold">{{ signed(trader.best_trade_margin) }}</span>
          <span class="text-emerald-400/80">({{ tradeShortLabel(bestTrade) }})</span>
          <ExternalLink class="w-3 h-3 opacity-70" />
        </button>

        <button
          v-if="worstTrade && trader.worst_trade_margin != null && trader.worst_trade_margin < 0"
          type="button"
          class="inline-flex items-center gap-1.5 min-h-[44px] px-3 rounded-xl text-xs font-mono bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 border border-rose-500/30 transition-colors cursor-pointer"
          @click="emit('select-trade', worstTrade)"
        >
          <TrendingDown class="w-3.5 h-3.5 text-rose-400 shrink-0" />
          <span class="font-sans font-semibold">Worst:</span>
          <span class="font-bold">{{ signed(trader.worst_trade_margin) }}</span>
          <span class="text-rose-400/80">({{ tradeShortLabel(worstTrade) }})</span>
          <ExternalLink class="w-3 h-3 opacity-70" />
        </button>
      </div>

      <span class="text-[11px] font-mono text-slate-500 tabular-nums">
        {{ movementLine }}
      </span>
    </div>

    <!-- Season Filter Pills (44px touch targets) -->
    <div v-if="seasons.length > 1" class="flex flex-wrap gap-1.5">
      <button
        type="button"
        class="min-h-[44px] px-3 rounded-xl text-xs font-semibold transition-colors cursor-pointer"
        :class="expandedSeason == null ? 'bg-slate-700 text-white' : 'bg-slate-900 text-slate-400 hover:text-slate-200'"
        @click="expandedSeason = null"
      >
        All ({{ managerTrades.length }})
      </button>
      <button
        v-for="year in seasons"
        :key="year"
        type="button"
        class="min-h-[44px] px-3 rounded-xl text-xs font-mono font-semibold transition-colors cursor-pointer"
        :class="expandedSeason === year ? 'bg-slate-700 text-white' : 'bg-slate-900 text-slate-400 hover:text-slate-200'"
        @click="expandedSeason = year"
      >
        {{ year }}
      </button>
    </div>

    <!-- Manager's Trade Cards -->
    <div v-if="visibleTrades.length > 0" class="space-y-2.5">
      <TradeAutopsyCard
        v-for="trade in visibleTrades"
        :key="trade.trade_id"
        :trade="trade"
        @select="emit('select-trade', $event)"
      />
    </div>
    <p v-else class="text-xs text-slate-500 italic py-2">
      No trade breakdowns available for this filter.
    </p>
  </div>
</template>
