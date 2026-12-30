<script setup lang="ts">
import { computed } from 'vue';
import type { BestWaiverPickupAccolade, BestBenchWarmerAccolade } from '@/types/api';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import { positionBadgeClass } from '@/components/trades/tradeUi';
import { ChevronRight } from 'lucide-vue-next';

const props = defineProps<{
  bestWaiver: BestWaiverPickupAccolade | null;
  bestNonQbWaiver: BestWaiverPickupAccolade | null;
  bestBenchWarmer: BestBenchWarmerAccolade | null;
  bestNonQbBenchWarmer: BestBenchWarmerAccolade | null;
}>();

const emit = defineEmits<{
  (e: 'select-waiver', waiver: BestWaiverPickupAccolade, isNonQb: boolean): void;
  (e: 'select-bench', bench: BestBenchWarmerAccolade, isNonQb: boolean): void;
}>();

const waiverCards = computed(() => {
  const same =
    props.bestWaiver != null &&
    props.bestNonQbWaiver != null &&
    props.bestWaiver.player_id === props.bestNonQbWaiver.player_id;

  if (same && props.bestWaiver) {
    return [
      {
        data: props.bestWaiver,
        isNonQb: false,
        eyebrow: 'BEST WAIVER · OVERALL & NON-QB',
        spanFull: true,
      },
    ];
  }

  const list: Array<{
    data: BestWaiverPickupAccolade;
    isNonQb: boolean;
    eyebrow: string;
    spanFull: boolean;
  }> = [];
  if (props.bestWaiver) {
    list.push({
      data: props.bestWaiver,
      isNonQb: false,
      eyebrow: 'BEST WAIVER · OVERALL',
      spanFull: !props.bestNonQbWaiver,
    });
  }
  if (props.bestNonQbWaiver) {
    list.push({
      data: props.bestNonQbWaiver,
      isNonQb: true,
      eyebrow: 'BEST WAIVER · NON-QB',
      spanFull: !props.bestWaiver,
    });
  }
  return list;
});

const benchCards = computed(() => {
  const same =
    props.bestBenchWarmer != null &&
    props.bestNonQbBenchWarmer != null &&
    props.bestBenchWarmer.player_id === props.bestNonQbBenchWarmer.player_id;

  if (same && props.bestBenchWarmer) {
    return [
      {
        data: props.bestBenchWarmer,
        isNonQb: false,
        eyebrow: 'BENCH WARMER · OVERALL & NON-QB',
        spanFull: true,
      },
    ];
  }

  const list: Array<{
    data: BestBenchWarmerAccolade;
    isNonQb: boolean;
    eyebrow: string;
    spanFull: boolean;
  }> = [];
  if (props.bestBenchWarmer) {
    list.push({
      data: props.bestBenchWarmer,
      isNonQb: false,
      eyebrow: 'BENCH WARMER · OVERALL',
      spanFull: !props.bestNonQbBenchWarmer,
    });
  }
  if (props.bestNonQbBenchWarmer) {
    list.push({
      data: props.bestNonQbBenchWarmer,
      isNonQb: true,
      eyebrow: 'BENCH WARMER · NON-QB',
      spanFull: !props.bestBenchWarmer,
    });
  }
  return list;
});

function acqBadge(w: BestWaiverPickupAccolade): string {
  const method =
    w.acquisition_type === 'WAIVER'
      ? w.faab_spent > 0
        ? `$${w.faab_spent} FAAB`
        : 'Waiver'
      : 'FA';
  return `Wk ${w.acquisition_week} · ${method}`;
}
</script>

