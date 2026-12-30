<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import type { WorstManagerWeekAccolade } from '@/types/api';
import SwipeDrawer from '@/components/ui/SwipeDrawer.vue';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import AccoladeEmblem from '@/components/hall_of_fame/AccoladeEmblem.vue';
import { positionTextClass } from '@/components/trades/tradeUi';

const props = defineProps<{
  modelValue: boolean;
  fumble: WorstManagerWeekAccolade | null;
  seasonYear?: number | null;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void;
}>();

type MobileTab = 'lineup' | 'bench';
const mobileTab = ref<MobileTab>('lineup');

watch(
  () => props.modelValue,
  (open) => {
    if (open) mobileTab.value = 'lineup';
  }
);

const missedBenchHeroes = computed(() =>
  (props.fumble?.bench ?? []).filter((p) => p.is_optimal)
);

const outcomeCallout = computed(() => {
  const f = props.fumble;
  if (!f) return null;
  if (f.would_have_won) {
    const swing = f.optimal_score - f.opponent_score;
    return {
      text: `Lost ${f.actual_score.toFixed(1)}–${f.opponent_score.toFixed(1)} vs ${f.opponent_team_name} · Optimal wins by +${swing.toFixed(1)}`,
      cls: 'bg-rose-500/10 border-rose-500/35 text-rose-200',
    };
  }
  if (f.did_lose) {
    return {
      text: `Lost ${f.actual_score.toFixed(1)}–${f.opponent_score.toFixed(1)} vs ${f.opponent_team_name}`,
      cls: 'bg-slate-900 border-slate-800 text-slate-300',
    };
  }
  return {
    text: `Still beat ${f.opponent_team_name} (${f.actual_score.toFixed(1)}–${f.opponent_score.toFixed(1)})`,
    cls: 'bg-amber-500/10 border-amber-500/30 text-amber-200',
  };
});
</script>

