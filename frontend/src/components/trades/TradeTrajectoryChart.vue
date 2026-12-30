<script setup lang="ts">
import { ref, computed } from 'vue';
import type { TradeDetail, TradeTimelineEvent, TradeWeeklyTrajectoryPoint } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import {
  TrendingUp,
  AlertTriangle,
  Zap,
  RotateCcw,
  Scale,
  Calendar,
  Sparkles,
  Info,
} from 'lucide-vue-next';

const props = defineProps<{
  trade: TradeDetail;
}>();

type ChartMode = 'starter' | 'total';
const chartMode = ref<ChartMode>('starter');
const selectedWeekIndex = ref<number | null>(null);
const svgRef = ref<SVGSVGElement | null>(null);
const isScrubbing = ref(false);

const trajectory = computed<TradeWeeklyTrajectoryPoint[]>(() => props.trade.weekly_trajectory || []);
const sideA = computed(() => props.trade.sides[0] ?? null);
const sideB = computed(() => props.trade.sides[1] ?? null);

const activeIndex = computed<number>(() => {
  if (trajectory.value.length === 0) return -1;
  if (
    selectedWeekIndex.value !== null &&
    selectedWeekIndex.value >= 0 &&
    selectedWeekIndex.value < trajectory.value.length
  ) {
    return selectedWeekIndex.value;
  }
  return trajectory.value.length - 1;
});

const activePoint = computed<TradeWeeklyTrajectoryPoint | null>(() => {
  return activeIndex.value >= 0 ? trajectory.value[activeIndex.value] ?? null : null;
});

function valA(pt: TradeWeeklyTrajectoryPoint): number {
  return chartMode.value === 'starter'
    ? pt.side_a_cumulative_starter_points
    : pt.side_a_cumulative_total_points;
}

function valB(pt: TradeWeeklyTrajectoryPoint): number {
  return chartMode.value === 'starter'
    ? pt.side_b_cumulative_starter_points
    : pt.side_b_cumulative_total_points;
}

// Compact viewBox so labels stay crisp (~10px+) even inside 375px mobile drawers
const width = 420;
const height = 215;
const padLeft = 40;
const padRight = 18;
const padTop = 36;
const padBottom = 30;
const plotWidth = width - padLeft - padRight;
const plotHeight = height - padTop - padBottom;

const maxPoints = computed(() => {
  if (trajectory.value.length === 0) return 20;
  let maxVal = 0;
  for (const pt of trajectory.value) {
    maxVal = Math.max(maxVal, valA(pt), valB(pt));
  }
  return Math.ceil(Math.max(15, maxVal * 1.15));
});

function getX(index: number): number {
  const n = trajectory.value.length;
  if (n <= 1) return padLeft + plotWidth / 2;
  return padLeft + (index / (n - 1)) * plotWidth;
}

function getY(val: number): number {
  const m = maxPoints.value || 1;
  const ratio = Math.max(0, Math.min(1, val / m));
  return padTop + plotHeight - ratio * plotHeight;
}

function shouldShowWeekLabel(idx: number): boolean {
  const n = trajectory.value.length;
  if (n <= 7) return true;
  if (idx === 0 || idx === n - 1 || idx === activeIndex.value) return true;
  const step = n > 11 ? 3 : 2;
  if (Math.abs(idx - activeIndex.value) === 1) return false;
  return idx % step === 0;
}

function updateScrubFromPointer(e: PointerEvent) {
  const svg = svgRef.value;
  const n = trajectory.value.length;
  if (!svg || n === 0) return;
  const rect = svg.getBoundingClientRect();
  if (rect.width <= 0) return;
  const svgX = ((e.clientX - rect.left) / rect.width) * width;
  if (n === 1) {
    selectedWeekIndex.value = 0;
    return;
  }
  const ratio = Math.max(0, Math.min(1, (svgX - padLeft) / plotWidth));
  selectedWeekIndex.value = Math.round(ratio * (n - 1));
}

