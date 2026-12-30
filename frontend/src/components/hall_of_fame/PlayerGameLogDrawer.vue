<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import type { PlayerWeeklyLogEntry } from '@/types/api';
import SwipeDrawer from '@/components/ui/SwipeDrawer.vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import AangIcon from '@/components/hall_of_fame/AangIcon.vue';
import { positionBadgeClass } from '@/components/trades/tradeUi';
import { ChevronRight, ArrowLeft } from 'lucide-vue-next';

export interface DrawerLeaderboardItem {
  rank: number;
  playerId: number;
  playerName: string;
  position: string;
  proTeam: string;
  headshotUrl: string | null;
  teamName: string;
  managerName: string;
  teamLogoUrl: string | null;
  primaryLabel: string;
  secondaryLabel: string;
  contextTag?: string;
  starterPoints: number;
  benchPoints: number;
  totalPoints: number;
  playoffPoints: number;
  weeksStarted: number;
  benchWeeks: number;
  highWeek: number;
  highWeekPoints: number;
  highlightWeek?: number | null;
  highlightWeekLabel?: string;
  weeklyLog: PlayerWeeklyLogEntry[];
}

export interface PlayerLogDrawerPayload {
  awardEyebrow: string;
  awardTitle: string;
  isAvatarVanish?: boolean;
  defaultFilter?: 'all' | 'start' | 'bench';
  winner: DrawerLeaderboardItem;
  leaderboard: DrawerLeaderboardItem[];
}

const props = defineProps<{
  modelValue: boolean;
  payload: PlayerLogDrawerPayload | null;
  seasonYear?: number | null;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void;
}>();

type DrawerTab = 'leaderboard' | 'log';
type LogFilter = 'all' | 'start' | 'bench';

const activeTab = ref<DrawerTab>('leaderboard');
const selectedPlayer = ref<DrawerLeaderboardItem | null>(null);
const filter = ref<LogFilter>('all');

watch(
  () => [props.modelValue, props.payload],
  ([open]) => {
    if (open && props.payload) {
      selectedPlayer.value = props.payload.winner;
      filter.value = props.payload.defaultFilter ?? 'all';
      activeTab.value = (props.payload.leaderboard?.length ?? 0) > 0 ? 'leaderboard' : 'log';
    }
  }
);

const leaderboardItems = computed(() => props.payload?.leaderboard ?? []);
const current = computed<DrawerLeaderboardItem | null>(
  () => selectedPlayer.value ?? props.payload?.winner ?? null
);

function inspectPlayerLog(item: DrawerLeaderboardItem) {
  selectedPlayer.value = item;
  filter.value = props.payload?.defaultFilter ?? 'all';
  activeTab.value = 'log';
}

const logEntries = computed(() => current.value?.weeklyLog ?? []);

const filteredLog = computed(() => {
  if (filter.value === 'start') return logEntries.value.filter((w) => w.status === 'START');
  if (filter.value === 'bench') return logEntries.value.filter((w) => w.status === 'BENCH');
  return logEntries.value;
});

const maxWeekPts = computed(() =>
  Math.max(15, ...logEntries.value.map((w) => Math.max(0, w.actual_points)))
);

const startCount = computed(() => logEntries.value.filter((w) => w.status === 'START').length);
const benchCount = computed(() => logEntries.value.filter((w) => w.status === 'BENCH').length);

function statusStyle(status: PlayerWeeklyLogEntry['status']): string {
  switch (status) {
    case 'START':
      return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35';
    case 'BENCH':
      return 'bg-amber-500/15 text-amber-300 border-amber-500/35';
    case 'IR':
      return 'bg-rose-500/15 text-rose-300 border-rose-500/35';
    default:
      return 'bg-slate-800 text-slate-400 border-slate-700';
  }
}

function barWidth(pts: number): string {
  if (pts <= 0) return '0%';
  return `${Math.min(100, Math.max(4, (pts / maxWeekPts.value) * 100))}%`;
}
</script>

