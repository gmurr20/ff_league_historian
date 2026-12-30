<script setup lang="ts">
import { ref, computed, watch, nextTick, type ComponentPublicInstance } from 'vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import { positionTextClass } from '@/components/trades/tradeUi';
import { useDiagramCanvas, type GraphBounds } from './composables/useDiagramCanvas';
import type { AllianceNode, AllianceEdge } from './composables/useAllianceGraph';
import type { ReplayToken } from './composables/useTradeReplay';
import {
  Plus,
  Minus,
  Maximize2,
  Minimize2,
  RotateCcw,
  Scan,
  Eye,
  EyeOff,
  Ticket,
} from 'lucide-vue-next';

let canvasInstanceCounter = 0;

const props = defineProps<{
  nodes: AllianceNode[];
  edges: AllianceEdge[];
  bounds: GraphBounds;
  layoutVersion: number;
  hasCustomLayout: boolean;
  isAllTime: boolean;
  selectedManagerId: number | null;
  selectedEdgeKey: string | null;
  activeNodeAId: number | null;
  activeNodeBId: number | null;
  activeEdgeKey: string | null;
  replayTokens: ReplayToken[];
  replayAnimKey: number;
  isReplayActive: boolean;
  showInactive: boolean;
  inactiveCount: number;
  isFullscreen: boolean;
}>();

const emit = defineEmits<{
  (e: 'move-node', nodeId: number, x: number, y: number): void;
  (e: 'select-node', nodeId: number): void;
  (e: 'select-edge', edgeKey: string): void;
  (e: 'clear-selection'): void;
  (e: 'reset-layout'): void;
  (e: 'toggle-inactive'): void;
  (e: 'toggle-fullscreen'): void;
}>();

const uid = `alliance-canvas-${++canvasInstanceCounter}`;
const dotPatternId = `${uid}-dots`;
const glowFilterId = `${uid}-glow`;
const avatarClipId = `${uid}-avatar-clip`;

const svgRef = ref<SVGSVGElement | null>(null);
const hoveredNodeId = ref<number | null>(null);
const hoveredEdgeKey = ref<string | null>(null);
const failedAvatars = ref<Record<number, boolean>>({});
const hasInteracted = ref(false);

const posLookup = computed(() => new Map(props.nodes.map((n) => [n.id, { x: n.x, y: n.y }])));
const boundsRef = computed(() => props.bounds);
const preserveHeightResize = computed(() => props.isFullscreen);

const {
  transform,
  zoomPercent,
  draggingNodeId,
  isPanning,
  fitToView,
  zoomIn,
  zoomOut,
  bindNodeDrag,
  shouldIgnoreClick,
} = useDiagramCanvas({
  svgRef,
  bounds: boundsRef,
  preserveOnHeightResize: preserveHeightResize,
  getNodePosition: (id) => posLookup.value.get(id),
  onNodeMove: (id, x, y) => emit('move-node', id, x, y),
  onNodeClick: (id) => emit('select-node', id),
  onBackgroundClick: () => emit('clear-selection'),
  onUserInteract: () => {
    hasInteracted.value = true;
  },
});

watch(() => props.layoutVersion, () => nextTick(() => fitToView(true)));
watch(() => props.isFullscreen, () => requestAnimationFrame(() => fitToView(false)));

const worldTransform = computed(
  () => `translate(${transform.value.x}, ${transform.value.y}) scale(${transform.value.k})`
);

// Keep replay pills readable (>= ~85% visual size) even when zoomed out on 375px portrait
const tokenScaleFactor = computed(() => {
  const k = Math.max(transform.value.k, 0.35);
  return Math.max(1, 0.88 / k);
});

const htmlWorldStyle = computed(() => ({
  transform: `translate3d(${transform.value.x}px, ${transform.value.y}px, 0) scale(${transform.value.k})`,
  transformOrigin: '0 0',
  '--tokenScale': tokenScaleFactor.value.toFixed(3),
}));

