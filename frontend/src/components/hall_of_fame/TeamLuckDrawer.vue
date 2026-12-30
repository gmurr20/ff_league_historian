<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import type { SeasonLuckAccolade, TeamLuckEntry } from '@/types/api';
import SwipeDrawer from '@/components/ui/SwipeDrawer.vue';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import AccoladeEmblem from '@/components/hall_of_fame/AccoladeEmblem.vue';
import { ArrowLeft, ChevronRight } from 'lucide-vue-next';

const props = defineProps<{
  modelValue: boolean;
  accolade: SeasonLuckAccolade | null;
  initialMode: 'luckiest' | 'unluckiest';
  seasonYear?: number | null;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void;
}>();

type DrawerTab = 'league' | 'weekly';
const activeTab = ref<DrawerTab>('league');
const sortOrder = ref<'luckiest' | 'unluckiest'>('luckiest');
const selectedTeam = ref<TeamLuckEntry | null>(null);

watch(
  () => [props.modelValue, props.accolade, props.initialMode] as const,
  ([open, acc, mode]) => {
    if (open && acc) {
      sortOrder.value = mode;
      activeTab.value = 'league';
      selectedTeam.value =
        acc.leaderboard?.find((e) => e.team_id === acc.team_id) ??
        acc.leaderboard?.[0] ??
        null;
    }
  }
);

const leaderboardRows = computed<TeamLuckEntry[]>(() => {
  const list = [...(props.accolade?.leaderboard ?? [])];
  if (sortOrder.value === 'unluckiest') {
    list.reverse();
  }
  return list;
});

const activeEntry = computed<TeamLuckEntry | null>(() => {
  if (selectedTeam.value) return selectedTeam.value;
  if (!props.accolade) return null;
  return {
    rank: 1,
    manager_id: props.accolade.manager_id,
    manager_name: props.accolade.manager_name,
    team_id: props.accolade.team_id,
    team_name: props.accolade.team_name,
    logo_url: props.accolade.logo_url,
    actual_wins: props.accolade.actual_wins,
    actual_losses: props.accolade.actual_losses,
    actual_ties: props.accolade.actual_ties,
    median_wins: props.accolade.median_wins,
    median_losses: props.accolade.median_losses,
    median_ties: props.accolade.median_ties,
    actual_win_pct: props.accolade.actual_win_pct,
    median_win_pct: props.accolade.median_win_pct,
    luck_wins_delta: props.accolade.luck_wins_delta,
    luck_pct_delta: props.accolade.luck_pct_delta,
    lucky_wins: props.accolade.lucky_wins,
    unlucky_losses: props.accolade.unlucky_losses,
    points_for: props.accolade.points_for,
    final_standing: props.accolade.final_standing,
    weekly_breakdown: props.accolade.weekly_breakdown,
  };
});

function openTeamWeekly(row: TeamLuckEntry): void {
  selectedTeam.value = row;
  activeTab.value = 'weekly';
}

function formatRec(w: number, l: number, t: number): string {
  return t > 0 ? `${w}–${l}–${t}` : `${w}–${l}`;
}

function formatDelta(val: number): string {
  if (val > 0) return `+${val.toFixed(1)}`;
  if (val < 0) return `\u2212${Math.abs(val).toFixed(1)}`;
  return '0.0';
}

function deltaClass(val: number): string {
  if (val > 0) return 'text-emerald-400';
  if (val < 0) return 'text-rose-400';
  return 'text-slate-300';
}

function shortRes(r: 'WIN' | 'LOSS' | 'TIE'): string {
  return r === 'WIN' ? 'W' : r === 'LOSS' ? 'L' : 'T';
}

function resClass(r: 'WIN' | 'LOSS' | 'TIE'): string {
  if (r === 'WIN') return 'text-emerald-400';
  if (r === 'LOSS') return 'text-rose-400';
  return 'text-slate-400';
}
</script>