<template>
  <SwipeDrawer
    :model-value="modelValue"
    max-height="max-h-[92dvh]"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <template #header>
      <div v-if="payload && current" class="flex items-start gap-3 min-w-0 pr-1">
        <AangIcon v-if="payload.isAvatarVanish && activeTab === 'leaderboard'" size="md" class="mt-0.5" />
        <PlayerAvatar
          v-else
          :src="current.headshotUrl"
          :name="current.playerName"
          :position="current.position"
          size="md"
          class="mt-0.5"
        />
        <div class="min-w-0">
          <div
            class="text-[10px] font-mono font-bold uppercase tracking-[0.14em]"
            :class="payload.isAvatarVanish ? 'text-sky-300' : 'text-amber-400'"
          >
            {{ payload.awardEyebrow }}{{ seasonYear ? ` · ${seasonYear}` : '' }}
          </div>
          <div class="flex items-center gap-2 mt-0.5 flex-wrap">
            <h2 class="text-base font-black text-white tracking-tight leading-snug">
              {{ activeTab === 'leaderboard' ? payload.awardTitle : current.playerName }}
            </h2>
            <span
              v-if="activeTab === 'log'"
              class="px-1.5 py-0.5 rounded border text-[10px] font-mono font-bold shrink-0"
              :class="positionBadgeClass(current.position)"
            >
              {{ current.position }}
            </span>
          </div>
          <p class="text-xs text-slate-400 leading-snug mt-0.5">
            <template v-if="activeTab === 'leaderboard'">
              {{
                payload.isAvatarVanish
                  ? 'When the world needed them most, they vanished'
                  : `Top ${leaderboardItems.length} rankings · tap any player for game log`
              }}
            </template>
            <template v-else>
              <span v-if="current.proTeam" class="font-mono text-slate-300">{{ current.proTeam }} · </span>
              <span>{{ current.teamName }} ({{ current.managerName }})</span>
            </template>
          </p>
        </div>
      </div>
    </template>

    <div v-if="payload && current" class="space-y-4 pb-8">
      <!-- Top Switcher: Top 12 | Game Log (44px touch targets) -->
      <div
        v-if="leaderboardItems.length > 0"
        class="grid grid-cols-2 gap-1 p-1 rounded-xl bg-slate-950 border border-slate-800"
      >
        <button
          type="button"
          class="min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="activeTab === 'leaderboard' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
          @click="activeTab = 'leaderboard'"
        >
          Top {{ leaderboardItems.length }}
        </button>
        <button
          type="button"
          class="min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer truncate px-2"
          :class="activeTab === 'log' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
          @click="activeTab = 'log'"
        >
          Game Log · {{ current.playerName.split(' ').slice(-1)[0] }}
        </button>
      </div>

      <!-- TAB 1: TOP 12 LEADERBOARD (2 clean spacious lines per row, zero horizontal squeeze) -->
      <section
        v-if="activeTab === 'leaderboard' && leaderboardItems.length > 0"
        class="rounded-xl border border-slate-800 bg-[#0c111d] overflow-hidden divide-y divide-slate-800/70"
      >
        <button
          v-for="item in leaderboardItems"
          :key="`${item.rank}-${item.playerId}-${item.highlightWeek ?? 0}`"
          type="button"
          class="w-full min-h-[60px] px-3 sm:px-4 py-2.5 flex items-center gap-2.5 text-left hover:bg-slate-900/80 transition-colors cursor-pointer"
          :class="item.rank === 1 ? 'bg-amber-950/15' : ''"
          @click="inspectPlayerLog(item)"
        >
          <span
            class="w-5 text-xs font-mono font-black tabular-nums shrink-0"
            :class="item.rank === 1 ? 'text-amber-300' : item.rank <= 3 ? 'text-slate-200' : 'text-slate-500'"
          >
            #{{ item.rank }}
          </span>

          <PlayerAvatar
            :src="item.headshotUrl"
            :name="item.playerName"
            :position="item.position"
            size="sm"
          />

          <div class="min-w-0 flex-1 space-y-0.5">
            <!-- Line 1: Full player name + POS on left, crisp metric on right -->
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-1.5 min-w-0">
                <span class="text-xs sm:text-sm font-bold text-white truncate">
                  {{ item.playerName }}
                </span>
                <span
                  class="px-1 py-0.2 rounded border text-[9px] font-mono font-bold shrink-0"
                  :class="positionBadgeClass(item.position)"
                >
                  {{ item.position }}
                </span>
              </div>

              <span
                class="text-xs sm:text-sm font-mono font-black tabular-nums whitespace-nowrap shrink-0"
                :class="payload.isAvatarVanish ? 'text-rose-400' : item.rank === 1 ? 'text-amber-300' : 'text-slate-100'"
              >
                {{ item.primaryLabel }}
              </span>
            </div>

            <!-- Line 2: Key context (stats / matchup) + team name -->
            <div class="flex items-center justify-between gap-2 text-[11px] leading-snug">
              <span class="font-mono text-slate-300 truncate">{{ item.secondaryLabel }}</span>
              <span class="text-slate-500 truncate max-w-[115px] sm:max-w-[180px] text-right shrink-0">
                {{ item.teamName }}
              </span>
            </div>
          </div>

          <ChevronRight class="w-4 h-4 text-slate-600 shrink-0" />
        </button>
      </section>

      <!-- TAB 2: SELECTED PLAYER FULL SEASON GAME LOG -->
      <div v-else class="space-y-4">
        <div class="flex items-center justify-between gap-2 flex-wrap">
          <button
            v-if="leaderboardItems.length > 0"
            type="button"
            class="min-h-[44px] px-3 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-xs font-mono font-semibold text-slate-300 inline-flex items-center gap-1.5 cursor-pointer"
            @click="activeTab = 'leaderboard'"
          >
            <ArrowLeft class="w-3.5 h-3.5" />
            <span>Back to Top {{ leaderboardItems.length }}</span>
          </button>

          <div
            v-if="current.contextTag"
            class="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-[#0c111d] border border-slate-800 text-xs"
          >
            <TeamAvatar :src="current.teamLogoUrl" :name="current.teamName" size="xs" rounded="lg" />
            <span class="font-mono text-[11px] font-bold text-slate-200">{{ current.contextTag }}</span>
          </div>
        </div>

        <!-- 4-Stat Season Summary Strip -->
        <section class="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono tabular-nums">
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Total Pts</div>
            <div class="text-base font-black text-white mt-0.5">{{ current.totalPoints.toFixed(1) }}</div>
            <div class="text-[10px] text-slate-500">{{ current.weeksStarted }} starts</div>
          </div>
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Starter Pts</div>
            <div class="text-base font-black text-emerald-400 mt-0.5">{{ current.starterPoints.toFixed(1) }}</div>
            <div class="text-[10px] text-slate-500">
              {{ current.playoffPoints > 0 ? `PO: ${current.playoffPoints.toFixed(1)}` : 'In lineup' }}
            </div>
          </div>
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Bench Pts</div>
            <div class="text-base font-black text-amber-300 mt-0.5">{{ current.benchPoints.toFixed(1) }}</div>
            <div class="text-[10px] text-slate-500">{{ current.benchWeeks }} bench wks</div>
          </div>
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Best Week</div>
            <div class="text-base font-black text-sky-300 mt-0.5">
              {{ current.highWeekPoints > 0 ? current.highWeekPoints.toFixed(1) : '—' }}
            </div>
            <div class="text-[10px] text-slate-500">
              {{ current.highWeek > 0 ? `Week ${current.highWeek}` : '—' }}
            </div>
          </div>
        </section>

        <!-- Start / Bench Filter Chips (44px touch targets) -->
        <div class="flex items-center justify-between gap-2 flex-wrap">
          <span class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-slate-400">
            Week-by-Week Log
          </span>
          <div class="inline-flex items-center rounded-xl bg-slate-950 border border-slate-800 p-0.5 text-xs font-semibold">
            <button
              type="button"
              class="min-h-[44px] px-3 rounded-lg transition-colors cursor-pointer"
              :class="filter === 'all' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
              @click="filter = 'all'"
            >
              All ({{ logEntries.length }})
            </button>
            <button
              type="button"
              class="min-h-[44px] px-3 rounded-lg transition-colors cursor-pointer"
              :class="filter === 'start' ? 'bg-slate-800 text-emerald-300' : 'text-slate-400 hover:text-slate-200'"
              @click="filter = 'start'"
            >
              Started ({{ startCount }})
            </button>
            <button
              type="button"
              class="min-h-[44px] px-3 rounded-lg transition-colors cursor-pointer"
              :class="filter === 'bench' ? 'bg-slate-800 text-amber-300' : 'text-slate-400 hover:text-slate-200'"
              @click="filter = 'bench'"
            >
              Benched ({{ benchCount }})
            </button>
          </div>
        </div>

        <!-- Game Log Table -->
        <section
          v-if="filteredLog.length > 0"
          class="rounded-xl border border-slate-800 bg-[#0c111d] overflow-hidden"
        >
          <div class="px-3.5 py-2 bg-slate-900/80 border-b border-slate-800 grid grid-cols-[54px_92px_1fr_46px_50px] gap-2 text-[9.5px] font-mono uppercase text-slate-500">
            <span>Week</span>
            <span>Status</span>
            <span>Output</span>
            <span class="text-right">Proj</span>
            <span class="text-right">Pts</span>
          </div>

          <div class="divide-y divide-slate-800/60">
            <div
              v-for="wk in filteredLog"
              :key="`wk-${wk.week}-${wk.team_id}`"
              class="px-3.5 py-2.5 grid grid-cols-[54px_92px_1fr_46px_50px] items-center gap-2 text-xs font-mono tabular-nums"
              :class="
                current.highlightWeek === wk.week
                  ? 'bg-rose-950/35'
                  : wk.status === 'BENCH' && wk.actual_points >= 15
                    ? 'bg-amber-950/15'
                    : ''
              "
            >
              <div class="flex items-center gap-1">
                <span class="font-bold text-slate-200">W{{ wk.week }}</span>
                <span
                  v-if="wk.is_playoff"
                  class="text-[8.5px] font-black px-1 rounded bg-amber-500/20 text-amber-300"
                >
                  PO
                </span>
                <span
                  v-else-if="wk.is_acquisition_week"
                  class="text-[8.5px] font-black px-1 rounded bg-emerald-500/20 text-emerald-300"
                >
                  ADD
                </span>
              </div>

              <div class="flex items-center gap-1 min-w-0">
                <span
                  v-if="current.highlightWeek === wk.week"
                  class="px-1.5 py-0.5 rounded border text-[9px] font-black leading-none bg-rose-500/20 text-rose-300 border-rose-500/40"
                >
                  {{ current.highlightWeekLabel || 'VANISHED' }}
                </span>
                <template v-else>
                  <span
                    class="px-1.5 py-0.5 rounded border text-[9.5px] font-bold leading-none"
                    :class="statusStyle(wk.status)"
                  >
                    {{ wk.status }}
                  </span>
                  <span v-if="wk.status === 'START'" class="text-[9.5px] text-slate-500 truncate">
                    {{ wk.slot_position }}
                  </span>
                </template>
              </div>

              <div class="flex items-center gap-2 min-w-0">
                <div class="flex-1 h-2 rounded-full bg-slate-900 overflow-hidden">
                  <div
                    class="h-full rounded-full"
                    :class="
                      current.highlightWeek === wk.week
                        ? 'bg-rose-500'
                        : wk.status === 'START'
                          ? wk.is_playoff
                            ? 'bg-amber-400'
                            : 'bg-emerald-500'
                          : wk.status === 'BENCH'
                            ? 'bg-amber-400/75'
                            : 'bg-slate-700'
                    "
                    :style="{ width: barWidth(wk.actual_points) }"
                  />
                </div>
              </div>

              <span class="text-right text-[11px] text-slate-500">
                {{ wk.projected_points.toFixed(1) }}
              </span>

              <span
                class="text-right font-black"
                :class="
                  current.highlightWeek === wk.week
                    ? 'text-rose-400'
                    : wk.status === 'START'
                      ? 'text-emerald-400'
                      : wk.status === 'BENCH' && wk.actual_points > 0
                        ? 'text-amber-300'
                        : 'text-slate-500'
                "
              >
                {{ wk.actual_points.toFixed(1) }}
              </span>
            </div>
          </div>
        </section>

        <p v-else class="text-xs text-slate-500 text-center py-6 rounded-xl border border-slate-800 bg-[#0c111d]">
          No weeks match this filter.
        </p>
      </div>
    </div>
  </SwipeDrawer>
</template>