function handleNodeRef(nodeId: number, el: Element | ComponentPublicInstance | null) {
  bindNodeDrag(nodeId, el instanceof SVGGElement ? el : null);
}

function handleEdgeClick(edgeKey: string) {
  if (shouldIgnoreClick()) return;
  hasInteracted.value = true;
  emit('select-edge', edgeKey);
}

function resolveAvatarUrl(url: string | null): string | null {
  if (!url) return null;
  const baseUrl = import.meta.env.VITE_API_BASE_URL || '';
  return url.startsWith('/api/') && baseUrl ? `${baseUrl}${url}` : url;
}

function initialsFor(name: string): string {
  const words = (name || '').trim().split(/\s+/).filter(Boolean);
  if (words.length >= 2) return `${words[0][0]}${words[1][0]}`.toUpperCase();
  return (words[0] || '??').slice(0, 2).toUpperCase();
}

function shortLabel(name: string): string {
  return name.length > 16 ? `${name.slice(0, 14)}…` : name;
}

function isNodeHighlighted(node: AllianceNode): boolean {
  if (props.isReplayActive && !props.isAllTime && props.activeNodeAId != null && props.activeNodeBId != null) {
    return node.id === props.activeNodeAId || node.id === props.activeNodeBId;
  }
  if (props.selectedManagerId != null) {
    if (node.id === props.selectedManagerId) return true;
    return props.nodes.find((n) => n.id === props.selectedManagerId)?.partnerIds.has(node.id) ?? false;
  }
  if (props.selectedEdgeKey != null) {
    const edge = props.edges.find((e) => e.key === props.selectedEdgeKey);
    return edge ? edge.sourceId === node.id || edge.targetId === node.id : false;
  }
  return true;
}

function isEdgeHighlighted(edge: AllianceEdge): boolean {
  if (props.isReplayActive && !props.isAllTime && props.activeEdgeKey) return edge.key === props.activeEdgeKey;
  if (props.selectedEdgeKey != null) return edge.key === props.selectedEdgeKey;
  if (props.selectedManagerId != null) {
    return edge.sourceId === props.selectedManagerId || edge.targetId === props.selectedManagerId;
  }
  return true;
}

function edgeColor(edge: AllianceEdge): string {
  if (props.activeEdgeKey === edge.key) return '#10b981';
  if (props.selectedEdgeKey === edge.key) return '#34d399';
  if (hoveredEdgeKey.value === edge.key) return '#38bdf8';
  if (props.isAllTime && (!edge.source.isActive || !edge.target.isActive)) return '#475569';
  return '#6366f1';
}

function isEdgeEmphasized(edge: AllianceEdge): boolean {
  return props.activeEdgeKey === edge.key || props.selectedEdgeKey === edge.key;
}

function isNodeEmphasized(node: AllianceNode): boolean {
  return (
    props.selectedManagerId === node.id ||
    draggingNodeId.value === node.id ||
    props.activeNodeAId === node.id ||
    props.activeNodeBId === node.id
  );
}

function nodeRingColor(node: AllianceNode): string {
  if (props.activeNodeAId === node.id) return '#10b981';
  if (props.activeNodeBId === node.id) return '#38bdf8';
  if (props.selectedManagerId === node.id || draggingNodeId.value === node.id) return '#34d399';
  if (hoveredNodeId.value === node.id) return '#38bdf8';
  if (props.isAllTime && !node.isActive) return '#334155';
  return '#4f46e5';
}

function nodeOpacityClass(node: AllianceNode): string {
  if (!isNodeHighlighted(node)) return 'opacity-20';
  if (props.isAllTime && !node.isActive && !isNodeEmphasized(node) && hoveredNodeId.value !== node.id) {
    return 'opacity-55';
  }
  return 'opacity-100';
}
</script>

