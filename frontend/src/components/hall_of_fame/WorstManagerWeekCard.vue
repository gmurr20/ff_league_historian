<script setup lang="ts">
import { ref, computed } from 'vue';
import type { WorstManagerWeekAccolade } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import { positionTextClass } from '@/components/trades/tradeUi';
import { AlertTriangle, TrendingDown, Flame, XCircle } from 'lucide-vue-next';

const props = defineProps<{
  fumble: WorstManagerWeekAccolade;
}>();

const mobileTab = ref<'both' | 'starters' | 'bench'>('both');

const missedBenchHeroes = computed(() =>
  props.fumble.bench.filter((p) => p.is_optimal)
);

const outcomeCallout = computed(() => {
  if (props.fumble.would_have_won) {
    const swing = props.fumble.optimal_score - props.fumble.opponent_score;
    return {
      text: `Lost ${props.fumble.actual_score.toFixed(1)}–${props.fumble.opponent_score.toFixed(1)} vs ${props.fumble.opponent_team_name} · Would have WON by +${swing.toFixed(1)}!`,
      cls: 'bg-rose-500/15 border-rose-500/40 text-rose-200',
    };
  }
  if (props.fumble.did_lose) {
    return {
      text: `Lost ${props.fumble.actual_score.toFixed(1)}–${props.fumble.opponent_score.toFixed(1)} vs ${props.fumble.opponent_team_name}`,
      cls: 'bg-slate-800/80 border-slate-700 text-slate-300',
    };
  }
  return {
    text: `Somehow still beat ${props.fumble.opponent_team_name} (${props.fumble.actual_score.toFixed(1)}–${props.fumble.opponent_score.toFixed(1)})!`,
    cls: 'bg-amber-500/15 border-amber-500/35 text-amber-200',
  };
});
</script>

