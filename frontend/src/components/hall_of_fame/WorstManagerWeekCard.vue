<script setup lang="ts">
import { computed } from 'vue';
import type { WorstManagerWeekAccolade } from '@/types/api';

type BenchOrStarter = WorstManagerWeekAccolade['bench'][number];
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import AccoladeEmblem from '@/components/hall_of_fame/AccoladeEmblem.vue';
import { ChevronRight } from 'lucide-vue-next';

const props = defineProps<{
  fumble: WorstManagerWeekAccolade;
}>();

const emit = defineEmits<{
  (e: 'select'): void;
}>();

const topMissedBench = computed<BenchOrStarter | null>(() => {
  const optimalBench = props.fumble.bench.filter((p) => p.is_optimal);
  if (optimalBench.length === 0) return null;
  return [...optimalBench].sort((a, b) => b.actual_points - a.actual_points)[0];
});

const worstStartedMiss = computed<BenchOrStarter | null>(() => {
  const subOptimalStarters = props.fumble.starters.filter((p) => !p.is_optimal);
  if (subOptimalStarters.length === 0) return null;
  const hero = topMissedBench.value;
  if (hero) {
    const samePos = subOptimalStarters
      .filter((s) => s.default_position === hero.default_position)
      .sort((a, b) => a.actual_points - b.actual_points);
    if (samePos.length > 0) return samePos[0];
  }
  return [...subOptimalStarters].sort((a, b) => a.actual_points - b.actual_points)[0];
});

const missPreview = computed<string>(() => {
  const sat = topMissedBench.value;
  const started = worstStartedMiss.value;
  if (sat && started) {
    return `Sat ${sat.full_name} (${sat.actual_points.toFixed(1)}) over ${started.full_name} (${started.actual_points.toFixed(1)})`;
  }
  if (sat) {
    return `Sat ${sat.full_name} (${sat.actual_points.toFixed(1)} pts)`;
  }
  return '';
});

const outcomeBadge = computed(() => {
  if (props.fumble.would_have_won) {
    return {
      label: `Cost a W vs ${props.fumble.opponent_team_name}`,
      cls: 'bg-rose-500/15 border-rose-500/35 text-rose-300',
    };
  }
  if (props.fumble.did_lose) {
    return {
      label: `Lost ${props.fumble.actual_score.toFixed(1)}–${props.fumble.opponent_score.toFixed(1)}`,
      cls: 'bg-slate-900 border-slate-800 text-slate-300',
    };
  }
  return {
    label: `Still Won ${props.fumble.actual_score.toFixed(1)}–${props.fumble.opponent_score.toFixed(1)}`,
    cls: 'bg-amber-500/10 border-amber-500/30 text-amber-300',
  };
});
</script>

<template>
  <article
    role="button"
    tabindex="0"
    class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-rose-500/45 bg-[#0c111d] hover:bg-[#0f1626] p-4 sm:p-5 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-rose-500/50"
    @click="emit('select')"
    @keydown.enter="emit('select')"
    @keydown.space.prevent="emit('select')"
  >
    <div class="absolute top-0 inset-x-0 h-[2px] bg-rose-500/75" />

    <div>
      <!-- Compact Editorial Header with Paper Bag Emblem -->
      <header class="flex items-center justify-between gap-2">
        <div class="flex items-center gap-2.5 min-w-0">
          <AccoladeEmblem kind="worst_week" size="md" />
          <div class="min-w-0">
            <div class="flex items-center gap-2 flex-wrap">
              <span class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-rose-400">
                WORST MANAGER WEEK · {{ fumble.is_playoff ? `PO WK ${fumble.week}` : `WK ${fumble.week}` }}
              </span>
            </div>
            <div class="text-[11px] font-mono text-slate-400 tabular-nums mt-0.5">
              {{ fumble.starter_pct.toFixed(1) }}% optimal efficiency
            </div>
          </div>
        </div>

        <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-rose-300 transition-colors shrink-0">
          <span>Lineup</span>
          <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
        </span>
      </header>

      <!-- Manager Identity + Hero Points Left on Bench -->
      <div class="mt-3.5 flex items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
        <div class="flex items-center gap-2.5 min-w-0">
          <TeamAvatar :src="fumble.logo_url" :name="fumble.team_name" size="md" rounded="lg" class="shrink-0" />
          <div class="min-w-0">
            <div class="text-sm sm:text-base font-extrabold text-white truncate" :title="fumble.team_name">
              {{ fumble.team_name }}
            </div>
            <div class="text-xs text-slate-400 truncate">{{ fumble.manager_name }}</div>
          </div>
        </div>

        <div class="text-right font-mono tabular-nums shrink-0">
          <div class="text-2xl sm:text-3xl font-black text-amber-300 leading-none">
            &minus;{{ fumble.points_left_on_bench.toFixed(1) }}
          </div>
          <div class="text-[9.5px] font-bold uppercase tracking-wider text-slate-500 mt-1 whitespace-nowrap">
            Left on Bench
          </div>
        </div>
      </div>
    </div>

    <!-- Compact Actual vs Optimal + Biggest Benched Miss + Outcome Pill -->
    <div class="mt-3 space-y-1.5 text-[11px] font-mono tabular-nums">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span class="text-slate-400 whitespace-nowrap">
          <span class="text-white font-bold">{{ fumble.actual_score.toFixed(1) }}</span> actual
          <span class="text-slate-600 mx-1">·</span>
          <span class="text-emerald-400 font-bold">{{ fumble.optimal_score.toFixed(1) }}</span> optimal
        </span>
        <span
          class="text-[10px] font-bold px-2 py-0.5 rounded border shrink-0"
          :class="outcomeBadge.cls"
        >
          {{ outcomeBadge.label }}
        </span>
      </div>
      <div v-if="missPreview" class="text-emerald-300 font-semibold leading-snug">
        {{ missPreview }}
      </div>
    </div>
  </article>
</template>
