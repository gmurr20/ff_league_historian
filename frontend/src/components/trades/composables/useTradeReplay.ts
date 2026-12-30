import { ref, computed, watch, onUnmounted, type Ref, type ComputedRef } from 'vue';
import type { TradeDetail, TradePlayerAsset, TradeSide } from '@/types/api';
import { compactName } from '@/components/trades/tradeUi';
import { makeAllianceKey, type AllianceNode } from './useAllianceGraph';

export type ReplaySpeed = 'slow' | 'normal' | 'fast';

export interface ReplayToken {
  id: string;
  label: string;
  position: string;
  headshotUrl: string | null;
  isFaab: boolean;
  isPick: boolean;
  starterPoints: number;
  direction: 'A_TO_B' | 'B_TO_A';
  style: Record<string, string>;
}

const SPEED_CONFIG: Record<
  ReplaySpeed,
  { stepMs: number; flightSec: number; staggerSec: number; entranceSec: number; shortLabel: string }
> = {
  slow: { stepMs: 4800, flightSec: 3.0, staggerSec: 0.35, entranceSec: 0.25, shortLabel: '0.7×' },
  normal: { stepMs: 3600, flightSec: 2.2, staggerSec: 0.26, entranceSec: 0.2, shortLabel: '1×' },
  fast: { stepMs: 2400, flightSec: 1.5, staggerSec: 0.18, entranceSec: 0.12, shortLabel: '1.5×' },
};

function formatAssetLabel(asset: TradePlayerAsset): string {
  if (asset.asset_type === 'PICK') {
    const tag = `${asset.pick_season ? `${asset.pick_season} ` : ''}Rd ${asset.pick_round ?? '?'}`;
    return asset.drafted_player_name ? `${tag} → ${compactName(asset.drafted_player_name, 13)}` : tag;
  }
  return compactName(asset.full_name, 15);
}