<template>
  <div
    class="relative w-full overflow-hidden bg-[#070b13] select-none"
    :class="isFullscreen ? 'flex-1 min-h-0 h-full rounded-xl border border-slate-800/80' : 'h-[370px] sm:h-[430px] lg:h-[465px]'"
  >
    <svg
      ref="svgRef"
      class="w-full h-full block touch-none"
      :class="isPanning ? 'cursor-grabbing' : 'cursor-grab'"
      role="img"
      aria-label="Interactive league trade alliances diagram"
    >
      <defs>
        <pattern
          :id="dotPatternId"
          width="28"
          height="28"
          patternUnits="userSpaceOnUse"
          :patternTransform="worldTransform"
        >
          <circle cx="1.5" cy="1.5" r="1.2" fill="#1e293b" fill-opacity="0.8" />
        </pattern>
        <filter :id="glowFilterId" x="-40%" y="-40%" width="180%" height="180%">
          <feGaussianBlur stdDeviation="4.5" result="blur" />
          <feMerge>
            <feMergeNode in="blur" />
            <feMergeNode in="SourceGraphic" />
          </feMerge>
        </filter>
        <clipPath :id="avatarClipId"><circle cx="0" cy="0" r="25" /></clipPath>
      </defs>

      <!-- Panning/Zooming Stadium Dot Grid -->
      <rect width="100%" height="100%" :fill="`url(#${dotPatternId})`" class="pointer-events-none" />

      <g :transform="worldTransform">
        <!-- Layer 1: Curved Edge Paths -->
        <g>
          <g
            v-for="edge in edges"
            :key="edge.key"
            :data-edge-key="edge.key"
            class="cursor-pointer transition-opacity duration-200"
            :class="isEdgeHighlighted(edge) ? 'opacity-100' : 'opacity-20'"
            @click.stop="handleEdgeClick(edge.key)"
            @mouseenter="hoveredEdgeKey = edge.key"
            @mouseleave="hoveredEdgeKey = null"
          >
            <path
              :d="edge.pathD"
              fill="none"
              :stroke="edgeColor(edge)"
              :stroke-width="edge.strokeWidth * 2.4"
              stroke-linecap="round"
              :stroke-opacity="isEdgeEmphasized(edge) ? 0.42 : hoveredEdgeKey === edge.key ? 0.3 : 0.1"
              :filter="isEdgeEmphasized(edge) ? `url(#${glowFilterId})` : undefined"
            />
            <path
              :d="edge.pathD"
              fill="none"
              :stroke="edgeColor(edge)"
              :stroke-width="edge.strokeWidth"
              stroke-linecap="round"
              :stroke-opacity="isEdgeEmphasized(edge) || hoveredEdgeKey === edge.key ? 0.95 : Math.min(0.82, 0.48 + edge.tradeCount * 0.1)"
            />
            <path :d="edge.pathD" fill="none" stroke="transparent" stroke-width="28" />
          </g>
        </g>

        <!-- Layer 2: Draggable Manager Nodes -->
        <g>
          <g
            v-for="node in nodes"
            :key="node.id"
            :ref="(el) => handleNodeRef(node.id, el)"
            :data-node-id="node.id"
            :transform="`translate(${node.x}, ${node.y})`"
            role="button"
            tabindex="0"
            :aria-label="`${node.teamName || node.name}, ${node.totalTrades} ${node.totalTrades === 1 ? 'trade' : 'trades'}`"
            class="outline-none transition-opacity duration-200"
            :class="[draggingNodeId === node.id ? 'cursor-grabbing' : 'cursor-grab', nodeOpacityClass(node)]"
            @mouseenter="hoveredNodeId = node.id"
            @mouseleave="hoveredNodeId = null"
            @keydown.enter.prevent="emit('select-node', node.id)"
            @keydown.space.prevent="emit('select-node', node.id)"
          >
            <circle
              cx="0"
              cy="0"
              r="31"
              fill="none"
              :stroke="nodeRingColor(node)"
              :stroke-width="isNodeEmphasized(node) ? 3.2 : 2.2"
              :stroke-opacity="isNodeEmphasized(node) || hoveredNodeId === node.id ? 0.95 : 0.45"
              :filter="isNodeEmphasized(node) ? `url(#${glowFilterId})` : undefined"
            />
            <circle cx="0" cy="0" r="26" fill="#111827" stroke="#0f172a" stroke-width="2" />
            <image
              v-if="resolveAvatarUrl(node.avatarUrl) && !failedAvatars[node.id]"
              :href="resolveAvatarUrl(node.avatarUrl)!"
              x="-26"
              y="-26"
              width="52"
              height="52"
              preserveAspectRatio="xMidYMid slice"
              :clip-path="`url(#${avatarClipId})`"
              :style="isAllTime && !node.isActive && !isNodeEmphasized(node) ? 'filter: grayscale(80%); opacity: 0.7;' : ''"
              @error="failedAvatars[node.id] = true"
            />
            <text
              v-else
              x="0"
              y="0"
              text-anchor="middle"
              dominant-baseline="central"
              class="font-mono text-[13px] font-black fill-slate-200 pointer-events-none select-none"
            >
              {{ initialsFor(node.teamName || node.name) }}
            </text>

            <g transform="translate(21, -21)">
              <circle
                cx="0"
                cy="0"
                r="11"
                :fill="activeNodeAId === node.id || selectedManagerId === node.id ? '#059669' : '#4f46e5'"
                stroke="#070b13"
                stroke-width="2"
              />
              <text
                x="0"
                y="0"
                text-anchor="middle"
                dominant-baseline="central"
                class="font-mono text-[10.5px] font-bold fill-white pointer-events-none select-none"
              >
                {{ node.totalTrades }}
              </text>
            </g>

            <g transform="translate(0, 44)">
              <rect
                x="-76"
                :y="isAllTime && !node.isActive ? -15 : -13"
                width="152"
                :height="isAllTime && !node.isActive ? 32 : 26"
                rx="8"
                fill="#0b1120"
                fill-opacity="0.95"
                :stroke="nodeRingColor(node)"
                :stroke-width="isNodeEmphasized(node) ? 1.8 : 1.1"
                stroke-opacity="0.75"
              />
              <text
                x="0"
                :y="isAllTime && !node.isActive ? -4 : 0"
                text-anchor="middle"
                dominant-baseline="central"
                class="font-sans text-[13px] font-bold tracking-tight pointer-events-none select-none"
                :class="isAllTime && !node.isActive ? 'fill-slate-400' : 'fill-slate-100'"
              >
                {{ shortLabel(node.teamName || node.name) }}
              </text>
              <text
                v-if="isAllTime && !node.isActive"
                x="0"
                y="9"
                text-anchor="middle"
                dominant-baseline="central"
                class="font-mono text-[8.5px] font-bold uppercase tracking-widest fill-slate-500 pointer-events-none select-none"
              >
                Inactive
              </text>
            </g>
          </g>
        </g>

        <!-- Layer 3: Top-Layer Edge Count Pills (never clip behind node nameplates) -->
        <g>
          <g
            v-for="edge in edges"
            :key="`pill-${edge.key}`"
            :data-edge-key="edge.key"
            :transform="`translate(${edge.midX}, ${edge.midY})`"
            class="cursor-pointer transition-opacity duration-200"
            :class="isEdgeHighlighted(edge) ? 'opacity-100' : 'opacity-20'"
            @click.stop="handleEdgeClick(edge.key)"
            @mouseenter="hoveredEdgeKey = edge.key"
            @mouseleave="hoveredEdgeKey = null"
          >
            <circle cx="0" cy="0" :r="isEdgeEmphasized(edge) ? 15.5 : 13.5" fill="#070b13" fill-opacity="0.88" />
            <circle
              cx="0"
              cy="0"
              :r="isEdgeEmphasized(edge) ? 13 : 11.5"
              :fill="activeEdgeKey === edge.key ? '#064e3b' : '#0b1222'"
              :stroke="edgeColor(edge)"
              :stroke-width="isEdgeEmphasized(edge) ? 2.2 : 1.6"
            />
            <text
              x="0"
              y="0"
              text-anchor="middle"
              dominant-baseline="central"
              class="font-mono text-[12px] font-black pointer-events-none select-none"
              :class="activeEdgeKey === edge.key ? 'fill-emerald-300' : 'fill-slate-100'"
            >
              {{ edge.tradeCount }}
            </text>
          </g>
        </g>
      </g>
    </svg>

    <!-- Live World-Space Animated Replay Tokens (Single-Season Only) -->
    <div v-if="!isAllTime && replayTokens.length > 0" class="absolute inset-0 pointer-events-none overflow-hidden z-10">
      <div class="absolute left-0 top-0 w-0 h-0" :style="htmlWorldStyle">
        <div
          v-for="token in replayTokens"
          :key="`${replayAnimKey}-${token.id}`"
          class="replay-token absolute flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-950/95 border shadow-xl whitespace-nowrap"
          :class="token.direction === 'B_TO_A' ? 'border-emerald-500/80 shadow-emerald-950/70' : 'border-sky-500/80 shadow-sky-950/70'"
          :style="token.style"
        >
          <span
            v-if="token.isFaab"
            class="w-6 h-6 rounded-full bg-amber-500/20 border border-amber-500/50 text-amber-300 font-mono text-[10px] font-black flex items-center justify-center"
          >$</span>
          <span
            v-else-if="token.isPick"
            class="w-6 h-6 rounded-full bg-violet-500/20 border border-violet-500/45 text-violet-300 flex items-center justify-center"
          >
            <Ticket class="w-3.5 h-3.5" />
          </span>
          <PlayerAvatar v-else :src="token.headshotUrl" :name="token.label" :position="token.position" size="xs" />
          <span class="text-[11px] font-bold text-slate-100">{{ token.label }}</span>
          <span
            v-if="!token.isFaab && !token.isPick"
            class="text-[9px] font-mono font-bold"
            :class="positionTextClass(token.position)"
          >
            {{ token.position }}
          </span>
          <span
            v-if="token.starterPoints > 0"
            class="text-[10px] font-mono font-bold px-1.5 py-0.5 rounded-full bg-slate-800 text-emerald-300 tabular-nums"
          >
            {{ token.starterPoints.toFixed(1) }} pts
          </span>
        </div>
      </div>
    </div>

    <!-- Top-Left HUD: Gesture Hint & All-Time Inactive Toggle -->
    <div class="absolute top-2.5 left-2.5 z-20 flex items-center gap-2 pointer-events-auto">
      <div class="hidden sm:flex items-center px-2.5 py-1.5 rounded-xl bg-slate-950/80 border border-slate-800/80 backdrop-blur-md text-[11px] text-slate-400">
        Drag nodes · Scroll or pinch to zoom
      </div>
      <div
        v-if="!(isAllTime && inactiveCount > 0)"
        class="sm:hidden flex items-center px-2.5 py-1.5 rounded-xl bg-slate-950/80 border border-slate-800/80 backdrop-blur-md text-[11px] text-slate-400 transition-opacity duration-300 pointer-events-none"
        :class="hasInteracted ? 'opacity-0' : 'opacity-100'"
      >
        Pinch to zoom · Drag nodes
      </div>
      <button
        v-if="isAllTime && inactiveCount > 0"
        type="button"
        class="min-h-[44px] px-3 rounded-xl border text-xs font-semibold flex items-center gap-1.5 backdrop-blur-md transition-colors cursor-pointer"
        :class="showInactive ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300' : 'bg-slate-950/85 border-slate-800 text-slate-300 hover:border-slate-700 hover:text-white'"
        @click="emit('toggle-inactive')"
      >
        <Eye v-if="showInactive" class="w-3.5 h-3.5" />
        <EyeOff v-else class="w-3.5 h-3.5" />
        <span>{{ showInactive ? 'Showing Inactive' : `Show Inactive (${inactiveCount})` }}</span>
      </button>
    </div>

    <!-- Top-Right HUD: Zoom % & Fullscreen Toggle -->
    <div class="absolute top-2.5 right-2.5 z-20 flex items-center gap-1.5 pointer-events-auto">
      <span
        class="h-11 px-2.5 rounded-xl bg-slate-950/85 border border-slate-800/90 backdrop-blur-md font-mono text-xs font-bold text-slate-300 tabular-nums flex items-center"
        aria-label="Current zoom level"
      >
        {{ zoomPercent }}%
      </span>
      <button
        type="button"
        :aria-label="isFullscreen ? 'Exit fullscreen map' : 'Expand map fullscreen'"
        :title="isFullscreen ? 'Exit fullscreen' : 'Fullscreen'"
        class="w-11 h-11 rounded-xl bg-slate-950/85 hover:bg-slate-800 border border-slate-800/90 backdrop-blur-md text-slate-200 hover:text-white flex items-center justify-center transition-colors cursor-pointer"
        @click="emit('toggle-fullscreen')"
      >
        <Minimize2 v-if="isFullscreen" class="w-4 h-4" />
        <Maximize2 v-else class="w-4 h-4" />
      </button>
    </div>

    <!-- Bottom-Right HUD: Zoom, Fit Map, Reset Layout (44x44px touch targets) -->
    <div class="absolute bottom-2.5 right-2.5 z-20 pointer-events-auto">
      <div class="flex items-center rounded-xl bg-slate-950/90 border border-slate-800/90 backdrop-blur-md overflow-hidden divide-x divide-slate-800/80 shadow-lg">
        <button type="button" aria-label="Zoom out" title="Zoom out" class="w-11 h-11 text-slate-300 hover:text-white hover:bg-slate-800/80 flex items-center justify-center transition-colors cursor-pointer" @click="zoomOut">
          <Minus class="w-4 h-4" />
        </button>
        <button type="button" aria-label="Zoom in" title="Zoom in" class="w-11 h-11 text-slate-300 hover:text-white hover:bg-slate-800/80 flex items-center justify-center transition-colors cursor-pointer" @click="zoomIn">
          <Plus class="w-4 h-4" />
        </button>
        <button type="button" aria-label="Fit map to view" title="Fit Map" class="w-11 h-11 text-slate-300 hover:text-white hover:bg-slate-800/80 flex items-center justify-center transition-colors cursor-pointer" @click="fitToView(true)">
          <Scan class="w-4 h-4" />
        </button>
        <button
          type="button"
          aria-label="Reset node layout"
          title="Reset Layout"
          class="w-11 h-11 flex items-center justify-center transition-colors cursor-pointer"
          :class="hasCustomLayout ? 'text-emerald-300 bg-emerald-500/15 hover:bg-emerald-500/25' : 'text-slate-400 hover:text-white hover:bg-slate-800/80'"
          @click="emit('reset-layout')"
        >
          <RotateCcw class="w-4 h-4" />
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
@keyframes flyWorldToken {
  0% { left: var(--startX); top: var(--startY); opacity: 0; transform: translate(-50%, -50%) scale(calc(var(--tokenScale, 1) * 0.45)); }
  12% { opacity: 1; transform: translate(-50%, -50%) scale(var(--tokenScale, 1)); }
  50% { left: var(--midX); top: var(--midY); opacity: 1; transform: translate(-50%, -50%) scale(calc(var(--tokenScale, 1) * 1.06)); }
  86% { left: var(--endX); top: var(--endY); opacity: 1; transform: translate(-50%, -50%) scale(var(--tokenScale, 1)); }
  100% { left: var(--endX); top: var(--endY); opacity: 0; transform: translate(-50%, -50%) scale(calc(var(--tokenScale, 1) * 0.45)); }
}

.replay-token {
  animation: flyWorldToken var(--duration) cubic-bezier(0.22, 1, 0.36, 1) 1 forwards;
  animation-delay: var(--delay);
}
</style>
