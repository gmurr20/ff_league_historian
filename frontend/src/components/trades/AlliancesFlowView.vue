<script setup lang="ts">
import { ref, computed, toRef, watch, onMounted, onUnmounted } from 'vue';
import type { TopTradePartner, TradeDetail } from '@/types/api';
import { useLeagueMeta } from '@/composables/useLeagueMeta';
import { weekLabel } from '@/components/trades/tradeUi';
import { useAllianceGraph, makeAllianceKey } from './composables/useAllianceGraph';
import { useTradeReplay, type ReplaySpeed } from './composables/useTradeReplay';
import AllianceDiagramCanvas from './AllianceDiagramCanvas.vue';
import AllianceInspectorPanel from './AllianceInspectorPanel.vue';
import TradePartnerAllianceCard from './TradePartnerAllianceCard.vue';
import {
  Play,
  Pause,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  RotateCcw,
  ExternalLink,
  Info,
  X,
} from 'lucide-vue-next';

const props = defineProps<{
  partners: TopTradePartner[];
  trades: TradeDetail[];
  seasonLabel: string;
  isAllTime: boolean;
}>();

const emit = defineEmits<{
  (e: 'select-trade', trade: TradeDetail): void;
}>();

const { isManagerActive } = useLeagueMeta();

// Track mobile portrait viewport for compact layout scaling
const isCompactMobile = ref(
  typeof window !== 'undefined' ? window.innerWidth < 640 : false
);
let mediaQuery: MediaQueryList | null = null;
function handleMediaChange(e: MediaQueryListEvent) {
  isCompactMobile.value = e.matches;
}

onMounted(() => {
  if (typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
    mediaQuery = window.matchMedia('(max-width: 639px)');
    isCompactMobile.value = mediaQuery.matches;
    mediaQuery.addEventListener('change', handleMediaChange);
  }
});

const {
  nodes,
  edges,
  nodeMap,
  bounds,
  visiblePartners,
  inactiveCount,
  showInactive,
  hasCustomLayout,
  layoutVersion,
  setNodePosition,
  resetLayout,
} = useAllianceGraph(
  toRef(props, 'partners'),
  toRef(props, 'trades'),
  toRef(props, 'isAllTime'),
  isCompactMobile
);

const {
  chronologicalTrades,
  activeTrade,
  currentIndex,
  isPlaying,
  isReplayActive,
  progress,
  speed,
  speedShortLabel,
  animKey,
  activeNodeA,
  activeNodeB,
  activeEdgeKey,
  activeTokens,
  togglePlay,
  prevTrade,
  nextTrade,
  goToTrade,
  disengage,
  resetPlayback,
  setSpeed,
  cycleSpeed,
} = useTradeReplay(toRef(props, 'trades'), toRef(props, 'isAllTime'), nodeMap);

const selectedManagerId = ref<number | null>(null);
const selectedEdgeKey = ref<string | null>(null);
const isFullscreen = ref(false);

const selectedNode = computed(() =>
  selectedManagerId.value != null ? nodeMap.value.get(selectedManagerId.value) ?? null : null
);
const selectedEdge = computed(() =>
  selectedEdgeKey.value != null ? edges.value.find((e) => e.key === selectedEdgeKey.value) ?? null : null
);

const inspectedTrades = computed<TradeDetail[]>(() => {
  if (selectedEdgeKey.value != null) {
    const [a, b] = selectedEdgeKey.value.split('-').map(Number);
    return props.trades.filter(
      (t) => t.sides.some((s) => s.manager_id === a) && t.sides.some((s) => s.manager_id === b)
    );
  }
  if (selectedManagerId.value != null) {
    return props.trades.filter((t) => t.sides.some((s) => s.manager_id === selectedManagerId.value));
  }
  return [];
});

const hasGraphData = computed(() => nodes.value.length > 0);
const showReplayBar = computed(() => !props.isAllTime && chronologicalTrades.value.length > 0);