<template>
  <div class="space-y-6">
    <!-- WAIVER WIRE PAIR: Overall + Non-QB (auto-deduplicated when identical) -->
    <section v-if="waiverCards.length > 0" class="space-y-3">
      <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-1">
        <div>
          <span class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-emerald-400">
            WAIVER WIRE ACQUISITIONS
          </span>
          <h3 class="text-base sm:text-lg font-black text-white tracking-tight">
            Best Waiver Pickups
          </h3>
        </div>
        <span class="text-[10.5px] font-mono text-slate-500">
          Tap for Top 12 rankings &amp; game logs
        </span>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
        <article
          v-for="item in waiverCards"
          :key="item.eyebrow"
          role="button"
          tabindex="0"
          class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-emerald-500/45 bg-[#0c111d] hover:bg-[#0f1626] p-4 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500/50"
          :class="item.spanFull ? 'md:col-span-2' : ''"
          @click="emit('select-waiver', item.data, item.isNonQb)"
          @keydown.enter="emit('select-waiver', item.data, item.isNonQb)"
          @keydown.space.prevent="emit('select-waiver', item.data, item.isNonQb)"
        >
          <div>
            <header class="flex items-center justify-between gap-2">
              <span class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-emerald-400 truncate">
                {{ item.eyebrow }}
              </span>
              <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-emerald-300 transition-colors shrink-0">
                <span>Top 12</span>
                <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
              </span>
            </header>

            <div class="mt-3.5 flex items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
              <div class="flex items-center gap-2.5 min-w-0">
                <PlayerAvatar
                  :src="item.data.headshot_url"
                  :name="item.data.full_name"
                  :position="item.data.default_position"
                  size="lg"
                />
                <div class="min-w-0">
                  <div class="flex items-center gap-1.5">
                    <span class="text-sm sm:text-base font-extrabold text-white truncate">
                      {{ item.data.full_name }}
                    </span>
                    <span
                      class="px-1.5 py-0.2 rounded border text-[9.5px] font-mono font-bold shrink-0"
                      :class="positionBadgeClass(item.data.default_position)"
                    >
                      {{ item.data.default_position }}
                    </span>
                  </div>
                  <div class="text-xs text-slate-400 truncate mt-0.5">
                    {{ item.data.team_name }} · {{ item.data.manager_name }}
                  </div>
                </div>
              </div>

              <div class="text-right font-mono tabular-nums shrink-0">
                <div class="text-xl sm:text-2xl font-black text-emerald-400 leading-none">
                  {{ item.data.starter_points.toFixed(1) }}
                </div>
                <div class="text-[9px] font-bold uppercase tracking-wider text-slate-500 mt-1">
                  Starter Pts
                </div>
              </div>
            </div>
          </div>

          <div class="mt-3 flex items-center justify-between gap-2 flex-wrap text-[11px] font-mono tabular-nums text-slate-400">
            <span class="px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-slate-200 font-semibold">
              {{ acqBadge(item.data) }}
            </span>
            <div class="flex items-center gap-2.5">
              <span><strong class="text-white">{{ item.data.weeks_started }}</strong> starts</span>
              <span v-if="item.data.playoff_bonus_points > 0" class="text-amber-300 font-bold">
                +{{ item.data.playoff_bonus_points.toFixed(1) }} PO
              </span>
              <span v-else>{{ item.data.ppg_started.toFixed(1) }} PPG</span>
            </div>
          </div>
        </article>
      </div>
    </section>

    <!-- BENCH WARMER PAIR: Overall + Non-QB (auto-deduplicated when identical) -->
    <section v-if="benchCards.length > 0" class="space-y-3">
      <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-1">
        <div>
          <span class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-amber-400">
            BENCH PRODUCTION
          </span>
          <h3 class="text-base sm:text-lg font-black text-white tracking-tight">
            Best Bench Warmers
          </h3>
        </div>
        <span class="text-[10.5px] font-mono text-slate-500">
          Tap for Top 12 rankings &amp; game logs
        </span>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
        <article
          v-for="item in benchCards"
          :key="item.eyebrow"
          role="button"
          tabindex="0"
          class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-amber-500/45 bg-[#0c111d] hover:bg-[#0f1626] p-4 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500/50"
          :class="item.spanFull ? 'md:col-span-2' : ''"
          @click="emit('select-bench', item.data, item.isNonQb)"
          @keydown.enter="emit('select-bench', item.data, item.isNonQb)"
          @keydown.space.prevent="emit('select-bench', item.data, item.isNonQb)"
        >
          <div>
            <header class="flex items-center justify-between gap-2">
              <span class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-amber-400 truncate">
                {{ item.eyebrow }}
              </span>
              <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-amber-300 transition-colors shrink-0">
                <span>Top 12</span>
                <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
              </span>
            </header>

            <div class="mt-3.5 flex items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
              <div class="flex items-center gap-2.5 min-w-0">
                <PlayerAvatar
                  :src="item.data.headshot_url"
                  :name="item.data.full_name"
                  :position="item.data.default_position"
                  size="lg"
                />
                <div class="min-w-0">
                  <div class="flex items-center gap-1.5">
                    <span class="text-sm sm:text-base font-extrabold text-white truncate">
                      {{ item.data.full_name }}
                    </span>
                    <span
                      class="px-1.5 py-0.2 rounded border text-[9.5px] font-mono font-bold shrink-0"
                      :class="positionBadgeClass(item.data.default_position)"
                    >
                      {{ item.data.default_position }}
                    </span>
                  </div>
                  <div class="text-xs text-slate-400 truncate mt-0.5">
                    Benched most by {{ item.data.primary_team_name }}
                  </div>
                </div>
              </div>

              <div class="text-right font-mono tabular-nums shrink-0">
                <div class="text-xl sm:text-2xl font-black text-amber-300 leading-none">
                  {{ item.data.bench_points.toFixed(1) }}
                </div>
                <div class="text-[9px] font-bold uppercase tracking-wider text-slate-500 mt-1">
                  Bench Pts
                </div>
              </div>
            </div>
          </div>

          <div class="mt-3 flex items-center justify-between gap-2 flex-wrap text-[11px] font-mono tabular-nums text-slate-400">
            <span>
              <strong class="text-slate-200">{{ item.data.bench_weeks }}</strong> bench wks
              · Peak <strong class="text-amber-300">{{ item.data.best_bench_week_points.toFixed(1) }}</strong> (W{{ item.data.best_bench_week }})
            </span>
            <span class="text-slate-500">
              Started: {{ item.data.starter_points.toFixed(1) }}
            </span>
          </div>
        </article>
      </div>
    </section>
  </div>
</template>
