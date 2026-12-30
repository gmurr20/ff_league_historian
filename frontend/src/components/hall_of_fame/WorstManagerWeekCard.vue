<script setup lang="ts">
import { ref, computed } from 'vue';
import type { WorstManagerWeekAccolade } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import { positionTextClass } from '@/components/trades/tradeUi';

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
      text: `Lost ${props.fumble.actual_score.toFixed(1)}–${props.fumble.opponent_score.toFixed(1)} vs ${props.fumble.opponent_team_name} · Optimal lineup wins by +${swing.toFixed(1)}`,
      cls: 'bg-rose-500/10 border-rose-500/35 text-rose-200',
    };
  }
  if (props.fumble.did_lose) {
    return {
      text: `Lost ${props.fumble.actual_score.toFixed(1)}–${props.fumble.opponent_score.toFixed(1)} vs ${props.fumble.opponent_team_name}`,
      cls: 'bg-slate-900 border-slate-800 text-slate-300',
    };
  }
  return {
    text: `Still beat ${props.fumble.opponent_team_name} (${props.fumble.actual_score.toFixed(1)}–${props.fumble.opponent_score.toFixed(1)})`,
    cls: 'bg-amber-500/10 border-amber-500/30 text-amber-200',
  };
});
</script>

<template>
  <article
    class="relative rounded-2xl overflow-hidden border border-slate-800/90 bg-[#0c111d] p-4 sm:p-5 space-y-4"
  >
    <div class="absolute top-0 inset-x-0 h-[2px] bg-rose-500/75" />

    <!-- Editorial Header -->
    <header class="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
      <div class="min-w-0">
        <div class="flex items-center gap-2 flex-wrap">
          <span class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-rose-400">
            LINEUP MISMANAGEMENT
          </span>
          <span
            class="text-[10px] font-mono font-bold uppercase px-1.5 py-0.5 rounded border"
            :class="
              fumble.is_playoff
                ? 'bg-amber-500/15 text-amber-300 border-amber-500/35'
                : 'bg-slate-900 text-slate-300 border-slate-800'
            "
          >
            {{ fumble.is_playoff ? `Playoffs · Wk ${fumble.week}` : `Week ${fumble.week}` }}
          </span>
        </div>
        <h3 class="text-base sm:text-lg font-black text-white tracking-tight mt-1">
          Worst Manager Week
        </h3>
        <p class="text-xs text-slate-400 mt-0.5">
          Lowest single-week starter efficiency relative to optimal roster
        </p>
      </div>

      <!-- Efficiency & Left-on-Bench Stat Block -->
      <div class="flex items-center gap-2.5 shrink-0 font-mono tabular-nums">
        <div class="rounded-xl bg-slate-950/90 border border-rose-500/30 px-3 py-2 text-right">
          <div class="text-xl sm:text-2xl font-black text-rose-400 leading-none">
            {{ fumble.starter_pct.toFixed(1) }}%
          </div>
          <div class="text-[9px] font-bold uppercase tracking-wider text-slate-500 mt-1">
            Optimal Eff.
          </div>
        </div>
        <div class="rounded-xl bg-slate-950/90 border border-slate-800 px-3 py-2 text-right">
          <div class="text-xl sm:text-2xl font-black text-amber-300 leading-none">
            &minus;{{ fumble.points_left_on_bench.toFixed(1) }}
          </div>
          <div class="text-[9px] font-bold uppercase tracking-wider text-slate-500 mt-1">
            Left on Bench
          </div>
        </div>
      </div>
    </header>

    <!-- Manager Identity & Outcome Strip -->
    <div class="rounded-xl bg-slate-950/80 border border-slate-800/80 p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
      <div class="flex items-center gap-2.5 min-w-0">
        <TeamAvatar :src="fumble.logo_url" :name="fumble.team_name" size="md" rounded="lg" class="shrink-0" />
        <div class="min-w-0">
          <div class="text-sm sm:text-base font-bold text-white truncate">
            {{ fumble.team_name }}
          </div>
          <div class="text-xs text-slate-400 truncate">{{ fumble.manager_name }}</div>
          <div class="text-[11px] font-mono tabular-nums text-slate-400 mt-0.5 whitespace-nowrap">
            <span class="text-white font-bold">{{ fumble.actual_score.toFixed(1) }}</span> actual
            <span class="text-slate-600 mx-1">·</span>
            <span class="text-emerald-400 font-bold">{{ fumble.optimal_score.toFixed(1) }}</span> optimal
          </div>
        </div>
      </div>

      <div
        class="text-[11px] font-mono font-semibold px-2.5 py-1.5 rounded-lg border leading-snug"
        :class="outcomeCallout.cls"
      >
        {{ outcomeCallout.text }}
      </div>
    </div>

    <!-- Missed Bench Highlights -->
    <div v-if="missedBenchHeroes.length > 0" class="flex flex-wrap items-center gap-1.5 text-[11px] font-mono">
      <span class="text-[10px] uppercase font-bold tracking-wider text-slate-500 mr-1">Benched:</span>
      <span
        v-for="hero in missedBenchHeroes.slice(0, 3)"
        :key="hero.player_id"
        class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 font-semibold tabular-nums"
      >
        <span>{{ hero.full_name }}</span>
        <span class="text-emerald-400 font-bold">{{ hero.actual_points.toFixed(1) }}</span>
      </span>
    </div>

    <!-- Mobile View Toggle (44px touch targets) -->
    <div class="flex md:hidden items-center gap-1 bg-slate-950 p-1 rounded-xl border border-slate-800">
      <button
        type="button"
        @click="mobileTab = 'both'"
        class="flex-1 min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
        :class="mobileTab === 'both' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
      >
        Both
      </button>
      <button
        type="button"
        @click="mobileTab = 'starters'"
        class="flex-1 min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
        :class="mobileTab === 'starters' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
      >
        Starters ({{ fumble.starters.length }})
      </button>
      <button
        type="button"
        @click="mobileTab = 'bench'"
        class="flex-1 min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
        :class="mobileTab === 'bench' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
      >
        Bench ({{ fumble.bench.length }})
      </button>
    </div>

    <!-- Box Score: Started Lineup vs Bench -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
      <!-- Starters -->
      <div
        v-show="mobileTab === 'both' || mobileTab === 'starters'"
        class="rounded-xl bg-slate-950/75 border border-slate-800/90 overflow-hidden"
      >
        <div class="px-3 py-2 bg-slate-900/80 border-b border-slate-800 flex items-center justify-between text-[10px] font-mono font-bold uppercase tracking-wider">
          <span class="text-slate-300">Started Lineup</span>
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
              <span class="w-9 text-[10px] font-mono font-bold text-slate-500 shrink-0 uppercase">
                {{ p.slot_position }}
              </span>
              <PlayerAvatar :src="p.headshot_url" :name="p.full_name" :position="p.default_position" size="xs" />
              <div class="min-w-0">
                <div class="font-semibold text-slate-100 truncate leading-tight">{{ p.full_name }}</div>
                <div class="text-[10px] font-mono text-slate-500">
                  <span :class="positionTextClass(p.default_position)">{{ p.default_position }}</span>
                  <span v-if="p.pro_team"> · {{ p.pro_team }}</span>
                </div>
              </div>
            </div>

            <div class="flex items-center gap-2 shrink-0 font-mono tabular-nums">
              <span
                v-if="!p.is_optimal"
                class="text-[9px] font-black uppercase px-1.5 py-0.5 rounded bg-rose-500/15 border border-rose-500/35 text-rose-300"
              >
                SIT
              </span>
              <span
                class="font-bold text-right min-w-[40px]"
                :class="!p.is_optimal ? 'text-rose-400' : 'text-slate-200'"
              >
                {{ p.actual_points.toFixed(1) }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Bench -->
      <div
        v-show="mobileTab === 'both' || mobileTab === 'bench'"
        class="rounded-xl bg-slate-950/75 border border-slate-800/90 overflow-hidden"
      >
        <div class="px-3 py-2 bg-slate-900/80 border-b border-slate-800 flex items-center justify-between text-[10px] font-mono font-bold uppercase tracking-wider">
          <span class="text-slate-300">Bench</span>
          <span class="text-emerald-400 tabular-nums">Optimal {{ fumble.optimal_score.toFixed(1) }}</span>
        </div>

        <div class="divide-y divide-slate-800/60">
          <div
            v-for="p in fumble.bench"
            :key="`be-${p.player_id}`"
            class="px-3 py-2 flex items-center justify-between gap-2 text-xs"
            :class="p.is_optimal ? 'bg-emerald-950/20' : ''"
          >
            <div class="flex items-center gap-2 min-w-0">
              <span class="w-9 text-[10px] font-mono font-bold text-slate-500 shrink-0 uppercase">
                {{ p.slot_position }}
              </span>
              <PlayerAvatar :src="p.headshot_url" :name="p.full_name" :position="p.default_position" size="xs" />
              <div class="min-w-0">
                <div
                  class="truncate leading-tight"
                  :class="p.is_optimal ? 'font-bold text-emerald-200' : 'font-medium text-slate-300'"
                >
                  {{ p.full_name }}
                </div>
                <div class="text-[10px] font-mono text-slate-500">
                  <span :class="positionTextClass(p.default_position)">{{ p.default_position }}</span>
                  <span v-if="p.pro_team"> · {{ p.pro_team }}</span>
                </div>
              </div>
            </div>

            <div class="flex items-center gap-2 shrink-0 font-mono tabular-nums">
              <span
                v-if="p.is_optimal"
                class="text-[9px] font-black uppercase px-1.5 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/35 text-emerald-300"
              >
                START
              </span>
              <span
                class="font-bold text-right min-w-[40px]"
                :class="p.is_optimal ? 'text-emerald-400' : 'text-slate-400'"
              >
                {{ p.actual_points.toFixed(1) }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </article>
</template>