function handleSelectNode(nodeId: number) {
  if (isReplayActive.value) disengage();
  selectedManagerId.value = selectedManagerId.value === nodeId ? null : nodeId;
  selectedEdgeKey.value = null;
}

function handleSelectEdge(edgeKey: string) {
  if (isReplayActive.value) disengage();
  selectedEdgeKey.value = selectedEdgeKey.value === edgeKey ? null : edgeKey;
  selectedManagerId.value = null;
}

function clearSelection() {
  selectedManagerId.value = null;
  selectedEdgeKey.value = null;
}

function handleOpenTrade(trade: TradeDetail) {
  isFullscreen.value = false;
  emit('select-trade', trade);
}

function handleEscapeKey(e: KeyboardEvent) {
  if (e.key === 'Escape' && isFullscreen.value) isFullscreen.value = false;
}

watch(isFullscreen, (open) => {
  if (typeof window === 'undefined') return;
  document.body.style.overflow = open ? 'hidden' : '';
  if (open) window.addEventListener('keydown', handleEscapeKey);
  else window.removeEventListener('keydown', handleEscapeKey);
});

watch(() => [props.seasonLabel, props.isAllTime], clearSelection);

onUnmounted(() => {
  mediaQuery?.removeEventListener('change', handleMediaChange);
  if (typeof window !== 'undefined') {
    document.body.style.overflow = '';
    window.removeEventListener('keydown', handleEscapeKey);
  }
});

const speedOptions: { value: ReplaySpeed; label: string }[] = [
  { value: 'slow', label: 'Slow' },
  { value: 'normal', label: 'Normal' },
  { value: 'fast', label: 'Fast' },
];
</script>