export function useTradeReplay(
  trades: Ref<TradeDetail[]>,
  isAllTime: Ref<boolean>,
  nodeMap: ComputedRef<Map<number, AllianceNode>>
) {
  const currentIndex = ref(0);
  const isPlaying = ref(false);
  const isEngaged = ref(false); // Highlights canvas even when stepping/jumping while paused
  const progress = ref(0);
  const speed = ref<ReplaySpeed>('normal');
  const animKey = ref(0);

  let stepTimer: ReturnType<typeof setTimeout> | null = null;
  let progressTimer: ReturnType<typeof setInterval> | null = null;
  let stepStartedAt = 0;

  const speedShortLabel = computed(() => SPEED_CONFIG[speed.value].shortLabel);

  const chronologicalTrades = computed<TradeDetail[]>(() => {
    if (isAllTime.value) return [];
    return [...trades.value].sort((a, b) => {
      if (a.season_year !== b.season_year) return a.season_year - b.season_year;
      if ((a.week ?? 0) !== (b.week ?? 0)) return (a.week ?? 0) - (b.week ?? 0);
      if (a.executed_at && b.executed_at) {
        return new Date(a.executed_at).getTime() - new Date(b.executed_at).getTime();
      }
      return a.trade_id - b.trade_id;
    });
  });

  const activeTrade = computed<TradeDetail | null>(
    () => chronologicalTrades.value[currentIndex.value] ?? chronologicalTrades.value[0] ?? null
  );

  const isReplayActive = computed(() => !isAllTime.value && (isPlaying.value || isEngaged.value));

  const activeNodeA = computed<AllianceNode | null>(() => {
    if (!isReplayActive.value || !activeTrade.value?.sides[0]) return null;
    return nodeMap.value.get(activeTrade.value.sides[0].manager_id) ?? null;
  });

  const activeNodeB = computed<AllianceNode | null>(() => {
    if (!isReplayActive.value || !activeTrade.value?.sides[1]) return null;
    return nodeMap.value.get(activeTrade.value.sides[1].manager_id) ?? null;
  });

  const activeEdgeKey = computed<string | null>(() =>
    activeNodeA.value && activeNodeB.value
      ? makeAllianceKey(activeNodeA.value.id, activeNodeB.value.id)
      : null
  );

  // Live world-space tokens tracking dragged node positions with wide non-colliding lanes
  const activeTokens = computed<ReplayToken[]>(() => {
    if (!isReplayActive.value || !activeTrade.value) return [];
    const [sA, sB] = activeTrade.value.sides;
    const nA = activeNodeA.value;
    const nB = activeNodeB.value;
    if (!sA || !sB || !nA || !nB) return [];

    const dx = nB.x - nA.x;
    const dy = nB.y - nA.y;
    const dist = Math.hypot(dx, dy) || 1;
    const nx = -dy / dist;
    const ny = dx / dist;
    const { flightSec, staggerSec, entranceSec } = SPEED_CONFIG[speed.value];
    const tokens: ReplayToken[] = [];

    const pushSideTokens = (
      side: TradeSide,
      from: AllianceNode,
      to: AllianceNode,
      direction: 'A_TO_B' | 'B_TO_A',
      laneSign: number,
      baseOffset: number
    ) => {
      const laneOffset = 48;
      const midX = (from.x + to.x) / 2 + nx * laneOffset * laneSign;
      const midY = (from.y + to.y) / 2 + ny * laneOffset * laneSign;
      const buildStyle = (delay: number): Record<string, string> => ({
        '--startX': `${from.x}px`,
        '--startY': `${from.y}px`,
        '--midX': `${midX}px`,
        '--midY': `${midY}px`,
        '--endX': `${to.x}px`,
        '--endY': `${to.y}px`,
        '--duration': `${flightSec}s`,
        '--delay': `${delay}s`,
      });

      side.assets_received.forEach((asset, idx) => {
        const isPick = asset.asset_type === 'PICK';
        tokens.push({
          id: `${activeTrade.value!.trade_id}-${direction}-${asset.player_id || idx}`,
          label: formatAssetLabel(asset),
          position: asset.default_position || asset.asset_type,
          headshotUrl: asset.headshot_url || asset.drafted_player_headshot_url,
          isFaab: false,
          isPick,
          starterPoints: asset.post_trade_starter_points ?? 0,
          direction,
          style: buildStyle(entranceSec + (idx + baseOffset) * staggerSec),
        });
      });

      if (side.faab_received > 0) {
        tokens.push({
          id: `${activeTrade.value!.trade_id}-${direction}-faab`,
          label: `$${side.faab_received} FAAB`,
          position: 'FAAB',
          headshotUrl: null,
          isFaab: true,
          isPick: false,
          starterPoints: 0,
          direction,
          style: buildStyle(entranceSec + (side.assets_received.length + baseOffset) * staggerSec),
        });
      }
    };

    pushSideTokens(sA, nB, nA, 'B_TO_A', 1, 0);
    pushSideTokens(sB, nA, nB, 'A_TO_B', -1, 0.15);
    return tokens;
  });

  function clearTimers() {
    if (stepTimer) clearTimeout(stepTimer);
    if (progressTimer) clearInterval(progressTimer);
    stepTimer = null;
    progressTimer = null;
  }

  function scheduleStep() {
    clearTimers();
    if (!isPlaying.value || chronologicalTrades.value.length === 0) return;

    const { stepMs } = SPEED_CONFIG[speed.value];
    stepStartedAt = Date.now();
    progress.value = 0;

    progressTimer = setInterval(() => {
      if (!isPlaying.value) return clearTimers();
      progress.value = Math.min(100, Math.round(((Date.now() - stepStartedAt) / stepMs) * 100));
    }, 40);

    stepTimer = setTimeout(() => {
      if (!isPlaying.value) return;
      currentIndex.value = (currentIndex.value + 1) % chronologicalTrades.value.length;
      scheduleStep();
    }, stepMs);
  }

  function pause() {
    isPlaying.value = false;
    clearTimers();
  }

  function togglePlay() {
    if (isPlaying.value) return pause();
    if (isAllTime.value || chronologicalTrades.value.length === 0) return;
    isEngaged.value = true;
    isPlaying.value = true;
    animKey.value += 1;
    scheduleStep();
  }

  function goToTrade(index: number) {
    if (index < 0 || index >= chronologicalTrades.value.length) return;
    isEngaged.value = true;
    currentIndex.value = index;
    progress.value = 0;
    animKey.value += 1;
    if (isPlaying.value) scheduleStep();
  }

  function prevTrade() {
    const len = chronologicalTrades.value.length;
    if (len > 0) goToTrade((currentIndex.value - 1 + len) % len);
  }

  function nextTrade() {
    const len = chronologicalTrades.value.length;
    if (len > 0) goToTrade((currentIndex.value + 1) % len);
  }

  function disengage() {
    pause();
    isEngaged.value = false;
  }

  function resetPlayback() {
    pause();
    isEngaged.value = false;
    currentIndex.value = 0;
    progress.value = 0;
  }

  function setSpeed(next: ReplaySpeed) {
    speed.value = next;
    if (isPlaying.value) scheduleStep();
  }

  function cycleSpeed() {
    const order: ReplaySpeed[] = ['slow', 'normal', 'fast'];
    setSpeed(order[(order.indexOf(speed.value) + 1) % order.length]);
  }

  watch([chronologicalTrades, isAllTime], () => {
    resetPlayback();
    animKey.value += 1;
  });

  watch(currentIndex, () => {
    progress.value = 0;
    animKey.value += 1;
  });

  onUnmounted(clearTimers);

  return {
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
  };
}
