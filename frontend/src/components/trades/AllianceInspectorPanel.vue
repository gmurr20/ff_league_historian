<script setup lang="ts">
import { computed } from 'vue';
import type { TradeDetail, TradeSide } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import {
  gradeTileClass,
  signed,
  signedClass,
  weekLabel,
  compactName,
} from '@/components/trades/tradeUi';
import type { AllianceNode, AllianceEdge } from './composables/useAllianceGraph';
import { ArrowLeftRight, ChevronRight, X } from 'lucide-vue-next';

const props = withDefaults(
  defineProps<{
    selectedNode: AllianceNode | null;
    selectedEdge: AllianceEdge | null;
    trades: TradeDetail[];
    isAllTime: boolean;
    compact?: boolean;
  }>(),
  {
    compact: false,
  }
);

const emit = defineEmits<{
  (e: 'clear'): void;
  (e: 'select-trade', trade: TradeDetail): void;
}>();

const edgeStarterSummary = computed(() => {
  const edge = props.selectedEdge;
  if (!edge) return null;
  if (!edge.starterLeaderName || edge.starterSwingAbs < 0.1) {
    return { label: 'Even starter pts', shortLabel: 'Even start', tone: 'text-slate-300' };
  }
  const shortLeader =
    edge.starterLeaderName.length > 16
      ? `${edge.starterLeaderName.slice(0, 15)}…`
      : edge.starterLeaderName;
  return {
    label: `${shortLeader} +${edge.starterSwingAbs.toFixed(1)} starter pts`,
    shortLabel: `${shortLeader} +${edge.starterSwingAbs.toFixed(1)} st`,
    tone: edge.netStarterPointsDiff > 0 ? 'text-emerald-400' : 'text-sky-400',
  };
});

function summarizeReceived(side: TradeSide): string {
  const parts: string[] = side.assets_received.slice(0, 2).map((a) => {
    if (a.asset_type === 'PICK') {
      const season = a.pick_season ? `${a.pick_season} ` : '';
      return a.drafted_player_name
        ? `${season}Rd ${a.pick_round ?? '?'} (${compactName(a.drafted_player_name, 12)})`
        : `${season}Rd ${a.pick_round ?? '?'} Pick`;
    }
    return compactName(a.full_name, 15);
  });
  const extra = side.assets_received.length - 2;
  if (extra > 0) parts.push(`+${extra} more`);
  if (side.faab_received > 0) parts.push(`$${side.faab_received} FAAB`);
  return parts.length > 0 ? parts.join(', ') : 'No assets';
}
</script>