<template>
  <div class="space-y-4">
    <!-- DIAGRAM CARD -->
    <div v-if="hasGraphData" class="rounded-2xl border border-slate-800/80 bg-slate-900/40 overflow-hidden">
      <!-- Compact 2-Row Single-Season Replay Bar (hidden in All-Time; all 44px touch targets) -->
      <div v-if="showReplayBar" class="border-b border-slate-800/80 bg-slate-950/50">
        <div class="h-1 bg-slate-800/70 overflow-hidden">
          <div class="h-full bg-emerald-500 transition-all duration-75" :style="{ width: `${isPlaying ? progress : 0}%` }" />
        </div>
        <div class="px-2.5 sm:px-4 py-2 space-y-1.5">
          <!-- Row 1: Play + Step Controls + Speed -->
          <div class="flex items-center justify-between gap-1.5">
            <div class="flex items-center gap-1.5">
              <button
                type="button"
                class="min-h-[44px] px-3 sm:px-3.5 rounded-xl text-xs font-bold transition-colors cursor-pointer flex items-center gap-1.5 shrink-0"
                :class="isPlaying ? 'bg-amber-500 text-slate-950 hover:bg-amber-400' : 'bg-emerald-600 text-white hover:bg-emerald-500'"
                @click="togglePlay"
              >
                <Pause v-if="isPlaying" class="w-3.5 h-3.5 fill-current" />
                <Play v-else class="w-3.5 h-3.5 fill-current" />
                <span class="sm:hidden">{{ isPlaying ? 'Pause' : 'Replay' }}</span>
                <span class="hidden sm:inline">{{ isPlaying ? 'Pause' : 'Replay Season' }}</span>
              </button>
              <button type="button" aria-label="Previous trade" class="w-11 h-11 rounded-xl text-slate-300 hover:text-white bg-slate-900 hover:bg-slate-800 border border-slate-800 flex items-center justify-center cursor-pointer shrink-0" @click="prevTrade">
                <ChevronLeft class="w-4 h-4" />
              </button>
              <button type="button" aria-label="Next trade" class="w-11 h-11 rounded-xl text-slate-300 hover:text-white bg-slate-900 hover:bg-slate-800 border border-slate-800 flex items-center justify-center cursor-pointer shrink-0" @click="nextTrade">
                <ChevronRight class="w-4 h-4" />
              </button>
              <button type="button" aria-label="Reset replay" class="w-11 h-11 rounded-xl text-slate-300 hover:text-white bg-slate-900 hover:bg-slate-800 border border-slate-800 flex items-center justify-center cursor-pointer shrink-0" @click="resetPlayback">
                <RotateCcw class="w-3.5 h-3.5" />
              </button>
            </div>

            <!-- Mobile: Single 44px cycle speed button -->
            <button
              type="button"
              :aria-label="`Replay speed ${speedShortLabel}, tap to change`"
              class="sm:hidden min-w-[44px] min-h-[44px] px-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-xs font-mono font-bold text-slate-200 flex items-center justify-center cursor-pointer shrink-0"
              @click="cycleSpeed"
            >
              {{ speedShortLabel }}
            </button>

            <!-- Desktop: Segmented Slow | Normal | Fast (44px tall) -->
            <div class="hidden sm:inline-flex items-center rounded-xl bg-slate-900 border border-slate-800 p-0.5 text-xs font-mono font-bold">
              <button
                v-for="opt in speedOptions"
                :key="opt.value"
                type="button"
                class="min-h-[40px] px-2.5 rounded-lg transition-colors cursor-pointer"
                :class="speed === opt.value ? 'bg-slate-700 text-white' : 'text-slate-400 hover:text-slate-200'"
                @click="setSpeed(opt.value)"
              >
                {{ opt.label }}
              </button>
            </div>
          </div>

          <!-- Row 2: Trade Jump Picker + 44px Breakdown Chip -->
          <div class="flex items-center justify-between gap-2 text-xs border-t border-slate-800/70 pt-1">
            <label class="relative min-h-[44px] flex items-center gap-1.5 font-mono text-slate-300 font-bold cursor-pointer min-w-0 pr-2">
              <span class="text-slate-500">Trade</span>
              <span class="text-emerald-400 tabular-nums">{{ currentIndex + 1 }}/{{ chronologicalTrades.length }}</span>
              <span v-if="activeTrade?.week != null" class="text-slate-400 font-normal">· {{ weekLabel(activeTrade.week) }}</span>
              <ChevronDown class="w-3.5 h-3.5 text-slate-500 shrink-0" />
              <select
                aria-label="Jump to trade in replay"
                class="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                :value="currentIndex"
                @change="goToTrade(Number(($event.target as HTMLSelectElement).value))"
              >
                <option v-for="(t, idx) in chronologicalTrades" :key="t.trade_id" :value="idx">
                  #{{ idx + 1 }} ({{ weekLabel(t.week) }}) – {{ t.sides[0]?.team_name }} ⇄ {{ t.sides[1]?.team_name }}
                </option>
              </select>
            </label>
            <button
              v-if="activeTrade"
              type="button"
              class="min-h-[44px] px-2.5 rounded-xl bg-slate-900/70 hover:bg-slate-800 border border-slate-800/80 text-xs font-semibold text-emerald-400 hover:text-emerald-300 flex items-center gap-1.5 shrink-0 cursor-pointer transition-colors"
              @click="handleOpenTrade(activeTrade)"
            >
              <span>Breakdown</span>
              <ExternalLink class="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>

      <!-- Single Interactive Canvas (inline or teleported fullscreen modal) -->
      <Teleport to="body" :disabled="!isFullscreen">
        <div
          :class="isFullscreen ? 'fixed inset-0 z-50 bg-slate-950/95 backdrop-blur-md flex flex-col gap-2 p-2.5 sm:p-4' : ''"
          :style="isFullscreen ? { height: '100dvh', paddingTop: 'max(0.625rem, env(safe-area-inset-top))', paddingBottom: 'max(0.625rem, env(safe-area-inset-bottom))' } : undefined"
        >
          <div v-if="isFullscreen" class="flex items-center justify-between gap-2 px-1 shrink-0">
            <div class="min-w-0">
              <h2 class="text-sm font-bold text-slate-100 truncate">Trade Alliances Map · {{ seasonLabel }}</h2>
              <p class="text-[11px] text-slate-400 truncate">Drag to rearrange · Tap to inspect</p>
            </div>
            <button
              type="button"
              aria-label="Close fullscreen map"
              class="w-11 h-11 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-slate-200 hover:text-white flex items-center justify-center cursor-pointer shrink-0"
              @click="isFullscreen = false"
            >
              <X class="w-5 h-5" />
            </button>
          </div>

          <AllianceDiagramCanvas
            :nodes="nodes"
            :edges="edges"
            :bounds="bounds"
            :layout-version="layoutVersion"
            :has-custom-layout="hasCustomLayout"
            :is-all-time="isAllTime"
            :selected-manager-id="selectedManagerId"
            :selected-edge-key="selectedEdgeKey"
            :active-node-a-id="activeNodeA?.id ?? null"
            :active-node-b-id="activeNodeB?.id ?? null"
            :active-edge-key="activeEdgeKey"
            :replay-tokens="activeTokens"
            :replay-anim-key="animKey"
            :is-replay-active="isReplayActive"
            :show-inactive="showInactive"
            :inactive-count="inactiveCount"
            :is-fullscreen="isFullscreen"
            @move-node="setNodePosition"
            @select-node="handleSelectNode"
            @select-edge="handleSelectEdge"
            @clear-selection="clearSelection"
            @reset-layout="resetLayout"
            @toggle-inactive="showInactive = !showInactive"
            @toggle-fullscreen="isFullscreen = !isFullscreen"
          />

          <AllianceInspectorPanel
            v-if="isFullscreen && (selectedNode || selectedEdge)"
            :selected-node="selectedNode"
            :selected-edge="selectedEdge"
            :trades="inspectedTrades"
            :is-all-time="isAllTime"
            :compact="true"
            @clear="clearSelection"
            @select-trade="handleOpenTrade"
          />
        </div>
      </Teleport>
    </div>

    <!-- EMPTY STATE -->
    <div v-else class="rounded-2xl border border-slate-800/80 py-12 px-6 text-center space-y-2">
      <div class="w-10 h-10 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-center mx-auto text-slate-500">
        <Info class="w-5 h-5" />
      </div>
      <h4 class="text-sm font-semibold text-slate-200">No trades to visualize</h4>
      <p class="text-xs text-slate-500 max-w-sm mx-auto">No completed trades in {{ seasonLabel.toLowerCase() }}.</p>
    </div>

    <!-- INLINE INSPECTOR PANEL -->
    <AllianceInspectorPanel
      v-if="!isFullscreen && (selectedNode || selectedEdge)"
      :selected-node="selectedNode"
      :selected-edge="selectedEdge"
      :trades="inspectedTrades"
      :is-all-time="isAllTime"
      @clear="clearSelection"
      @select-trade="handleOpenTrade"
    />

    <!-- FREQUENT TRADE PARTNERS GRID -->
    <section v-if="hasGraphData" class="space-y-3">
      <div class="flex items-baseline justify-between gap-2 px-0.5">
        <h3 class="text-[11px] font-bold uppercase tracking-wider text-slate-400">
          Frequent Trade Partners ({{ visiblePartners.length }})
        </h3>
        <span class="text-[11px] text-slate-500">Tap to highlight corridor</span>
      </div>
      <div v-if="visiblePartners.length > 0" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        <TradePartnerAllianceCard
          v-for="(partner, idx) in visiblePartners"
          :key="`${partner.manager_a_id}-${partner.manager_b_id}`"
          :partner="partner"
          :rank="idx + 1"
          :selected="selectedEdgeKey === makeAllianceKey(partner.manager_a_id, partner.manager_b_id)"
          :is-inactive-a="isAllTime && !isManagerActive(partner.manager_a_id)"
          :is-inactive-b="isAllTime && !isManagerActive(partner.manager_b_id)"
          @select="handleSelectEdge(makeAllianceKey($event.manager_a_id, $event.manager_b_id))"
        />
      </div>
      <p v-else class="text-xs text-slate-500 italic py-4 text-center">No partner alliances in this view.</p>
    </section>
  </div>
</template>