function onPointerDown(e: PointerEvent) {
  isScrubbing.value = true;
  updateScrubFromPointer(e);
}

function onPointerMove(e: PointerEvent) {
  if (!isScrubbing.value) return;
  updateScrubFromPointer(e);
}

function onPointerUp() {
  isScrubbing.value = false;
}

const pathA = computed(() =>
  trajectory.value
    .map((pt, i) => `${i === 0 ? 'M' : 'L'} ${getX(i).toFixed(1)} ${getY(valA(pt)).toFixed(1)}`)
    .join(' ')
);

const pathB = computed(() =>
  trajectory.value
    .map((pt, i) => `${i === 0 ? 'M' : 'L'} ${getX(i).toFixed(1)} ${getY(valB(pt)).toFixed(1)}`)
    .join(' ')
);

const fillPath = computed(() => {
  const pts = trajectory.value;
  if (pts.length < 2) return '';
  const fwd = pts
    .map((pt, i) => `${i === 0 ? 'M' : 'L'} ${getX(i).toFixed(1)} ${getY(valA(pt)).toFixed(1)}`)
    .join(' ');
  const bwd = pts
    .slice()
    .reverse()
    .map((pt, i) => `L ${getX(pts.length - 1 - i).toFixed(1)} ${getY(valB(pt)).toFixed(1)}`)
    .join(' ');
  return `${fwd} ${bwd} Z`;
});

const playoffStartIndex = computed(() => trajectory.value.findIndex((pt) => pt.is_playoff_week));

const playoffZoneX = computed(() => {
  if (playoffStartIndex.value < 0) return 0;
  return Math.max(padLeft, getX(playoffStartIndex.value) - 8);
});

const yGuides = computed(() => {
  const m = maxPoints.value;
  return [
    { val: Math.round(m), y: getY(m) },
    { val: Math.round(m / 2), y: getY(m / 2) },
    { val: 0, y: getY(0) },
  ];
});

function pinY(pt: TradeWeeklyTrajectoryPoint): number {
  return Math.max(padTop + 8, Math.min(getY(valA(pt)), getY(valB(pt))) - 13);
}

function getEventIcon(eventType: string) {
  switch (eventType) {
    case 'INJURY_IR':
    case 'INJURY_OUT':
      return AlertTriangle;
    case 'BIG_GAME':
      return Sparkles;
    case 'BENCH_BOOM':
      return Zap;
    case 'FLIPPED':
      return RotateCcw;
    default:
      return Scale;
  }
}

function getEventClass(severity: string): string {
  switch (severity) {
    case 'danger':
      return 'bg-rose-500/15 text-rose-300 border-rose-500/35';
    case 'warning':
      return 'bg-amber-500/15 text-amber-300 border-amber-500/35';
    case 'success':
      return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35';
    default:
      return 'bg-indigo-500/15 text-indigo-300 border-indigo-500/35';
  }
}

/** Deduplicate event title vs description (e.g. "Big Game: Kyren: Kyren scored..."). */
function formatEventDisplay(ev: TradeTimelineEvent): { label: string; body: string } {
  const rawTitle = (ev.title || '').trim();
  const rawDesc = (ev.description || '').trim();
  if (!rawDesc) return { label: rawTitle, body: '' };
  if (!rawTitle) return { label: '', body: rawDesc };

  // If title is "Category: Player Name" and description already starts with Player Name, keep only Category
  const colonIdx = rawTitle.indexOf(':');
  if (colonIdx > 0) {
    const category = rawTitle.slice(0, colonIdx).trim();
    const subject = rawTitle.slice(colonIdx + 1).trim();
    if (subject && rawDesc.toLowerCase().startsWith(subject.toLowerCase())) {
      return { label: category, body: rawDesc };
    }
  }

  // If description already begins with the exact title ("Trade executed..." / "Trade Executed")
  if (rawDesc.toLowerCase().startsWith(rawTitle.toLowerCase())) {
    const remainder = rawDesc.slice(rawTitle.length).replace(/^[\s:—–-]+/, '').trim();
    return { label: rawTitle, body: remainder };
  }

  return { label: rawTitle, body: rawDesc };
}
</script>

