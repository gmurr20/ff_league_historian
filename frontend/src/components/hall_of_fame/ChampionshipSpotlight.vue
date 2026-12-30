<script setup lang="ts">
import { ref, computed } from 'vue';
import type { FeaturedChampion, TrophyLineupPlayer } from '@/types/api';
import HeroPlayerCard from '@/components/hall_of_fame/HeroPlayerCard.vue';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import { positionTextClass, signed, signedClass } from '@/components/trades/tradeUi';
import { Trophy, Crown, Swords, ChevronDown } from 'lucide-vue-next';

const props = defineProps<{
  champion: FeaturedChampion;
}>();

type MobileBoxTab = 'both' | 'champion' | 'runner_up';
const mobileBoxTab = ref<MobileBoxTab>('both');

const matchup = computed(() => props.champion.championship_matchup);

const hasLineups = computed(
  () =>
    (matchup.value?.champion_starters?.length ?? 0) > 0 ||
    (matchup.value?.runner_up_starters?.length ?? 0) > 0
);

const hasBench = computed(
  () =>
    (matchup.value?.champion_bench?.length ?? 0) > 0 ||
    (matchup.value?.runner_up_bench?.length ?? 0) > 0
);

const finalsWeekLabel = computed(() => {
  const wks = matchup.value?.weeks;
  if (wks && wks.length > 1) {
    return `WEEKS ${wks[0]}–${wks[wks.length - 1]}`;
  }
  return `WEEK ${matchup.value.week}`;
});

function delta(p: TrophyLineupPlayer): number {
  return p.actual_points - p.projected_points;
}
</script>