<template>
  <SwipeDrawer
    :model-value="modelValue"
    max-height="max-h-[92dvh]"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <template #header>
      <div class="flex items-center gap-2.5 min-w-0">
        <AccoladeEmblem kind="worst_week" size="sm" />
        <div class="min-w-0">
          <div class="flex items-center gap-2">
            <span class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-rose-400">
              WORST MANAGER WEEK
            </span>
            <span
              v-if="fumble"
              class="text-[10px] font-mono font-bold uppercase px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700 shrink-0"
            >
              {{ fumble.is_playoff ? `Playoffs · Wk ${fumble.week}` : `Week ${fumble.week}` }}
            </span>
          </div>
          <h2 class="text-base font-black text-white tracking-tight mt-0.5 truncate">
            {{ seasonYear ? `${seasonYear} ` : '' }}Optimal vs Actual Lineup
          </h2>
        </div>
      </div>
    </template>

    <div v-if="fumble" class="space-y-4 pb-8">
      <!-- Manager Identity + Efficiency Summary -->
      <section class="rounded-2xl border border-slate-800 bg-[#0c111d] p-4 space-y-3">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div class="flex items-center gap-2.5 min-w-0">
            <TeamAvatar :src="fumble.logo_url" :name="fumble.team_name" size="md" rounded="lg" class="shrink-0" />
            <div class="min-w-0">
              <div class="text-sm sm:text-base font-extrabold text-white break-words leading-snug">
                {{ fumble.team_name }}
              </div>
              <div class="text-xs text-slate-400 truncate">{{ fumble.manager_name }}</div>
            </div>
          </div>

          <div class="grid grid-cols-3 gap-2 font-mono tabular-nums shrink-0">
            <div class="rounded-xl bg-slate-950/90 border border-rose-500/30 px-2.5 py-2 text-center">
              <div class="text-base sm:text-lg font-black text-amber-300 leading-none">
                &minus;{{ fumble.points_left_on_bench.toFixed(1) }}
              </div>
              <div class="text-[9px] font-bold uppercase tracking-wider text-slate-500 mt-1">
                Left on Bench
              </div>
            </div>
            <div class="rounded-xl bg-slate-950/90 border border-slate-800 px-2.5 py-2 text-center">
              <div class="text-base sm:text-lg font-black text-rose-400 leading-none">
                {{ fumble.starter_pct.toFixed(1) }}%
              </div>
              <div class="text-[9px] font-bold uppercase tracking-wider text-slate-500 mt-1">
                Efficiency
              </div>
            </div>
            <div class="rounded-xl bg-slate-950/90 border border-slate-800 px-2.5 py-2 text-center">
              <div class="text-base sm:text-lg font-black text-emerald-400 leading-none">
                {{ fumble.optimal_score.toFixed(1) }}
              </div>
              <div class="text-[9px] font-bold uppercase tracking-wider text-slate-500 mt-1">
                Optimal
              </div>
            </div>
          </div>
        </div>

        <div
          v-if="outcomeCallout"
          class="text-[11px] font-mono font-semibold px-3 py-2 rounded-xl border leading-snug"
          :class="outcomeCallout.cls"
        >
          {{ outcomeCallout.text }}
        </div>

        <!-- Benched Optimal Players Quick Chips -->
        <div v-if="missedBenchHeroes.length > 0" class="flex flex-wrap items-center gap-1.5 text-[11px] font-mono">
          <span class="text-[10px] uppercase font-bold tracking-wider text-slate-500 mr-1">Should Have Started:</span>
          <span
            v-for="hero in missedBenchHeroes"
            :key="`hero-${hero.player_id}`"
            class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 font-semibold tabular-nums"
          >
            <span>{{ hero.full_name }}</span>
            <span class="text-emerald-400 font-bold">{{ hero.actual_points.toFixed(1) }}</span>
          </span>
        </div>
      </section>

      <!-- Mobile 44px Segmented Tabs -->
      <div class="flex md:hidden items-center gap-1 bg-slate-950 p-1 rounded-xl border border-slate-800">
        <button
          type="button"
          class="flex-1 min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="mobileTab === 'lineup' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
          @click="mobileTab = 'lineup'"
        >
          Optimal vs Actual ({{ fumble.starters.length }})
        </button>
        <button
          type="button"
          class="flex-1 min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="mobileTab === 'bench' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
          @click="mobileTab = 'bench'"
        >
          Bench ({{ fumble.bench.length }})
        </button>
      </div>

      <!-- Desktop Side-by-Side / Mobile Tabbed Lineups -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
        <!-- Started Lineup -->
        <div
          class="rounded-xl bg-[#0c111d] border border-slate-800/90 overflow-hidden"
          :class="mobileTab === 'lineup' ? 'block' : 'hidden md:block'"
        >
          <div class="px-3 py-2.5 bg-slate-900/80 border-b border-slate-800 flex items-center justify-between text-[10px] font-mono font-bold uppercase tracking-wider">
            <span class="text-slate-300">Started Lineup</span>
            <span class="text-white tabular-nums">{{ fumble.actual_score.toFixed(1) }} pts</span>
          </div>

          <div class="divide-y divide-slate-800/60">
            <div
              v-for="p in fumble.starters"
              :key="`st-${p.player_id}`"
              class="px-3 py-2.5 flex items-center justify-between gap-2 text-xs"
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
          class="rounded-xl bg-[#0c111d] border border-slate-800/90 overflow-hidden"
          :class="mobileTab === 'bench' ? 'block' : 'hidden md:block'"
        >
          <div class="px-3 py-2.5 bg-slate-900/80 border-b border-slate-800 flex items-center justify-between text-[10px] font-mono font-bold uppercase tracking-wider">
            <span class="text-slate-300">Bench</span>
            <span class="text-emerald-400 tabular-nums">Optimal {{ fumble.optimal_score.toFixed(1) }}</span>
          </div>

          <div class="divide-y divide-slate-800/60">
            <div
              v-for="p in fumble.bench"
              :key="`be-${p.player_id}`"
              class="px-3 py-2.5 flex items-center justify-between gap-2 text-xs"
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
    </div>
  </SwipeDrawer>
</template>
