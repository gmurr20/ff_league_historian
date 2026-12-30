<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import type {
  MostBountiesAccolade,
  MostPointsForAccolade,
  LeastActiveManagerAccolade,
  ManagerActivityEntry,
  BestLoserAccolade,
  BestLoserLeaderboardEntry,
} from '@/types/api';
import SwipeDrawer from '@/components/ui/SwipeDrawer.vue';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import AccoladeEmblem from '@/components/hall_of_fame/AccoladeEmblem.vue';
import { ArrowLeft, ChevronRight } from 'lucide-vue-next';

const props = defineProps<{
  modelValue: boolean;
  mode: 'bounties' | 'points' | 'activity' | 'best_loser';
  bounties: MostBountiesAccolade | null;
  pointsFor: MostPointsForAccolade | null;
  leastActive: LeastActiveManagerAccolade | null;
  bestLoser?: BestLoserAccolade | null;
  seasonYear?: number | null;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void;
}>();

const activityOrder = ref<'least' | 'most'>('least');
const bestLoserTab = ref<'league' | 'receipts'>('receipts');
const selectedBestLoser = ref<BestLoserLeaderboardEntry | null>(null);

watch(
  () => [props.modelValue, props.bestLoser, props.mode] as const,
  ([open, bl]) => {
    if (open) {
      activityOrder.value = 'least';
      bestLoserTab.value = 'receipts';
      selectedBestLoser.value = bl
        ? (bl.leaderboard?.find((e) => e.team_id === bl.team_id) ?? bl.leaderboard?.[0] ?? null)
        : null;
    }
  }
);

const activeBestLoserEntry = computed<BestLoserLeaderboardEntry | null>(() => {
  if (selectedBestLoser.value) return selectedBestLoser.value;
  const bl = props.bestLoser;
  if (!bl) return null;
  return {
    rank: 1,
    manager_id: bl.manager_id,
    manager_name: bl.manager_name,
    team_id: bl.team_id,
    team_name: bl.team_name,
    logo_url: bl.logo_url,
    high_loss_count: bl.high_loss_count,
    total_cash_won: bl.total_cash_won,
    avg_loss_points: bl.avg_loss_points,
    highest_loss_week: bl.highest_loss_week,
    highest_loss_points: bl.highest_loss_points,
    wins: bl.wins,
    losses: bl.losses,
    ties: bl.ties,
    final_standing: bl.final_standing,
    receipts: bl.receipts,
  };
});

function openBestLoserReceipts(row: BestLoserLeaderboardEntry): void {
  if (row.high_loss_count <= 0) return;
  selectedBestLoser.value = row;
  bestLoserTab.value = 'receipts';
}

const maxWeeklyScore = computed(() => {
  const scores = props.pointsFor?.weekly_scores ?? [];
  return Math.max(100, ...scores.map((s) => s.points));
});

const activityRows = computed<ManagerActivityEntry[]>(() => {
  const list = [...(props.leastActive?.leaderboard ?? [])];
  if (activityOrder.value === 'most') {
    list.reverse();
  }
  return list;
});

function barPct(pts: number): string {
  if (pts <= 0) return '0%';
  return `${Math.min(100, Math.max(6, (pts / maxWeeklyScore.value) * 100))}%`;
}

function resultClass(res: string | null | undefined): string {
  if (res === 'WIN') return 'text-emerald-400';
  if (res === 'LOSS') return 'text-rose-400';
  return 'text-slate-400';
}

function shortResult(res: string | null | undefined): string {
  if (!res) return '';
  if (res === 'WIN') return 'W';
  if (res === 'LOSS') return 'L';
  if (res === 'TIE') return 'T';
  return res;
}

function formatRecord(w: number, l: number, t: number): string {
  return t > 0 ? `${w}-${l}-${t}` : `${w}-${l}`;
}
</script>

