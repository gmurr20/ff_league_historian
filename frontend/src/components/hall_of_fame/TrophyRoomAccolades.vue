<script setup lang="ts">
import { computed } from 'vue';
import type { SeasonAccolades } from '@/types/api';
import LamarMvpCard from '@/components/hall_of_fame/LamarMvpCard.vue';
import BiggestUpsetCard from '@/components/hall_of_fame/BiggestUpsetCard.vue';
import PositionalMvpsGrid from '@/components/hall_of_fame/PositionalMvpsGrid.vue';
import SuperlativesGrid from '@/components/hall_of_fame/SuperlativesGrid.vue';
import WorstManagerWeekCard from '@/components/hall_of_fame/WorstManagerWeekCard.vue';
import { Medal, Sparkles } from 'lucide-vue-next';

const props = defineProps<{
  accolades: SeasonAccolades;
}>();

const hasMarquee = computed(() =>
  Boolean(props.accolades.lamar_jackson_mvp || props.accolades.biggest_upset)
);

const hasSuperlatives = computed(() =>
  Boolean(
    props.accolades.best_waiver_pickup ||
      props.accolades.best_keeper ||
      props.accolades.biggest_fleece ||
      props.accolades.best_bench_warmer ||
      props.accolades.least_active_manager
  )
);

const hasAnyAccolades = computed(
  () =>
    hasMarquee.value ||
    props.accolades.positional_mvps.length > 0 ||
    hasSuperlatives.value ||
    Boolean(props.accolades.worst_manager_week)
);
</script>

<template>
  <section v-if="hasAnyAccolades" id="trophy-accolades" class="space-y-6 scroll-mt-20">
    <!-- Trophy Case Section Header -->
    <div class="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-800/80">
      <div class="flex items-center gap-2.5 min-w-0">
        <div
          class="w-9 h-9 rounded-xl bg-amber-500/15 border border-amber-500/40 flex items-center justify-center text-amber-400 shrink-0 shadow-[0_0_15px_rgba(245,158,11,0.18)]"
        >
          <Medal class="w-4 h-4" />
        </div>
        <div class="min-w-0">
          <div class="flex items-center gap-2 flex-wrap">
            <h2 class="text-base sm:text-xl font-black text-white tracking-tight">
              {{ accolades.season_year }} Season Trophy Case
            </h2>
            <span
              v-if="accolades.is_in_progress"
              class="inline-flex items-center gap-1 text-[9.5px] font-mono font-black uppercase px-2 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/40 text-emerald-300"
            >
              <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              <span>In Progress</span>
            </span>
          </div>
          <p class="text-[11px] sm:text-xs text-slate-400 font-medium">
            Yearly League Superlatives, Positional Crowns &amp; Coaching Receipts
          </p>
        </div>
      </div>

      <span class="inline-flex items-center gap-1 text-[10px] font-mono font-bold text-amber-300 bg-amber-500/10 px-2.5 py-1 rounded-full border border-amber-500/30 shrink-0">
        <Sparkles class="w-3 h-3" />
        <span>PLAYOFF-WEIGHTED</span>
      </span>
    </div>

    <!-- 1. Marquee Honors: Lamar Jackson MVP & Biggest Upset -->
    <div
      v-if="hasMarquee"
      id="marquee-awards"
      class="grid grid-cols-1 lg:grid-cols-2 gap-3.5 sm:gap-4 scroll-mt-20"
    >
      <LamarMvpCard
        v-if="accolades.lamar_jackson_mvp"
        :mvp="accolades.lamar_jackson_mvp"
        :season-year="accolades.season_year"
      />
      <BiggestUpsetCard
        v-if="accolades.biggest_upset"
        :upset="accolades.biggest_upset"
      />
    </div>

    <!-- 2. All-League Positional MVPs (QB, RB, WR, TE, D/ST, K) -->
    <div
      v-if="accolades.positional_mvps.length > 0"
      id="all-league"
      class="scroll-mt-20"
    >
      <PositionalMvpsGrid
        :mvps="accolades.positional_mvps"
        :season-year="accolades.season_year"
      />
    </div>

    <!-- 3. Front Office & Roster Superlatives -->
    <div v-if="hasSuperlatives" id="superlatives" class="space-y-3 scroll-mt-20">
      <div>
        <h3 class="text-sm sm:text-base font-black text-white uppercase tracking-tight">
          League Superlatives &amp; Front Office Hardware
        </h3>
        <p class="text-[11px] text-slate-400 mt-0.5">
          Waiver gems, franchise keepers, highway robberies, bench legends &amp; the least active GM
        </p>
      </div>
      <SuperlativesGrid
        :best-waiver="accolades.best_waiver_pickup"
        :best-keeper="accolades.best_keeper"
        :best-bench-warmer="accolades.best_bench_warmer"
        :biggest-fleece="accolades.biggest_fleece"
        :least-active="accolades.least_active_manager"
      />
    </div>

    <!-- 4. Hall of Shame: Worst Manager Week (Full Lineup) -->
    <div v-if="accolades.worst_manager_week" id="worst-week" class="scroll-mt-20">
      <WorstManagerWeekCard :fumble="accolades.worst_manager_week" />
    </div>
  </section>
</template>