<template>
  <SwipeDrawer
    :model-value="modelValue"
    max-height="max-h-[92dvh]"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <template #header>
      <div class="flex items-center gap-2.5 min-w-0">
        <AccoladeEmblem
          :kind="sortOrder === 'unluckiest' ? 'unluckiest' : 'luckiest'"
          size="md"
        />
        <div class="min-w-0">
          <div
            class="text-[10px] font-mono font-bold uppercase tracking-[0.16em]"
            :class="sortOrder === 'unluckiest' ? 'text-rose-400' : 'text-emerald-400'"
          >
            REGULAR SEASON LUCK{{ seasonYear ? ` · ${seasonYear}` : '' }}
          </div>
          <h2 class="text-base font-black text-white tracking-tight truncate mt-0.5">
            {{ activeTab === 'weekly' && activeEntry ? activeEntry.team_name : 'League Luck Index' }}
          </h2>
        </div>
      </div>
    </template>

    <div v-if="accolade && activeEntry" class="space-y-4 pb-8">
      <!-- Top Tabs: League | Weekly Log (44px touch targets) -->
      <div class="grid grid-cols-2 gap-1 p-1 rounded-xl bg-slate-950 border border-slate-800">
        <button
          type="button"
          class="min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="activeTab === 'league' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
          @click="activeTab = 'league'"
        >
          League ({{ accolade.leaderboard?.length || 12 }})
        </button>
        <button
          type="button"
          class="min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="activeTab === 'weekly' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
          @click="activeTab = 'weekly'"
        >
          Weekly Log
        </button>
      </div>

      <!-- TAB 1: LEAGUE LUCK RANKINGS -->
      <template v-if="activeTab === 'league'">
        <div class="rounded-xl bg-[#0c111d] border border-slate-800/90 px-3.5 py-2.5 text-[11px] text-slate-400 leading-relaxed">
          <span class="font-mono font-bold uppercase tracking-wider text-slate-300 text-[10px] block mb-0.5">
            How Luck Is Calculated
          </span>
          <strong class="text-slate-200">Regular Season Actual Wins minus Weekly Median Wins</strong> (scoring above the league median each week earns a Median Win). Tap any manager for week-by-week receipts.
        </div>

        <!-- Luckiest First | Unluckiest First Toggle (44px) -->
        <div class="grid grid-cols-2 gap-1 p-1 rounded-xl bg-slate-950 border border-slate-800">
          <button
            type="button"
            class="min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
            :class="sortOrder === 'luckiest' ? 'bg-slate-800 text-emerald-300' : 'text-slate-400 hover:text-slate-200'"
            @click="sortOrder = 'luckiest'"
          >
            Luckiest First
          </button>
          <button
            type="button"
            class="min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
            :class="sortOrder === 'unluckiest' ? 'bg-slate-800 text-rose-300' : 'text-slate-400 hover:text-slate-200'"
            @click="sortOrder = 'unluckiest'"
          >
            Unluckiest First
          </button>
        </div>

        <section class="rounded-xl border border-slate-800 bg-[#0c111d] overflow-hidden">
          <div class="px-3 sm:px-3.5 py-2 bg-slate-900/80 border-b border-slate-800 grid grid-cols-[20px_1fr_72px_54px] sm:grid-cols-[28px_1fr_92px_92px_68px] gap-2 text-[9.5px] font-mono uppercase text-slate-500">
            <span>#</span>
            <span>Franchise</span>
            <span class="hidden sm:block text-right">Actual</span>
            <span class="text-right sm:text-right"><span class="sm:hidden">Act / Med</span><span class="hidden sm:inline">Median</span></span>
            <span class="text-right">Luck Δ</span>
          </div>

          <div class="divide-y divide-slate-800/60">
            <button
              v-for="(row, idx) in leaderboardRows"
              :key="row.team_id"
              type="button"
              class="w-full text-left px-3 sm:px-3.5 py-2.5 grid grid-cols-[20px_1fr_72px_54px] sm:grid-cols-[28px_1fr_92px_92px_68px] items-center gap-2 text-xs font-mono tabular-nums hover:bg-slate-900/70 transition-colors cursor-pointer"
              :class="idx === 0 ? 'bg-slate-900/45' : ''"
              @click="openTeamWeekly(row)"
            >
              <span class="font-bold" :class="idx === 0 ? 'text-amber-300' : 'text-slate-500'">
                {{ idx + 1 }}
              </span>

              <div class="flex items-center gap-2 min-w-0">
                <TeamAvatar
                  :src="row.logo_url"
                  :name="row.team_name"
                  size="xs"
                  rounded="lg"
                  class="hidden sm:flex shrink-0"
                />
                <div class="min-w-0 flex-1">
                  <div class="font-sans text-xs sm:text-sm font-bold text-white truncate flex items-center gap-1">
                    <span class="truncate">{{ row.team_name }}</span>
                    <ChevronRight class="w-3 h-3 text-slate-600 shrink-0" />
                  </div>
                  <div class="font-sans text-[10.5px] text-slate-400 truncate mt-0.5">
                    {{ row.manager_name }}
                  </div>
                  <div class="text-[10px] mt-0.5 whitespace-nowrap">
                    <span class="text-emerald-400/90">{{ row.lucky_wins }}LW</span>
                    <span class="text-slate-600"> · </span>
                    <span class="text-rose-400/90">{{ row.unlucky_losses }}UL</span>
                  </div>
                </div>
              </div>

              <span class="hidden sm:block text-right text-xs font-bold text-white whitespace-nowrap">
                {{ formatRec(row.actual_wins, row.actual_losses, row.actual_ties) }}
              </span>

              <div class="text-right leading-tight whitespace-nowrap">
                <div class="sm:hidden text-xs font-bold text-white">
                  {{ formatRec(row.actual_wins, row.actual_losses, row.actual_ties) }}
                </div>
                <div class="text-[10px] sm:text-xs text-slate-400 sm:text-slate-200">
                  <span class="sm:hidden">M </span>{{ formatRec(row.median_wins, row.median_losses, row.median_ties) }}
                </div>
              </div>

              <div class="text-right leading-tight whitespace-nowrap">
                <div class="text-sm font-black" :class="deltaClass(row.luck_wins_delta)">
                  {{ formatDelta(row.luck_wins_delta) }}
                </div>
                <div class="text-[9px] text-slate-500">wins</div>
              </div>
            </button>
          </div>
        </section>
      </template>

      <!-- TAB 2: MANAGER WEEKLY BREAKDOWN -->
      <template v-else>
        <button
          type="button"
          class="min-h-[44px] px-3 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-xs font-mono font-bold text-slate-300 inline-flex items-center gap-1.5 cursor-pointer transition-colors"
          @click="activeTab = 'league'"
        >
          <ArrowLeft class="w-3.5 h-3.5" />
          <span>All {{ accolade.leaderboard?.length || 12 }} Managers</span>
        </button>

        <!-- Summary KPI Strip -->
        <section class="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono tabular-nums">
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Luck Delta</div>
            <div class="text-lg font-black mt-0.5" :class="deltaClass(activeEntry.luck_wins_delta)">
              {{ formatDelta(activeEntry.luck_wins_delta) }}
            </div>
            <div class="text-[10px] text-slate-500">wins vs median</div>
          </div>
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Actual Reg.</div>
            <div class="text-lg font-black text-white mt-0.5">
              {{ formatRec(activeEntry.actual_wins, activeEntry.actual_losses, activeEntry.actual_ties) }}
            </div>
            <div class="text-[10px] text-slate-500">{{ (activeEntry.actual_win_pct * 100).toFixed(0) }}% win rate</div>
          </div>
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Median Rec.</div>
            <div class="text-lg font-black text-slate-200 mt-0.5">
              {{ formatRec(activeEntry.median_wins, activeEntry.median_losses, activeEntry.median_ties) }}
            </div>
            <div class="text-[10px] text-slate-500">{{ (activeEntry.median_win_pct * 100).toFixed(0) }}% vs med</div>
          </div>
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Swings</div>
            <div class="text-sm font-black mt-1 whitespace-nowrap">
              <span class="text-emerald-400">{{ activeEntry.lucky_wins }} Lucky W</span>
              <span class="text-slate-600 mx-1">/</span>
              <span class="text-rose-400">{{ activeEntry.unlucky_losses }} Unl. L</span>
            </div>
            <div class="text-[10px] text-slate-500">{{ activeEntry.points_for.toFixed(1) }} PF</div>
          </div>
        </section>

        <!-- Week-by-Week Table -->
        <section class="rounded-xl border border-slate-800 bg-[#0c111d] overflow-hidden">
          <div class="px-3 py-2 bg-slate-900/80 border-b border-slate-800 grid grid-cols-[30px_1fr_76px_64px] gap-2 text-[9.5px] font-mono uppercase text-slate-500">
            <span>Wk</span>
            <span>Matchup</span>
            <span class="text-right">Score / Med</span>
            <span class="text-right">Tag</span>
          </div>

          <div v-if="activeEntry.weekly_breakdown.length > 0" class="divide-y divide-slate-800/60">
            <div
              v-for="wk in activeEntry.weekly_breakdown"
              :key="`luck-wk-${wk.week}`"
              class="px-3 py-2.5 grid grid-cols-[30px_1fr_76px_64px] items-center gap-2 text-xs font-mono tabular-nums"
              :class="
                wk.is_lucky_win
                  ? 'bg-emerald-950/20'
                  : wk.is_unlucky_loss
                    ? 'bg-rose-950/20'
                    : ''
              "
            >
              <span class="font-bold text-slate-300">W{{ wk.week }}</span>

              <div class="min-w-0">
                <div class="flex items-center gap-1.5">
                  <span class="font-black shrink-0" :class="resClass(wk.actual_result)">
                    {{ shortRes(wk.actual_result) }}
                  </span>
                  <span class="font-sans text-slate-200 truncate">
                    vs {{ wk.opponent_team_name || 'Opponent' }}
                  </span>
                </div>
                <div v-if="wk.opponent_score != null" class="text-[10px] text-slate-500">
                  Opp {{ wk.opponent_score.toFixed(1) }}
                </div>
              </div>

              <div class="text-right leading-tight whitespace-nowrap">
                <div class="font-bold text-white">{{ wk.score.toFixed(1) }}</div>
                <div class="text-[10px] text-slate-500">Med {{ wk.median_score.toFixed(1) }}</div>
              </div>

              <div class="text-right">
                <span
                  v-if="wk.is_lucky_win"
                  class="inline-block px-1.5 py-0.5 rounded text-[9px] font-black uppercase bg-emerald-500/15 text-emerald-300 border border-emerald-500/35 whitespace-nowrap"
                >
                  LUCKY W
                </span>
                <span
                  v-else-if="wk.is_unlucky_loss"
                  class="inline-block px-1.5 py-0.5 rounded text-[9px] font-black uppercase bg-rose-500/15 text-rose-300 border border-rose-500/35 whitespace-nowrap"
                >
                  UNLUCKY L
                </span>
                <span v-else class="text-[10px] text-slate-600">—</span>
              </div>
            </div>
          </div>
          <p v-else class="text-xs text-slate-500 text-center py-6">No regular season weeks recorded.</p>
        </section>
      </template>
    </div>
  </SwipeDrawer>
</template>