<template>
  <div
    class="relative rounded-2xl overflow-hidden border border-rose-500/40 bg-gradient-to-b from-rose-950/35 via-slate-900 to-slate-950 p-4 sm:p-5 shadow-xl space-y-4"
  >
    <div class="absolute top-0 inset-x-0 h-0.5 bg-gradient-to-r from-rose-500 via-orange-400 to-rose-500 opacity-85" />

    <!-- Header Row -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
      <div class="flex items-center gap-3 min-w-0">
        <div
          class="w-10 h-10 rounded-xl bg-rose-500/15 border border-rose-500/40 flex items-center justify-center text-rose-400 shrink-0"
        >
          <AlertTriangle class="w-5 h-5" />
        </div>
        <div class="min-w-0">
          <div class="flex items-center gap-1.5 flex-wrap">
            <span class="text-[10px] font-black font-mono uppercase tracking-widest text-rose-400">
              WORST MANAGER WEEK
            </span>
            <span
              class="text-[9.5px] font-mono font-bold uppercase px-1.5 py-0.5 rounded border"
              :class="
                fumble.is_playoff
                  ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                  : 'bg-slate-800 text-slate-300 border-slate-700'
              "
            >
              {{ fumble.is_playoff ? `Playoffs · Wk ${fumble.week}` : `Week ${fumble.week}` }}
            </span>
          </div>
          <h3 class="text-sm sm:text-base font-black text-white truncate mt-0.5">
            The Lineup Fumble · Lowest Starter Efficiency
          </h3>
        </div>
      </div>

      <!-- Big Starter Efficiency Gauge -->
      <div class="flex items-center gap-2.5 shrink-0">
        <div class="bg-rose-950/70 border border-rose-500/40 rounded-xl px-3 py-1.5 text-center font-mono tabular-nums">
          <div class="text-lg sm:text-xl font-black text-rose-400 leading-none">
            {{ fumble.starter_pct.toFixed(1) }}%
          </div>
          <div class="text-[8.5px] font-bold uppercase text-rose-300/80 mt-0.5">
            OPTIMAL
          </div>
        </div>
        <div class="bg-slate-950/80 border border-slate-800 rounded-xl px-3 py-1.5 text-center font-mono tabular-nums">
          <div class="text-lg sm:text-xl font-black text-amber-300 leading-none">
            -{{ fumble.points_left_on_bench.toFixed(1) }}
          </div>
          <div class="text-[8.5px] font-bold uppercase text-slate-400 mt-0.5">
            LEFT ON BENCH
          </div>
        </div>
      </div>
    </div>

    <!-- Manager Summary Banner -->
    <div class="rounded-xl bg-slate-950/80 border border-slate-800/90 p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
      <div class="flex items-center gap-2.5 min-w-0">
        <TeamAvatar
          :src="fumble.logo_url"
          :name="fumble.team_name"
          size="md"
          rounded="lg"
          class="shrink-0"
        />
        <div class="min-w-0">
          <div class="text-sm sm:text-base font-extrabold text-white truncate">
            {{ fumble.team_name }}
          </div>
          <div class="text-xs text-slate-400 truncate">
            {{ fumble.manager_name }} · Scored <span class="text-white font-mono font-bold">{{ fumble.actual_score.toFixed(1) }}</span> vs Optimal <span class="text-emerald-400 font-mono font-bold">{{ fumble.optimal_score.toFixed(1) }}</span>
          </div>
        </div>
      </div>

      <div
        class="text-[11px] font-mono font-bold px-2.5 py-1.5 rounded-lg border leading-snug"
        :class="outcomeCallout.cls"
      >
        {{ outcomeCallout.text }}
      </div>
    </div>

    <!-- Quick Blunder Highlights (if bench heroes missed) -->
    <div v-if="missedBenchHeroes.length > 0" class="flex flex-wrap items-center gap-1.5 text-[10.5px] font-mono">
      <span class="text-[9.5px] uppercase font-bold text-slate-400 mr-1">Sat on Bench:</span>
      <span
        v-for="hero in missedBenchHeroes.slice(0, 3)"
        :key="hero.player_id"
        class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-500/15 border border-emerald-500/35 text-emerald-300 font-bold tabular-nums"
      >
        <Flame class="w-3 h-3 shrink-0" />
        <span>{{ hero.full_name }} ({{ hero.actual_points.toFixed(1) }})</span>
      </span>
    </div>

    <!-- Mobile View Filter Toggle (hidden on md+ where side-by-side is shown) -->
    <div class="flex md:hidden items-center gap-1 bg-slate-950/90 p-1 rounded-xl border border-slate-800">
      <button
        type="button"
        @click="mobileTab = 'both'"
        class="flex-1 min-h-[36px] rounded-lg text-[11px] font-mono font-bold transition-colors"
        :class="mobileTab === 'both' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
      >
        Full Lineup
      </button>
      <button
        type="button"
        @click="mobileTab = 'starters'"
        class="flex-1 min-h-[36px] rounded-lg text-[11px] font-mono font-bold transition-colors"
        :class="mobileTab === 'starters' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
      >
        Starters ({{ fumble.starters.length }})
      </button>
      <button
        type="button"
        @click="mobileTab = 'bench'"
        class="flex-1 min-h-[36px] rounded-lg text-[11px] font-mono font-bold transition-colors"
        :class="mobileTab === 'bench' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
      >
        Bench ({{ fumble.bench.length }})
      </button>
    </div>

    <!-- Full Lineup Breakdown: Starters vs Bench -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
      <!-- Starting Lineup Column -->
      <div
        v-show="mobileTab === 'both' || mobileTab === 'starters'"
        class="rounded-xl bg-slate-950/75 border border-slate-800/90 overflow-hidden"
      >
        <div class="px-3 py-2 bg-slate-900/90 border-b border-slate-800/80 flex items-center justify-between text-[10.5px] font-mono font-black uppercase tracking-wider">
          <span class="text-slate-200 flex items-center gap-1.5">
            <TrendingDown class="w-3.5 h-3.5 text-rose-400" />
            <span>Started Lineup</span>
          </span>
          <span class="text-white tabular-nums">{{ fumble.actual_score.toFixed(1) }} pts</span>
        </div>

        <div class="divide-y divide-slate-800/60">
          <div
            v-for="p in fumble.starters"
            :key="`st-${p.player_id}`"
            class="px-3 py-2 flex items-center justify-between gap-2 text-xs"
            :class="!p.is_optimal ? 'bg-rose-950/20' : ''"
          >
            <div class="flex items-center gap-2 min-w-0">
              <span class="w-9 text-[9.5px] font-mono font-bold text-slate-400 shrink-0 uppercase">
                {{ p.slot_position }}
              </span>
              <PlayerAvatar
                :src="p.headshot_url"
                :name="p.full_name"
                :position="p.default_position"
                size="xs"
              />
              <div class="min-w-0">
                <div class="font-bold text-slate-100 truncate leading-tight">
                  {{ p.full_name }}
                </div>
                <div class="text-[10px] font-mono text-slate-500">
                  <span :class="positionTextClass(p.default_position)">{{ p.default_position }}</span>
                  · {{ p.pro_team }}
                </div>
              </div>
            </div>

            <div class="flex items-center gap-1.5 shrink-0 font-mono tabular-nums">
              <span
                v-if="!p.is_optimal"
                class="inline-flex items-center gap-0.5 text-[9px] font-black uppercase px-1.5 py-0.5 rounded bg-rose-500/15 border border-rose-500/35 text-rose-300"
                title="Should have been benched for a higher-scoring bench player"
              >
                <XCircle class="w-2.5 h-2.5" />
                <span>SIT</span>
              </span>
              <span
                class="font-black text-right min-w-[42px]"
                :class="!p.is_optimal ? 'text-rose-400' : 'text-slate-200'"
              >
                {{ p.actual_points.toFixed(1) }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Bench Column -->
      <div
        v-show="mobileTab === 'both' || mobileTab === 'bench'"
        class="rounded-xl bg-slate-950/75 border border-slate-800/90 overflow-hidden"
      >
        <div class="px-3 py-2 bg-slate-900/90 border-b border-slate-800/80 flex items-center justify-between text-[10.5px] font-mono font-black uppercase tracking-wider">
          <span class="text-slate-200 flex items-center gap-1.5">
            <Flame class="w-3.5 h-3.5 text-emerald-400" />
            <span>Bench (Sorted High → Low)</span>
          </span>
          <span class="text-emerald-400 tabular-nums">
            Opt {{ fumble.optimal_score.toFixed(1) }}
          </span>
        </div>

        <div class="divide-y divide-slate-800/60">
          <div
            v-for="p in fumble.bench"
            :key="`be-${p.player_id}`"
            class="px-3 py-2 flex items-center justify-between gap-2 text-xs"
            :class="p.is_optimal ? 'bg-emerald-950/25' : ''"
          >
            <div class="flex items-center gap-2 min-w-0">
              <span class="w-9 text-[9.5px] font-mono font-bold text-slate-500 shrink-0 uppercase">
                {{ p.slot_position }}
              </span>
              <PlayerAvatar
                :src="p.headshot_url"
                :name="p.full_name"
                :position="p.default_position"
                size="xs"
              />
              <div class="min-w-0">
                <div
                  class="truncate leading-tight"
                  :class="p.is_optimal ? 'font-extrabold text-emerald-200' : 'font-semibold text-slate-300'"
                >
                  {{ p.full_name }}
                </div>
                <div class="text-[10px] font-mono text-slate-500">
                  <span :class="positionTextClass(p.default_position)">{{ p.default_position }}</span>
                  · {{ p.pro_team }}
                </div>
              </div>
            </div>

            <div class="flex items-center gap-1.5 shrink-0 font-mono tabular-nums">
              <span
                v-if="p.is_optimal"
                class="inline-flex items-center gap-0.5 text-[9px] font-black uppercase px-1.5 py-0.5 rounded bg-emerald-500/20 border border-emerald-500/40 text-emerald-300"
                title="Would have been in the optimal starting lineup"
              >
                <Flame class="w-2.5 h-2.5" />
                <span>START</span>
              </span>
              <span
                class="font-black text-right min-w-[42px]"
                :class="p.is_optimal ? 'text-emerald-400' : 'text-slate-400'"
              >
                {{ p.actual_points.toFixed(1) }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