<template>
  <SwipeDrawer
    :model-value="modelValue"
    max-height="max-h-[92dvh]"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <template #header>
      <!-- Bounties Header -->
      <div v-if="mode === 'bounties' && bounties" class="flex items-center gap-3 min-w-0">
        <AccoladeEmblem kind="bounties" size="md" />
        <div class="min-w-0">
          <div class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-emerald-400">
            MOST BOUNTIES · {{ seasonYear }}
          </div>
          <h2 class="text-base font-black text-white tracking-tight truncate">
            {{ bounties.team_name }}
          </h2>
          <p class="text-xs text-slate-400 truncate">{{ bounties.manager_name }} · Weekly Bounty Ledger</p>
        </div>
      </div>

      <!-- Points For (Lamar Jackson Award) Header -->
      <div v-else-if="mode === 'points' && pointsFor" class="flex items-center gap-3 min-w-0">
        <div class="w-10 h-10 rounded-full overflow-hidden border border-amber-400/60 bg-slate-900 shrink-0">
          <img
            src="https://a.espncdn.com/i/headshots/nfl/players/full/3916387.png"
            alt="Lamar Jackson Award"
            class="w-full h-full object-cover object-top scale-110"
          />
        </div>
        <div class="min-w-0">
          <div class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-amber-400">
            LAMAR JACKSON AWARD · {{ seasonYear }}
          </div>
          <h2 class="text-base font-black text-white tracking-tight truncate">
            {{ pointsFor.team_name }}
          </h2>
          <p class="text-xs text-slate-400 truncate">{{ pointsFor.manager_name }} · Season Scoring Log</p>
        </div>
      </div>

      <!-- League Activity Header -->
      <div v-else-if="mode === 'activity' && leastActive" class="flex items-center gap-2.5 min-w-0">
        <AccoladeEmblem kind="least_active" size="md" />
        <div class="min-w-0">
          <div class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-slate-400">
            LEAGUE ROSTER ACTIVITY · {{ seasonYear }}
          </div>
          <h2 class="text-base font-black text-white tracking-tight mt-0.5 truncate">
            Manager Activity Rankings
          </h2>
        </div>
      </div>

      <!-- Best Loser Header -->
      <div v-else-if="mode === 'best_loser' && bestLoser && activeBestLoserEntry" class="flex items-center gap-2.5 min-w-0">
        <AccoladeEmblem kind="best_loser" size="md" />
        <div class="min-w-0">
          <div class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-slate-300">
            BEST LOSER · {{ seasonYear }}
          </div>
          <h2 class="text-base font-black text-white tracking-tight mt-0.5 truncate">
            {{ bestLoserTab === 'league' ? 'High-Score Loss Standings' : activeBestLoserEntry.team_name }}
          </h2>
          <p class="text-xs text-slate-400 truncate">
            {{
              bestLoserTab === 'league'
                ? 'Most weekly high-score losses'
                : `${activeBestLoserEntry.manager_name} · ${activeBestLoserEntry.high_loss_count} high ${activeBestLoserEntry.high_loss_count === 1 ? 'loss' : 'losses'}`
            }}
          </p>
        </div>
      </div>
    </template>

    <!-- MODE 1: MOST BOUNTIES LEDGER -->
    <div v-if="mode === 'bounties' && bounties" class="space-y-4 pb-8">
      <section class="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono tabular-nums">
        <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
          <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Total Bounties</div>
          <div class="text-xl font-black text-emerald-400 mt-0.5">{{ bounties.total_bounties }}</div>
        </div>
        <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
          <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Bounty Cash</div>
          <div class="text-xl font-black text-emerald-400 mt-0.5">+${{ bounties.total_bounty_cash.toFixed(0) }}</div>
        </div>
        <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
          <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">High Scores</div>
          <div class="text-xl font-black text-white mt-0.5">{{ bounties.high_score_bounties }}</div>
        </div>
        <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
          <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">High-Score Losses</div>
          <div class="text-xl font-black text-slate-300 mt-0.5">{{ bounties.high_score_loss_bounties }}</div>
        </div>
      </section>

      <section class="rounded-xl border border-slate-800 bg-[#0c111d] overflow-hidden">
        <div class="px-3 py-2 bg-slate-900/80 border-b border-slate-800 grid grid-cols-[34px_1fr_48px_46px] gap-2 text-[9.5px] font-mono uppercase text-slate-500">
          <span>Wk</span>
          <span>Bounty &amp; Opponent</span>
          <span class="text-right">Score</span>
          <span class="text-right">Cash</span>
        </div>

        <div v-if="bounties.bounty_receipts.length > 0" class="divide-y divide-slate-800/60">
          <div
            v-for="r in bounties.bounty_receipts"
            :key="`${r.week}-${r.entry_type}`"
            class="px-3 py-2.5 grid grid-cols-[34px_1fr_48px_46px] items-center gap-2 text-xs font-mono tabular-nums"
          >
            <span class="font-bold text-slate-200">W{{ r.week }}</span>
            <div class="min-w-0">
              <div class="flex items-center gap-1.5">
                <span
                  class="inline-block px-1.5 py-0.5 rounded border text-[9px] font-bold uppercase shrink-0"
                  :class="
                    r.entry_type === 'WEEKLY_HIGH_SCORE'
                      ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35'
                      : 'bg-amber-500/15 text-amber-300 border-amber-500/35'
                  "
                >
                  {{ r.entry_type === 'WEEKLY_HIGH_SCORE' ? 'High Score' : 'High Loss' }}
                </span>
                <span v-if="r.result" class="text-[10px] font-bold shrink-0" :class="resultClass(r.result)">
                  {{ shortResult(r.result) }}
                </span>
              </div>
              <div v-if="r.opponent_team_name" class="text-[11px] font-sans text-slate-400 truncate mt-0.5">
                vs {{ r.opponent_team_name }}
              </div>
            </div>
            <span class="text-right font-bold text-slate-100">
              {{ r.points > 0 ? r.points.toFixed(1) : '—' }}
            </span>
            <span class="text-right font-black text-emerald-400">
              +${{ r.amount.toFixed(0) }}
            </span>
          </div>
        </div>
        <p v-else class="text-xs text-slate-500 text-center py-6">No weekly bounty receipts recorded.</p>
      </section>
    </div>

    <!-- MODE 2: LAMAR JACKSON AWARD (MOST POINTS FOR) -->
    <div v-else-if="mode === 'points' && pointsFor" class="space-y-4 pb-8">
      <section class="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono tabular-nums">
        <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
          <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Season PF</div>
          <div class="text-lg font-black text-amber-300 mt-0.5">{{ pointsFor.points_for.toFixed(1) }}</div>
          <div class="text-[10px] text-slate-500">{{ pointsFor.weeks_played }} wks</div>
        </div>
        <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
          <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Weekly Avg</div>
          <div class="text-lg font-black text-white mt-0.5">{{ pointsFor.ppg.toFixed(1) }}</div>
          <div class="text-[10px] text-slate-500">pts / wk</div>
        </div>
        <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
          <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">High Week</div>
          <div class="text-lg font-black text-emerald-400 mt-0.5">{{ pointsFor.high_week_points.toFixed(1) }}</div>
          <div class="text-[10px] text-slate-500">Week {{ pointsFor.high_week }}</div>
        </div>
        <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
          <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Record</div>
          <div class="text-lg font-black text-slate-100 mt-0.5">
            {{ formatRecord(pointsFor.wins, pointsFor.losses, pointsFor.ties) }}
          </div>
          <div class="text-[10px] text-slate-500">
            {{ pointsFor.payout_amount > 0 ? `+$${pointsFor.payout_amount.toFixed(0)} title` : pointsFor.final_standing ? `Finish #${pointsFor.final_standing}` : 'Regular season' }}
          </div>
        </div>
      </section>

      <section class="rounded-xl border border-slate-800 bg-[#0c111d] overflow-hidden">
        <div class="px-3 py-2 bg-slate-900/80 border-b border-slate-800 grid grid-cols-[36px_1fr_34px_48px] gap-2 text-[9.5px] font-mono uppercase text-slate-500">
          <span>Wk</span>
          <span>Opponent &amp; Output</span>
          <span class="text-center">Rk</span>
          <span class="text-right">Score</span>
        </div>

        <div v-if="pointsFor.weekly_scores.length > 0" class="divide-y divide-slate-800/60">
          <div
            v-for="wk in pointsFor.weekly_scores"
            :key="`pf-${wk.week}`"
            class="px-3 py-2.5 grid grid-cols-[36px_1fr_34px_48px] items-center gap-2 text-xs font-mono tabular-nums"
            :class="wk.was_weekly_high_score ? 'bg-amber-950/15' : ''"
          >
            <div class="flex items-center gap-0.5">
              <span class="font-bold text-slate-200">W{{ wk.week }}</span>
              <span v-if="wk.is_playoff" class="text-[8px] font-black text-amber-300">P</span>
            </div>

            <div class="min-w-0 space-y-1">
              <div class="flex items-center justify-between gap-1.5 text-[11px] font-sans">
                <span class="text-slate-300 truncate">
                  {{ wk.opponent_team_name ? `vs ${wk.opponent_team_name}` : 'Bye Week' }}
                </span>
                <span v-if="wk.result" class="font-mono text-[10px] font-bold shrink-0" :class="resultClass(wk.result)">
                  {{ shortResult(wk.result) }}
                </span>
              </div>
              <div class="h-1.5 rounded-full bg-slate-900 overflow-hidden">
                <div
                  class="h-full rounded-full"
                  :class="wk.was_weekly_high_score ? 'bg-amber-400' : 'bg-emerald-500/80'"
                  :style="{ width: barPct(wk.points) }"
                />
              </div>
            </div>

            <div class="text-center">
              <span
                class="inline-block px-1 py-0.5 rounded text-[10px] font-bold border"
                :class="
                  wk.league_rank === 1
                    ? 'bg-amber-500/15 text-amber-300 border-amber-500/35'
                    : wk.league_rank <= 3
                      ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/25'
                      : 'bg-slate-900 text-slate-400 border-slate-800'
                "
              >
                #{{ wk.league_rank }}
              </span>
            </div>

            <span
              class="text-right font-black"
              :class="wk.was_weekly_high_score ? 'text-amber-300' : 'text-slate-100'"
            >
              {{ wk.points.toFixed(1) }}
            </span>
          </div>
        </div>
        <p v-else class="text-xs text-slate-500 text-center py-6">No weekly scoring entries recorded.</p>
      </section>
    </div>

    <!-- MODE 3: FULL LEAGUE MANAGER ACTIVITY RANKINGS -->
    <div v-else-if="mode === 'activity' && leastActive" class="space-y-4 pb-8">
      <!-- Transparent Weighted Formula Explanation -->
      <div class="rounded-xl bg-[#0c111d] border border-slate-800/90 px-3.5 py-2.5 text-[11px] text-slate-400 leading-relaxed">
        <span class="font-mono font-bold uppercase tracking-wider text-slate-300 text-[10px] block mb-0.5">
          How Activity Is Ranked
        </span>
        <strong class="text-slate-200">5 pts</strong> per Trade · <strong class="text-slate-200">2 pts</strong> per Waiver · <strong class="text-slate-200">1 pt</strong> per FA Add · <strong class="text-slate-200">0.1 pt</strong> per $1 FAAB spent.
      </div>

      <!-- Least Active <-> Most Active Toggle (44px touch targets) -->
      <div class="grid grid-cols-2 gap-1 p-1 rounded-xl bg-slate-950 border border-slate-800">
        <button
          type="button"
          class="min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="activityOrder === 'least' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
          @click="activityOrder = 'least'"
        >
          Least Active First
        </button>
        <button
          type="button"
          class="min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="activityOrder === 'most' ? 'bg-slate-800 text-emerald-300' : 'text-slate-400 hover:text-slate-200'"
          @click="activityOrder = 'most'"
        >
          Most Active First
        </button>
      </div>

      <section class="rounded-xl border border-slate-800 bg-[#0c111d] overflow-hidden">
        <div class="px-3 sm:px-3.5 py-2 bg-slate-900/80 border-b border-slate-800 grid grid-cols-[20px_1fr_50px_66px] sm:grid-cols-[28px_1fr_92px_68px_82px] gap-2 text-[9.5px] font-mono uppercase text-slate-500">
          <span>#</span>
          <span>Franchise &amp; Record</span>
          <span class="hidden sm:block text-right">Tr / W / FA</span>
          <span class="text-right">FAAB</span>
          <span class="text-right">Activity</span>
        </div>

        <div v-if="activityRows.length > 0" class="divide-y divide-slate-800/60">
          <div
            v-for="(row, idx) in activityRows"
            :key="row.manager_id"
            class="px-3 sm:px-3.5 py-2.5 grid grid-cols-[20px_1fr_50px_66px] sm:grid-cols-[28px_1fr_92px_68px_82px] items-center gap-2 text-xs font-mono tabular-nums"
            :class="idx === 0 ? 'bg-slate-900/50' : ''"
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
                class="hidden sm:flex"
              />
              <div class="min-w-0 flex-1">
                <div class="font-sans text-xs sm:text-sm font-bold text-white truncate">
                  {{ row.team_name }}
                </div>
                <div class="text-[10.5px] text-slate-400 truncate mt-0.5">
                  <span class="font-sans">{{ row.manager_name }}</span>
                  <span class="text-slate-500"> · {{ formatRecord(row.wins, row.losses, row.ties) }}</span>
                  <span v-if="row.final_standing != null" class="text-slate-500"> (#{{ row.final_standing }})</span>
                </div>
                <div class="sm:hidden text-[10px] text-slate-500 mt-0.5 whitespace-nowrap">
                  {{ row.trades_completed }}Tr · {{ row.waiver_claims }}W · {{ row.free_agent_adds }}FA
                </div>
              </div>
            </div>

            <span class="hidden sm:block text-right text-[11px] text-slate-400 whitespace-nowrap">
              {{ row.trades_completed }} / {{ row.waiver_claims }} / {{ row.free_agent_adds }}
            </span>

            <div class="text-right leading-tight">
              <div class="text-xs font-bold text-amber-300 whitespace-nowrap">${{ row.faab_spent }}</div>
              <div class="text-[9.5px] text-slate-500 whitespace-nowrap">${{ row.faab_remaining }} left</div>
            </div>

            <div class="text-right leading-tight">
              <div class="text-xs sm:text-sm font-black text-white whitespace-nowrap">
                {{ (row.activity_score ?? 0).toFixed(1) }}<span class="text-[9px] font-semibold text-slate-400 ml-0.5">pts</span>
              </div>
              <div class="text-[9.5px] text-slate-500 whitespace-nowrap">{{ row.total_moves }} moves</div>
            </div>
          </div>
        </div>
        <p v-else class="text-xs text-slate-500 text-center py-6">No league activity rankings recorded.</p>
      </section>
    </div>

    <!-- MODE 4: BEST LOSER (MOST WEEKLY HIGH-SCORE LOSSES) -->
    <div v-else-if="mode === 'best_loser' && bestLoser && activeBestLoserEntry" class="space-y-4 pb-8">
      <!-- Top Tabs: League | Receipts (44px) -->
      <div class="grid grid-cols-2 gap-1 p-1 rounded-xl bg-slate-950 border border-slate-800">
        <button
          type="button"
          class="min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="bestLoserTab === 'league' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
          @click="bestLoserTab = 'league'"
        >
          League ({{ bestLoser.leaderboard?.length || 12 }})
        </button>
        <button
          type="button"
          class="min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="bestLoserTab === 'receipts' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
          @click="bestLoserTab = 'receipts'"
        >
          Receipts ({{ activeBestLoserEntry.high_loss_count }})
        </button>
      </div>

      <!-- TAB A: LEAGUE BEST LOSER STANDINGS -->
      <template v-if="bestLoserTab === 'league'">
        <section class="rounded-xl border border-slate-800 bg-[#0c111d] overflow-hidden">
          <div class="px-3 sm:px-3.5 py-2 bg-slate-900/80 border-b border-slate-800 grid grid-cols-[20px_1fr_64px_54px] sm:grid-cols-[28px_1fr_76px_70px_68px] gap-2 text-[9.5px] font-mono uppercase text-slate-500">
            <span>#</span>
            <span>Franchise</span>
            <span class="hidden sm:block text-right">Avg Loss</span>
            <span class="text-right">Cash</span>
            <span class="text-right">Losses</span>
          </div>

          <div class="divide-y divide-slate-800/60">
            <button
              v-for="row in bestLoser.leaderboard"
              :key="`bl-${row.team_id}`"
              type="button"
              class="w-full text-left px-3 sm:px-3.5 py-2.5 grid grid-cols-[20px_1fr_64px_54px] sm:grid-cols-[28px_1fr_76px_70px_68px] items-center gap-2 text-xs font-mono tabular-nums transition-colors"
              :class="[
                row.rank === 1 ? 'bg-slate-900/50' : '',
                row.high_loss_count > 0 ? 'hover:bg-slate-900/70 cursor-pointer' : 'opacity-65 cursor-default',
              ]"
              @click="openBestLoserReceipts(row)"
            >
              <span class="font-bold" :class="row.rank === 1 ? 'text-sky-300' : 'text-slate-500'">
                {{ row.rank }}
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
                    <ChevronRight v-if="row.high_loss_count > 0" class="w-3 h-3 text-slate-600 shrink-0" />
                  </div>
                  <div class="text-[10.5px] text-slate-400 truncate mt-0.5">
                    <span class="font-sans">{{ row.manager_name }}</span>
                    <span class="text-slate-500"> · {{ formatRecord(row.wins, row.losses, row.ties) }}</span>
                    <span v-if="row.avg_loss_points > 0" class="sm:hidden text-slate-500"> · {{ row.avg_loss_points.toFixed(1) }} avg</span>
                  </div>
                </div>
              </div>

              <span class="hidden sm:block text-right text-xs text-slate-300 whitespace-nowrap">
                {{ row.avg_loss_points > 0 ? row.avg_loss_points.toFixed(1) : '—' }}
              </span>

              <span class="text-right text-xs font-bold whitespace-nowrap" :class="row.total_cash_won > 0 ? 'text-emerald-400' : 'text-slate-600'">
                {{ row.total_cash_won > 0 ? `+$${row.total_cash_won.toFixed(0)}` : '—' }}
              </span>

              <div class="text-right leading-tight whitespace-nowrap">
                <div class="text-sm font-black" :class="row.high_loss_count > 0 ? 'text-sky-300' : 'text-slate-600'">
                  {{ row.high_loss_count }}
                </div>
              </div>
            </button>
          </div>
        </section>
      </template>

      <!-- TAB B: BRUTAL LOSS RECEIPTS -->
      <template v-else>
        <button
          type="button"
          class="min-h-[44px] px-3 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-xs font-mono font-bold text-slate-300 inline-flex items-center gap-1.5 cursor-pointer transition-colors"
          @click="bestLoserTab = 'league'"
        >
          <ArrowLeft class="w-3.5 h-3.5" />
          <span>All {{ bestLoser.leaderboard?.length || 12 }} Managers</span>
        </button>

        <section class="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono tabular-nums">
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">High Losses</div>
            <div class="text-xl font-black text-sky-300 mt-0.5">{{ activeBestLoserEntry.high_loss_count }}</div>
          </div>
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Cash Won</div>
            <div class="text-xl font-black text-emerald-400 mt-0.5">+${{ activeBestLoserEntry.total_cash_won.toFixed(0) }}</div>
          </div>
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Avg Loss Pts</div>
            <div class="text-xl font-black text-white mt-0.5">{{ activeBestLoserEntry.avg_loss_points.toFixed(1) }}</div>
          </div>
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-3">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Peak Loss</div>
            <div class="text-xl font-black text-amber-300 mt-0.5">{{ activeBestLoserEntry.highest_loss_points.toFixed(1) }}</div>
            <div v-if="activeBestLoserEntry.highest_loss_week > 0" class="text-[10px] text-slate-500">
              Week {{ activeBestLoserEntry.highest_loss_week }}
            </div>
          </div>
        </section>

        <section class="rounded-xl border border-slate-800 bg-[#0c111d] overflow-hidden">
          <div class="px-3 py-2 bg-slate-900/80 border-b border-slate-800 grid grid-cols-[32px_1fr_76px_46px] gap-2 text-[9.5px] font-mono uppercase text-slate-500">
            <span>Wk</span>
            <span>Opponent</span>
            <span class="text-right">Score</span>
            <span class="text-right">Cash</span>
          </div>

          <div v-if="activeBestLoserEntry.receipts.length > 0" class="divide-y divide-slate-800/60">
            <div
              v-for="r in activeBestLoserEntry.receipts"
              :key="`bl-r-${r.week}`"
              class="px-3 py-2.5 grid grid-cols-[32px_1fr_76px_46px] items-center gap-2 text-xs font-mono tabular-nums"
            >
              <span class="font-bold text-slate-200">W{{ r.week }}</span>

              <div class="min-w-0">
                <div class="font-sans text-slate-200 truncate">
                  {{ r.opponent_team_name ? `vs ${r.opponent_team_name}` : 'Weekly High Loss' }}
                </div>
                <div v-if="r.loss_margin != null" class="text-[10px] text-rose-400">
                  Lost by {{ r.loss_margin.toFixed(1) }}
                </div>
              </div>

              <div class="text-right leading-tight whitespace-nowrap">
                <div class="font-bold text-white">{{ r.points.toFixed(1) }}</div>
                <div v-if="r.opponent_points != null" class="text-[10px] text-slate-500">
                  Opp {{ r.opponent_points.toFixed(1) }}
                </div>
              </div>

              <span class="text-right font-black whitespace-nowrap" :class="r.amount > 0 ? 'text-emerald-400' : 'text-slate-500'">
                {{ r.amount > 0 ? `+$${r.amount.toFixed(0)}` : '—' }}
              </span>
            </div>
          </div>
          <p v-else class="text-xs text-slate-500 text-center py-6">No high-score loss receipts recorded.</p>
        </section>
      </template>
    </div>
  </SwipeDrawer>
</template>