<template>
  <div class="relative rounded-3xl overflow-hidden border border-slate-800 bg-[#0c111d] shadow-2xl p-4 sm:p-6 lg:p-7">
    <div class="absolute top-0 inset-x-0 h-[2px] bg-amber-400/75" />

    <!-- Top Header Bar -->
    <div class="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-800">
      <div class="flex items-center gap-3 min-w-0">
        <div class="w-10 h-10 rounded-xl bg-slate-900 border border-amber-500/40 flex items-center justify-center text-amber-400 shrink-0">
          <Trophy class="w-5 h-5" />
        </div>
        <div class="min-w-0">
          <span class="text-[10px] font-bold font-mono tracking-[0.16em] text-amber-400 uppercase">
            CHAMPIONSHIP SPOTLIGHT
          </span>
          <h2 class="text-base sm:text-xl font-black text-white tracking-tight flex flex-wrap items-center gap-1.5 sm:gap-2">
            <span>{{ champion.season_year }} League Champion</span>
            <span class="text-xs font-mono font-bold text-slate-400 bg-slate-900 px-2.5 py-0.5 rounded-md border border-slate-800 shrink-0">
              Title #{{ champion.hall_of_fame_number }}
            </span>
          </h2>
        </div>
      </div>
    </div>

    <!-- Champion Franchise Identity Card -->
    <div class="mt-5 rounded-2xl bg-slate-950/75 border border-slate-800 p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div class="flex items-center gap-3.5 min-w-0">
        <div class="relative shrink-0">
          <div class="w-14 h-14 sm:w-16 sm:h-16 aspect-square rounded-2xl bg-gradient-to-tr from-amber-500 to-amber-300 p-0.5">
            <div class="w-full h-full rounded-[14px] bg-slate-950 overflow-hidden flex items-center justify-center">
              <TeamAvatar
                :src="champion.avatar_url || champion.logo_url"
                :name="champion.team_name"
                size="md"
                rounded="lg"
                class="!w-full !h-full"
              />
            </div>
          </div>
          <span class="absolute -bottom-1 -right-1 bg-amber-500 text-slate-950 p-1 rounded-full shadow">
            <Crown class="w-3 h-3 fill-slate-950" />
          </span>
        </div>

        <div class="min-w-0">
          <div class="flex items-center gap-2 flex-wrap">
            <span class="text-xs font-mono font-bold text-amber-400 bg-amber-500/10 px-2 py-0.5 rounded border border-amber-500/30 shrink-0">
              {{ champion.regular_season_finish }}
            </span>
            <span v-if="champion.co_manager_name" class="text-[11px] font-medium text-slate-400 truncate">
              Co-Mgr: {{ champion.co_manager_name }}
            </span>
          </div>
          <h3 class="text-base sm:text-xl font-extrabold text-white tracking-tight mt-0.5 break-words leading-snug" :title="champion.team_name">
            {{ champion.team_name }}
          </h3>
          <p class="text-xs font-medium text-slate-300 truncate" :title="champion.manager_name">
            Manager: <span class="text-white font-semibold">{{ champion.manager_name }}</span>
          </p>
        </div>
      </div>

      <div class="grid grid-cols-2 sm:flex sm:items-center gap-2.5 sm:gap-4 shrink-0 pt-2 sm:pt-0 border-t sm:border-t-0 border-slate-800/80">
        <div class="bg-slate-900/90 border border-slate-800 rounded-xl px-3 py-2 sm:px-3.5 text-center sm:text-right">
          <div class="text-[10px] font-mono text-slate-400 uppercase tracking-wider">RECORD</div>
          <div class="text-sm font-black font-mono text-white mt-0.5">{{ champion.record }}</div>
        </div>
        <div class="bg-slate-900/90 border border-slate-800 rounded-xl px-3 py-2 sm:px-3.5 text-center sm:text-right">
          <div class="text-[10px] font-mono text-slate-400 uppercase tracking-wider">TOTAL EARNINGS</div>
          <div class="text-sm font-black font-mono text-emerald-400 mt-0.5">${{ champion.total_earnings.toFixed(2) }}</div>
        </div>
      </div>
    </div>

    <!-- Championship Finals Scoreboard Summary -->
    <div class="mt-4 rounded-2xl bg-slate-950/70 border border-slate-800/90 p-3.5 sm:p-4">
      <div class="flex items-center justify-between gap-2 text-xs font-mono font-bold text-amber-300 mb-2.5">
        <span class="inline-flex items-center gap-2 min-w-0">
          <Swords class="w-3.5 h-3.5 text-amber-400 shrink-0" />
          <span class="truncate">FINALS · {{ finalsWeekLabel }}</span>
        </span>
        <span class="text-[11px] text-emerald-400 shrink-0 tabular-nums">
          +{{ (matchup.margin ?? matchup.margin_of_victory).toFixed(2) }} margin
        </span>
      </div>

      <div class="grid grid-cols-2 gap-2.5 sm:gap-3 items-stretch">
        <div class="bg-emerald-950/25 border border-emerald-500/35 rounded-xl p-2.5 sm:p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-1.5 sm:gap-2">
          <div class="min-w-0">
            <span class="text-[9px] font-black font-mono uppercase text-emerald-400 tracking-wider block">
              CHAMPION
            </span>
            <div class="text-xs sm:text-sm font-bold text-white truncate" :title="champion.team_name">
              {{ matchup.champion_team_name || champion.team_name }}
            </div>
            <div v-if="matchup.champion_projected_score > 0" class="text-[10px] font-mono text-slate-400">
              Proj {{ matchup.champion_projected_score.toFixed(1) }}
            </div>
          </div>
          <div class="shrink-0 text-left sm:text-right font-mono tabular-nums">
            <div class="text-base sm:text-xl font-black text-emerald-400">
              {{ (matchup.champion_score ?? matchup.winning_score).toFixed(2) }}
            </div>
          </div>
        </div>

        <div class="bg-slate-900/70 border border-slate-800 rounded-xl p-2.5 sm:p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-1.5 sm:gap-2">
          <div class="min-w-0">
            <span class="text-[9px] font-black font-mono uppercase text-slate-400 tracking-wider block">
              RUNNER-UP
            </span>
            <div class="text-xs sm:text-sm font-bold text-slate-300 truncate" :title="matchup.runner_up_team_name">
              {{ matchup.runner_up_team_name }}
            </div>
            <div v-if="matchup.runner_up_projected_score > 0" class="text-[10px] font-mono text-slate-500">
              Proj {{ matchup.runner_up_projected_score.toFixed(1) }}
            </div>
          </div>
          <div class="shrink-0 text-left sm:text-right font-mono tabular-nums">
            <div class="text-base sm:text-xl font-black text-slate-400">
              {{ matchup.runner_up_score.toFixed(2) }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Top 4 Championship Game Performers -->
    <div class="mt-6">
      <div class="mb-3.5">
        <h3 class="text-sm sm:text-base font-extrabold text-white tracking-tight">
          Top 4 Championship Game Performers
        </h3>
        <p class="text-[11px] text-slate-400 mt-0.5">
          The 4 marquee starters who led {{ champion.team_name }} to the title
        </p>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4">
        <HeroPlayerCard
          v-for="player in champion.top_players"
          :key="player.player_id"
          :player="player"
        />
      </div>
    </div>

    <!-- FULL CHAMPIONSHIP MATCHUP BOX SCORE (Right below Top 4 Heroes) -->
    <div v-if="hasLineups" class="mt-7 pt-6 border-t border-slate-800/90 space-y-3.5">
      <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-2">
        <div>
          <span class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-amber-400">
            OFFICIAL BOX SCORE · {{ finalsWeekLabel }}
          </span>
          <h3 class="text-sm sm:text-base font-black text-white tracking-tight mt-0.5">
            Full Championship Matchup Lineups
          </h3>
        </div>
        <span class="text-[11px] font-mono text-slate-500">
          Actual vs. Pre-Game Projection
        </span>
      </div>

      <!-- Mobile Team Switcher (44px touch targets) -->
      <div class="flex md:hidden items-center gap-1 bg-slate-950 p-1 rounded-xl border border-slate-800">
        <button
          type="button"
          class="flex-1 min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="mobileBoxTab === 'both' ? 'bg-slate-800 text-white' : 'text-slate-400'"
          @click="mobileBoxTab = 'both'"
        >
          Both
        </button>
        <button
          type="button"
          class="flex-1 min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="mobileBoxTab === 'champion' ? 'bg-slate-800 text-emerald-300' : 'text-slate-400'"
          @click="mobileBoxTab = 'champion'"
        >
          Champion
        </button>
        <button
          type="button"
          class="flex-1 min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="mobileBoxTab === 'runner_up' ? 'bg-slate-800 text-slate-200' : 'text-slate-400'"
          @click="mobileBoxTab = 'runner_up'"
        >
          Runner-Up
        </button>
      </div>

      <!-- Starting Lineups Side-by-Side -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
        <!-- Champion Starters -->
        <div
          v-show="mobileBoxTab === 'both' || mobileBoxTab === 'champion'"
          class="rounded-xl border border-emerald-500/25 bg-slate-950/75 overflow-hidden"
        >
          <div class="px-3.5 py-2.5 bg-slate-900/90 border-b border-slate-800 flex items-center justify-between gap-2">
            <div class="flex items-center gap-2 min-w-0">
              <TeamAvatar
                :src="matchup.champion_logo_url || champion.logo_url"
                :name="matchup.champion_team_name || champion.team_name"
                size="xs"
                rounded="lg"
              />
              <span class="text-xs font-bold text-emerald-300 truncate">
                {{ matchup.champion_team_name || champion.team_name }}
              </span>
            </div>
            <span class="text-xs font-mono font-black text-emerald-400 tabular-nums shrink-0">
              {{ (matchup.champion_score ?? matchup.winning_score).toFixed(2) }}
            </span>
          </div>

          <div class="px-3 py-1.5 bg-slate-950 border-b border-slate-800/80 grid grid-cols-[36px_1fr_44px_50px] gap-1.5 text-[9.5px] font-mono uppercase text-slate-500">
            <span>Slot</span>
            <span>Starter</span>
            <span class="text-right">Proj</span>
            <span class="text-right">Pts</span>
          </div>

          <div class="divide-y divide-slate-800/60">
            <div
              v-for="p in matchup.champion_starters"
              :key="`ch-st-${p.player_id}-${p.slot_position}`"
              class="px-3 py-2 grid grid-cols-[36px_1fr_44px_50px] items-center gap-1.5 text-xs"
            >
              <span class="text-[10px] font-mono font-bold text-slate-500 uppercase">{{ p.slot_position }}</span>
              <div class="flex items-center gap-2 min-w-0">
                <PlayerAvatar
                  :src="p.headshot_url"
                  :name="p.full_name"
                  :position="p.default_position"
                  size="xs"
                  class="hidden sm:flex"
                />
                <div class="min-w-0">
                  <div class="font-semibold text-slate-100 truncate leading-tight">{{ p.full_name }}</div>
                  <div class="text-[10px] font-mono text-slate-500">
                    <span :class="positionTextClass(p.default_position)">{{ p.default_position }}</span>
                    <span v-if="p.pro_team"> · {{ p.pro_team }}</span>
                  </div>
                </div>
              </div>
              <span class="text-right font-mono tabular-nums text-[11px] text-slate-500">
                {{ p.projected_points.toFixed(1) }}
              </span>
              <div class="text-right font-mono tabular-nums leading-tight">
                <div class="font-bold text-slate-100">{{ p.actual_points.toFixed(1) }}</div>
                <div class="text-[9px]" :class="signedClass(delta(p))">{{ signed(delta(p)) }}</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Runner-Up Starters -->
        <div
          v-show="mobileBoxTab === 'both' || mobileBoxTab === 'runner_up'"
          class="rounded-xl border border-slate-800 bg-slate-950/75 overflow-hidden"
        >
          <div class="px-3.5 py-2.5 bg-slate-900/90 border-b border-slate-800 flex items-center justify-between gap-2">
            <div class="flex items-center gap-2 min-w-0">
              <TeamAvatar
                :src="matchup.runner_up_logo_url"
                :name="matchup.runner_up_team_name"
                size="xs"
                rounded="lg"
              />
              <span class="text-xs font-bold text-slate-200 truncate">
                {{ matchup.runner_up_team_name }}
              </span>
            </div>
            <span class="text-xs font-mono font-black text-slate-400 tabular-nums shrink-0">
              {{ matchup.runner_up_score.toFixed(2) }}
            </span>
          </div>

          <div class="px-3 py-1.5 bg-slate-950 border-b border-slate-800/80 grid grid-cols-[36px_1fr_44px_50px] gap-1.5 text-[9.5px] font-mono uppercase text-slate-500">
            <span>Slot</span>
            <span>Starter</span>
            <span class="text-right">Proj</span>
            <span class="text-right">Pts</span>
          </div>

          <div class="divide-y divide-slate-800/60">
            <div
              v-for="p in matchup.runner_up_starters"
              :key="`ru-st-${p.player_id}-${p.slot_position}`"
              class="px-3 py-2 grid grid-cols-[36px_1fr_44px_50px] items-center gap-1.5 text-xs"
            >
              <span class="text-[10px] font-mono font-bold text-slate-500 uppercase">{{ p.slot_position }}</span>
              <div class="flex items-center gap-2 min-w-0">
                <PlayerAvatar
                  :src="p.headshot_url"
                  :name="p.full_name"
                  :position="p.default_position"
                  size="xs"
                  class="hidden sm:flex"
                />
                <div class="min-w-0">
                  <div class="font-semibold text-slate-100 truncate leading-tight">{{ p.full_name }}</div>
                  <div class="text-[10px] font-mono text-slate-500">
                    <span :class="positionTextClass(p.default_position)">{{ p.default_position }}</span>
                    <span v-if="p.pro_team"> · {{ p.pro_team }}</span>
                  </div>
                </div>
              </div>
              <span class="text-right font-mono tabular-nums text-[11px] text-slate-500">
                {{ p.projected_points.toFixed(1) }}
              </span>
              <div class="text-right font-mono tabular-nums leading-tight">
                <div class="font-bold text-slate-200">{{ p.actual_points.toFixed(1) }}</div>
                <div class="text-[9px]" :class="signedClass(delta(p))">{{ signed(delta(p)) }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Collapsible Finals Bench Section (44px summary touch target) -->
      <details v-if="hasBench" class="group rounded-xl border border-slate-800 bg-slate-950/60 overflow-hidden">
        <summary class="min-h-[44px] px-3.5 flex items-center justify-between gap-2 cursor-pointer select-none text-xs font-mono text-slate-400 hover:text-slate-200 list-none">
          <span class="font-bold uppercase tracking-wider">Finals Bench Lineups</span>
          <div class="flex items-center gap-2 tabular-nums">
            <span>{{ matchup.champion_bench_points.toFixed(1) }} vs {{ matchup.runner_up_bench_points.toFixed(1) }} pts</span>
            <ChevronDown class="w-4 h-4 transition-transform group-open:rotate-180" />
          </div>
        </summary>

        <div class="grid grid-cols-1 md:grid-cols-2 divide-y md:divide-y-0 md:divide-x divide-slate-800/80 border-t border-slate-800">
          <div class="divide-y divide-slate-800/50">
            <div class="px-3 py-1.5 bg-slate-900/60 text-[10px] font-mono uppercase text-emerald-400/90 flex justify-between">
              <span class="truncate">{{ matchup.champion_team_name || champion.team_name }} Bench</span>
              <span>{{ matchup.champion_bench_points.toFixed(1) }} pts</span>
            </div>
            <div
              v-for="p in matchup.champion_bench"
              :key="`ch-be-${p.player_id}`"
              class="px-3 py-1.5 flex items-center justify-between gap-2 text-xs font-mono tabular-nums"
            >
              <span class="font-sans text-slate-300 truncate">
                {{ p.full_name }}
                <span class="text-[10px] font-mono ml-1" :class="positionTextClass(p.default_position)">{{ p.default_position }}</span>
              </span>
              <span class="text-slate-400 font-semibold shrink-0">{{ p.actual_points.toFixed(1) }}</span>
            </div>
          </div>

          <div class="divide-y divide-slate-800/50">
            <div class="px-3 py-1.5 bg-slate-900/60 text-[10px] font-mono uppercase text-slate-400 flex justify-between">
              <span class="truncate">{{ matchup.runner_up_team_name }} Bench</span>
              <span>{{ matchup.runner_up_bench_points.toFixed(1) }} pts</span>
            </div>
            <div
              v-for="p in matchup.runner_up_bench"
              :key="`ru-be-${p.player_id}`"
              class="px-3 py-1.5 flex items-center justify-between gap-2 text-xs font-mono tabular-nums"
            >
              <span class="font-sans text-slate-300 truncate">
                {{ p.full_name }}
                <span class="text-[10px] font-mono ml-1" :class="positionTextClass(p.default_position)">{{ p.default_position }}</span>
              </span>
              <span class="text-slate-400 font-semibold shrink-0">{{ p.actual_points.toFixed(1) }}</span>
            </div>
          </div>
        </div>
      </details>
    </div>
  </div>
</template>