<template>
  <section
    v-if="selectedNode || selectedEdge"
    class="rounded-2xl border border-slate-800/90 bg-slate-900/80 backdrop-blur-sm overflow-hidden"
    :class="compact ? 'max-h-[36vh] flex flex-col' : ''"
  >
    <!-- Inspector Header -->
    <header
      class="px-3.5 border-b border-slate-800/80 flex items-start justify-between gap-2 shrink-0"
      :class="compact ? 'py-2' : 'py-3'"
    >
      <!-- Corridor Header -->
      <div v-if="selectedEdge" class="min-w-0 flex-1" :class="compact ? 'space-y-1' : 'space-y-2'">
        <div class="flex items-center gap-2 min-w-0">
          <div class="flex items-center -space-x-2 shrink-0">
            <TeamAvatar
              :src="selectedEdge.source.avatarUrl"
              :name="selectedEdge.source.teamName || selectedEdge.source.name"
              :size="compact ? 'xs' : 'sm'"
              rounded="full"
            />
            <TeamAvatar
              :src="selectedEdge.target.avatarUrl"
              :name="selectedEdge.target.teamName || selectedEdge.target.name"
              :size="compact ? 'xs' : 'sm'"
              rounded="full"
            />
          </div>
          <div class="min-w-0 flex-1">
            <h3 class="text-xs sm:text-sm font-bold text-slate-100 flex items-center gap-1.5 min-w-0">
              <span class="truncate">{{ selectedEdge.source.teamName || selectedEdge.source.name }}</span>
              <ArrowLeftRight class="w-3.5 h-3.5 text-emerald-400 shrink-0" />
              <span class="truncate">{{ selectedEdge.target.teamName || selectedEdge.target.name }}</span>
            </h3>
            <p v-if="!compact" class="text-[11px] text-slate-400 truncate">
              {{ selectedEdge.source.name }} &amp; {{ selectedEdge.target.name }}
            </p>
          </div>
        </div>

        <!-- Compact single-line stats for fullscreen docked mode -->
        <p v-if="compact" class="text-[11px] font-mono tabular-nums text-slate-400 truncate">
          <span class="text-slate-200 font-semibold">{{ selectedEdge.tradeCount }} {{ selectedEdge.tradeCount === 1 ? 'trade' : 'trades' }}</span>
          · {{ selectedEdge.totalAssetsExchanged }} assets
          <template v-if="edgeStarterSummary">
            · <span class="font-semibold" :class="edgeStarterSummary.tone">{{ edgeStarterSummary.shortLabel }}</span>
          </template>
        </p>

        <!-- Full stat pills for inline mode -->
        <div v-else class="flex items-center gap-2 flex-wrap text-[11px] font-mono tabular-nums">
          <span class="px-2 py-0.5 rounded-md bg-slate-800/90 border border-slate-700/70 text-slate-200 font-semibold">
            {{ selectedEdge.tradeCount }} {{ selectedEdge.tradeCount === 1 ? 'trade' : 'trades' }}
          </span>
          <span class="px-2 py-0.5 rounded-md bg-slate-800/60 border border-slate-800 text-slate-400">
            {{ selectedEdge.totalAssetsExchanged }} assets
          </span>
          <span
            v-if="edgeStarterSummary"
            class="px-2 py-0.5 rounded-md bg-slate-950/70 border border-slate-800 font-semibold"
            :class="edgeStarterSummary.tone"
          >
            {{ edgeStarterSummary.label }}
          </span>
        </div>
      </div>

      <!-- Manager Header -->
      <div v-else-if="selectedNode" class="min-w-0 flex-1" :class="compact ? 'space-y-1' : 'space-y-2'">
        <div class="flex items-center gap-2 min-w-0">
          <TeamAvatar
            :src="selectedNode.avatarUrl"
            :name="selectedNode.teamName || selectedNode.name"
            :size="compact ? 'xs' : 'sm'"
            rounded="full"
          />
          <div class="min-w-0 flex-1">
            <div class="flex items-center gap-1.5 min-w-0">
              <h3 class="text-xs sm:text-sm font-bold text-slate-100 truncate">
                {{ selectedNode.teamName || selectedNode.name }}
              </h3>
              <span
                v-if="isAllTime && !selectedNode.isActive"
                class="text-[9px] font-mono font-bold uppercase px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700/70 shrink-0"
              >
                Inactive
              </span>
            </div>
            <p v-if="!compact" class="text-[11px] text-slate-400 truncate">{{ selectedNode.name }}</p>
          </div>
        </div>

        <!-- Compact single-line stats for fullscreen docked mode -->
        <p v-if="compact" class="text-[11px] font-mono tabular-nums text-slate-400 truncate">
          <span class="text-slate-200 font-semibold">{{ trades.length }} {{ trades.length === 1 ? 'trade' : 'trades' }}</span>
          · {{ selectedNode.partnerIds.size }} {{ selectedNode.partnerIds.size === 1 ? 'partner' : 'partners' }}
          · <span class="font-semibold" :class="signedClass(selectedNode.netStarterPoints)">{{ signed(selectedNode.netStarterPoints) }} net start</span>
        </p>

        <!-- Full stat pills for inline mode -->
        <div v-else class="flex items-center gap-2 flex-wrap text-[11px] font-mono tabular-nums">
          <span class="px-2 py-0.5 rounded-md bg-slate-800/90 border border-slate-700/70 text-slate-200 font-semibold">
            {{ trades.length }} {{ trades.length === 1 ? 'trade' : 'trades' }}
          </span>
          <span class="px-2 py-0.5 rounded-md bg-slate-800/60 border border-slate-800 text-slate-400">
            {{ selectedNode.partnerIds.size }} {{ selectedNode.partnerIds.size === 1 ? 'partner' : 'partners' }}
          </span>
          <span
            class="px-2 py-0.5 rounded-md bg-slate-950/70 border border-slate-800 font-semibold"
            :class="signedClass(selectedNode.netStarterPoints)"
          >
            {{ signed(selectedNode.netStarterPoints) }} net starter pts
          </span>
        </div>
      </div>

      <!-- Close Button (44x44 touch target) -->
      <button
        type="button"
        aria-label="Close inspector"
        class="w-11 h-11 -mr-1.5 -my-1 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800/80 flex items-center justify-center transition-colors cursor-pointer shrink-0"
        @click="emit('clear')"
      >
        <X class="w-4 h-4" />
      </button>
    </header>

    <!-- Clickable Trades List -->
    <div
      class="divide-y divide-slate-800/70"
      :class="compact ? 'overflow-y-auto flex-1 min-h-0' : ''"
    >
      <button
        v-for="trade in trades"
        :key="trade.trade_id"
        type="button"
        class="w-full text-left px-3.5 hover:bg-slate-800/40 transition-colors cursor-pointer group flex items-center justify-between gap-3"
        :class="compact ? 'py-2' : 'py-3'"
        @click="emit('select-trade', trade)"
      >
        <div class="min-w-0 flex-1 space-y-1">
          <div class="flex items-center gap-2 text-[11px] font-mono tabular-nums flex-wrap">
            <span class="text-slate-400 font-semibold">
              {{ trade.season_year }}<span v-if="trade.week != null"> · {{ weekLabel(trade.week) }}</span>
            </span>
            <span class="text-slate-500 truncate">{{ trade.verdict_label }}</span>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-1.5 sm:gap-3">
            <div
              v-for="(side, idx) in trade.sides.slice(0, 2)"
              :key="side.team_id"
              class="flex items-center gap-2 min-w-0"
            >
              <span
                class="w-7 h-6 rounded-md text-[11px] font-mono font-bold flex items-center justify-center shrink-0"
                :class="gradeTileClass(side.grade)"
              >
                {{ side.grade }}
              </span>
              <div class="min-w-0 flex-1">
                <div class="flex items-center justify-between gap-1.5">
                  <span
                    class="text-xs font-semibold truncate"
                    :class="idx === 0 ? 'text-emerald-200' : 'text-sky-200'"
                  >
                    {{ side.team_name || side.manager_name }}
                  </span>
                  <span class="text-[10px] font-mono tabular-nums text-slate-400 shrink-0">
                    {{ side.total_starter_points_gained.toFixed(1) }} start
                  </span>
                </div>
                <p class="text-[11px] text-slate-400 truncate">Got: {{ summarizeReceived(side) }}</p>
              </div>
            </div>
          </div>
        </div>

        <ChevronRight class="w-4 h-4 text-slate-600 group-hover:text-slate-200 group-hover:translate-x-0.5 transition shrink-0" />
      </button>

      <p v-if="trades.length === 0" class="px-4 py-5 text-xs text-slate-500 text-center italic">
        No trade records match this selection.
      </p>
    </div>
  </section>
</template>