<template>
  <div class="space-y-3">
    <!-- Header + Mode Switcher -->
    <div class="flex items-center justify-between gap-2 flex-wrap">
      <div class="flex items-center gap-2">
        <TrendingUp class="w-4 h-4 text-emerald-400 shrink-0" />
        <h4 class="text-xs font-black uppercase tracking-wider text-slate-200">
          Points Over Time
        </h4>
      </div>

      <!-- Starter Pts vs Total ROS Pts toggle (44px touch targets) -->
      <div class="inline-flex items-center rounded-xl bg-slate-950 border border-slate-800 p-0.5 text-xs font-semibold">
        <button
          type="button"
          class="min-h-[44px] px-3 rounded-lg transition-colors cursor-pointer"
          :class="chartMode === 'starter' ? 'bg-slate-700 text-white' : 'text-slate-400 hover:text-slate-200'"
          @click="chartMode = 'starter'"
        >
          Starter Pts
        </button>
        <button
          type="button"
          class="min-h-[44px] px-3 rounded-lg transition-colors cursor-pointer"
          :class="chartMode === 'total' ? 'bg-slate-700 text-white' : 'text-slate-400 hover:text-slate-200'"
          @click="chartMode = 'total'"
        >
          Total ROS
        </button>
      </div>
    </div>

    <!-- Legend -->
    <div v-if="sideA && sideB" class="flex items-center gap-3 text-[11px] font-mono">
      <span class="inline-flex items-center gap-1.5 text-emerald-300 min-w-0">
        <span class="w-2.5 h-2.5 rounded-full bg-emerald-400 shrink-0" />
        <span class="truncate">{{ sideA.team_name }}</span>
      </span>
      <span class="inline-flex items-center gap-1.5 text-sky-300 min-w-0">
        <span class="w-2.5 h-2.5 rounded-full bg-sky-400 shrink-0" />
        <span class="truncate">{{ sideB.team_name }}</span>
      </span>
    </div>

    <!-- Empty State -->
    <div
      v-if="trajectory.length === 0"
      class="p-5 rounded-xl bg-slate-950/60 border border-slate-800 text-center text-xs text-slate-400 space-y-1"
    >
      <Info class="w-4 h-4 mx-auto text-slate-500" />
      <p class="font-semibold text-slate-300">No scored post-trade weeks yet</p>
      <p>Cumulative points appear here once players log their first week after the trade.</p>
    </div>

    <!-- Interactive SVG Line Chart (Tap or drag horizontally to scrub weeks) -->
    <div v-else class="rounded-xl border border-slate-800 bg-slate-950/80 p-2 overflow-hidden">
      <svg
        ref="svgRef"
        :viewBox="`0 0 ${width} ${height}`"
        class="w-full h-auto max-h-[250px] block select-none cursor-ew-resize touch-pan-y"
        @pointerdown="onPointerDown"
        @pointermove="onPointerMove"
        @pointerup="onPointerUp"
        @pointercancel="onPointerUp"
        @pointerleave="onPointerUp"
      >
        <defs>
          <linearGradient id="trade-pts-fill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#10b981" stop-opacity="0.14" />
            <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.14" />
          </linearGradient>
        </defs>

        <!-- Playoff shaded zone + top-lane header pill (never collides with data/pins) -->
        <g v-if="playoffStartIndex >= 0">
          <rect
            :x="playoffZoneX"
            :y="padTop"
            :width="Math.max(16, width - padRight - playoffZoneX)"
            :height="plotHeight"
            fill="#f59e0b"
            fill-opacity="0.07"
          />
          <line
            :x1="playoffZoneX"
            :y1="padTop"
            :x2="playoffZoneX"
            :y2="height - padBottom"
            stroke="#f59e0b"
            stroke-opacity="0.35"
            stroke-width="1"
            stroke-dasharray="3,3"
          />
          <rect
            :x="Math.min(playoffZoneX, width - padRight - 102)"
            y="6"
            width="102"
            height="19"
            rx="6"
            fill="#451a03"
            fill-opacity="0.85"
            stroke="#f59e0b"
            stroke-opacity="0.45"
            stroke-width="1"
          />
          <text
            :x="Math.min(playoffZoneX, width - padRight - 102) + 51"
            y="16"
            text-anchor="middle"
            dominant-baseline="central"
            class="font-mono text-[10px] font-bold uppercase fill-amber-300"
          >
            Playoffs +25%
          </text>
        </g>

        <!-- Y-Axis Guides -->
        <g v-for="g in yGuides" :key="g.val">
          <line
            :x1="padLeft"
            :y1="g.y"
            :x2="width - padRight"
            :y2="g.y"
            stroke="#334155"
            stroke-width="1"
            stroke-dasharray="3,3"
            stroke-opacity="0.45"
          />
          <text
            :x="padLeft - 6"
            :y="g.y"
            text-anchor="end"
            dominant-baseline="central"
            class="font-mono text-[11px] fill-slate-400 font-bold"
          >
            {{ g.val }}
          </text>
        </g>

        <!-- Active vertical scrubber -->
        <line
          v-if="activeIndex >= 0"
          :x1="getX(activeIndex)"
          :y1="padTop"
          :x2="getX(activeIndex)"
          :y2="height - padBottom"
          stroke="#94a3b8"
          stroke-width="1.25"
          stroke-dasharray="2,2"
        />

        <!-- Differential area -->
        <path v-if="fillPath" :d="fillPath" fill="url(#trade-pts-fill)" />

        <!-- Lines -->
        <path :d="pathA" fill="none" stroke="#10b981" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" />
        <path :d="pathB" fill="none" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" />

        <!-- Data points, turning-point pins, and crisp X-axis labels -->
        <g v-for="(pt, idx) in trajectory" :key="`wk-${pt.week}`">
          <circle
            :cx="getX(idx)"
            :cy="getY(valA(pt))"
            :r="activeIndex === idx ? 5.5 : 3.5"
            fill="#10b981"
            stroke="#020617"
            stroke-width="1.5"
            class="pointer-events-none"
          />
          <circle
            :cx="getX(idx)"
            :cy="getY(valB(pt))"
            :r="activeIndex === idx ? 5.5 : 3.5"
            fill="#38bdf8"
            stroke="#020617"
            stroke-width="1.5"
            class="pointer-events-none"
          />

          <g
            v-if="pt.events && pt.events.length > 0"
            :transform="`translate(${getX(idx)}, ${pinY(pt)})`"
            class="pointer-events-none"
          >
            <circle
              r="7"
              :fill="
                pt.events.some((e) => e.severity === 'danger')
                  ? '#e11d48'
                  : pt.events.some((e) => e.severity === 'success')
                    ? '#10b981'
                    : '#6366f1'
              "
              stroke="#020617"
              stroke-width="1.5"
            />
            <text text-anchor="middle" dominant-baseline="central" class="font-mono text-[9px] font-black fill-white">
              !
            </text>
          </g>

          <text
            v-if="shouldShowWeekLabel(idx)"
            :x="getX(idx)"
            :y="height - 10"
            text-anchor="middle"
            class="font-mono text-[11px] pointer-events-none"
            :class="
              activeIndex === idx
                ? 'fill-white font-black'
                : pt.is_playoff_week
                  ? 'fill-amber-400 font-bold'
                  : 'fill-slate-400 font-semibold'
            "
          >
            W{{ pt.week }}
          </text>
        </g>
      </svg>
    </div>

    <!-- Active Week Snapshot -->
    <div v-if="activePoint && sideA && sideB" class="rounded-xl p-3 bg-slate-950/70 border border-slate-800 space-y-2.5">
      <div class="flex items-center justify-between gap-2 text-xs font-mono">
        <div class="flex items-center gap-1.5 text-slate-200 font-bold">
          <Calendar class="w-3.5 h-3.5 text-emerald-400" />
          <span>Week {{ activePoint.week }}</span>
          <span
            v-if="activePoint.is_playoff_week"
            class="px-1.5 py-0.5 rounded bg-amber-500/15 text-amber-300 border border-amber-500/35 text-[10px]"
          >
            Playoff
          </span>
        </div>
        <span class="text-[10px] font-sans text-slate-500">Tap or drag chart to scrub</span>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs font-mono tabular-nums">
        <div class="p-2.5 rounded-lg bg-slate-900/70 border border-emerald-500/25 flex items-center justify-between gap-2">
          <div class="flex items-center gap-2 min-w-0">
            <TeamAvatar :src="sideA.logo_url" :name="sideA.team_name" size="xs" />
            <div class="min-w-0">
              <div class="font-bold text-slate-100 truncate">{{ sideA.team_name }}</div>
              <div class="text-[10px] text-slate-400 whitespace-nowrap">
                W{{ activePoint.week }}: {{ activePoint.side_a_starter_points.toFixed(1) }} st · {{ activePoint.side_a_bench_points.toFixed(1) }} bn
              </div>
            </div>
          </div>
          <div class="text-right shrink-0 whitespace-nowrap">
            <div class="font-black text-emerald-400">{{ valA(activePoint).toFixed(1) }} pts</div>
            <div class="text-[9px] text-slate-500">{{ chartMode === 'starter' ? 'total start' : 'total ROS' }}</div>
          </div>
        </div>

        <div class="p-2.5 rounded-lg bg-slate-900/70 border border-sky-500/25 flex items-center justify-between gap-2">
          <div class="flex items-center gap-2 min-w-0">
            <TeamAvatar :src="sideB.logo_url" :name="sideB.team_name" size="xs" />
            <div class="min-w-0">
              <div class="font-bold text-slate-100 truncate">{{ sideB.team_name }}</div>
              <div class="text-[10px] text-slate-400 whitespace-nowrap">
                W{{ activePoint.week }}: {{ activePoint.side_b_starter_points.toFixed(1) }} st · {{ activePoint.side_b_bench_points.toFixed(1) }} bn
              </div>
            </div>
          </div>
          <div class="text-right shrink-0 whitespace-nowrap">
            <div class="font-black text-sky-400">{{ valB(activePoint).toFixed(1) }} pts</div>
            <div class="text-[9px] text-slate-500">{{ chartMode === 'starter' ? 'total start' : 'total ROS' }}</div>
          </div>
        </div>
      </div>

      <div v-if="activePoint.events && activePoint.events.length > 0" class="space-y-1.5 pt-1">
        <div
          v-for="(ev, idx) in activePoint.events"
          :key="`${ev.event_type}-${idx}`"
          class="flex items-start gap-2 px-2.5 py-2 rounded-lg border text-xs leading-snug"
          :class="getEventClass(ev.severity)"
        >
          <component :is="getEventIcon(ev.event_type)" class="w-3.5 h-3.5 shrink-0 mt-0.5" />
          <div class="min-w-0 flex-1">
            <span v-if="formatEventDisplay(ev).label" class="font-bold">
              {{ formatEventDisplay(ev).label }}<span v-if="formatEventDisplay(ev).body">:</span>
            </span>
            <span v-if="formatEventDisplay(ev).body" class="ml-1 opacity-90">
              {{ formatEventDisplay(ev).body }}
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
