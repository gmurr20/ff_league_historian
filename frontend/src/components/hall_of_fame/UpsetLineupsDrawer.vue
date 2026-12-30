<script setup lang="ts">
import { ref, watch } from 'vue';
import type { BiggestUpsetAccolade, TrophyLineupPlayer } from '@/types/api';
import SwipeDrawer from '@/components/ui/SwipeDrawer.vue';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import AccoladeEmblem from '@/components/hall_of_fame/AccoladeEmblem.vue';
import { positionTextClass, signed, signedClass } from '@/components/trades/tradeUi';

const props = defineProps<{
  modelValue: boolean;
  upset: BiggestUpsetAccolade | null;
  seasonYear?: number | null;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void;
}>();

type MobileView = 'both' | 'underdog' | 'favorite';
const mobileView = ref<MobileView>('both');

watch(
  () => props.modelValue,
  (open) => {
    if (open) mobileView.value = 'both';
  }
);

function delta(p: TrophyLineupPlayer): number {
  return p.actual_points - p.projected_points;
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
        <AccoladeEmblem kind="upset" size="sm" />
        <div class="min-w-0">
          <div class="flex items-center gap-2">
            <span class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-emerald-400">
              MATCHUP BOX SCORE
            </span>
            <span
              v-if="upset"
              class="text-[10px] font-mono font-bold uppercase px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700"
            >
              {{ upset.is_playoff ? `Playoffs · Wk ${upset.week}` : `Week ${upset.week}` }}
            </span>
          </div>
          <h2 class="text-base font-black text-white tracking-tight mt-0.5 truncate">
            {{ seasonYear ? `${seasonYear} ` : '' }}Biggest Upset Lineups
          </h2>
        </div>
      </div>
    </template>

    <div v-if="upset" class="space-y-4 pb-8">
      <!-- Broadcast Scorebug Header -->
      <section class="rounded-2xl border border-slate-800 bg-[#0c111d] p-4 space-y-3">
        <div class="grid grid-cols-2 gap-2.5 sm:gap-3">
          <!-- Underdog -->
          <div class="rounded-xl bg-slate-950/80 border border-emerald-500/35 p-2.5 sm:p-3 space-y-2">
            <div class="flex items-center gap-2 min-w-0">
              <TeamAvatar
                :src="upset.underdog_logo_url"
                :name="upset.underdog_team_name"
                size="sm"
                rounded="lg"
                class="hidden sm:flex"
              />
              <div class="min-w-0 flex-1">
                <span class="text-[9px] font-mono font-bold uppercase tracking-wider text-emerald-400 block">
                  Underdog · W
                </span>
                <div class="text-xs sm:text-sm font-bold text-white truncate">{{ upset.underdog_team_name }}</div>
                <div class="text-[10px] text-slate-400 truncate">{{ upset.underdog_manager_name }}</div>
              </div>
            </div>
            <div class="pt-2 border-t border-slate-800/80 flex items-baseline justify-between gap-1 font-mono tabular-nums">
              <span class="text-[10px] text-slate-400 whitespace-nowrap">Proj {{ upset.underdog_projected.toFixed(1) }}</span>
              <span class="text-lg sm:text-xl font-black text-emerald-400 whitespace-nowrap">{{ upset.underdog_actual.toFixed(1) }}</span>
            </div>
          </div>

          <!-- Favorite -->
          <div class="rounded-xl bg-slate-950/80 border border-slate-800 p-2.5 sm:p-3 space-y-2">
            <div class="flex items-center gap-2 min-w-0">
              <TeamAvatar
                :src="upset.favorite_logo_url"
                :name="upset.favorite_team_name"
                size="sm"
                rounded="lg"
                class="hidden sm:flex"
              />
              <div class="min-w-0 flex-1">
                <span class="text-[9px] font-mono font-bold uppercase tracking-wider text-rose-400 block">
                  Favorite · L
                </span>
                <div class="text-xs sm:text-sm font-bold text-slate-200 truncate">{{ upset.favorite_team_name }}</div>
                <div class="text-[10px] text-slate-500 truncate">{{ upset.favorite_manager_name }}</div>
              </div>
            </div>
            <div class="pt-2 border-t border-slate-800/80 flex items-baseline justify-between gap-1 font-mono tabular-nums">
              <span class="text-[10px] text-slate-400 whitespace-nowrap">Proj {{ upset.favorite_projected.toFixed(1) }}</span>
              <span class="text-lg sm:text-xl font-black text-slate-400 whitespace-nowrap">{{ upset.favorite_actual.toFixed(1) }}</span>
            </div>
          </div>
        </div>

        <!-- 3-Stat Spread Summary -->
        <div class="grid grid-cols-3 gap-2 font-mono tabular-nums text-center">
          <div class="rounded-lg bg-slate-950/80 border border-slate-800 py-2 px-1.5">
            <div class="text-[9px] font-sans uppercase font-semibold text-slate-500">Proj Deficit</div>
            <div class="text-xs sm:text-sm font-black text-amber-300 mt-0.5">&minus;{{ upset.projection_deficit.toFixed(1) }}</div>
          </div>
          <div class="rounded-lg bg-slate-950/80 border border-slate-800 py-2 px-1.5">
            <div class="text-[9px] font-sans uppercase font-semibold text-slate-500">Final Margin</div>
            <div class="text-xs sm:text-sm font-black text-emerald-400 mt-0.5">+{{ upset.actual_margin.toFixed(1) }}</div>
          </div>
          <div class="rounded-lg bg-slate-950/80 border border-slate-800 py-2 px-1.5">
            <div class="text-[9px] font-sans uppercase font-semibold text-slate-500">Total Swing</div>
            <div class="text-xs sm:text-sm font-black text-white mt-0.5">{{ upset.total_swing.toFixed(1) }} pts</div>
          </div>
        </div>
      </section>

      <!-- Mobile Team Filter (44px touch targets) -->
      <div class="flex md:hidden items-center gap-1 bg-slate-950 p-1 rounded-xl border border-slate-800">
        <button
          type="button"
          class="flex-1 min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="mobileView === 'both' ? 'bg-slate-800 text-white' : 'text-slate-400'"
          @click="mobileView = 'both'"
        >
          Matchup
        </button>
        <button
          type="button"
          class="flex-1 min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="mobileView === 'underdog' ? 'bg-slate-800 text-emerald-300' : 'text-slate-400'"
          @click="mobileView = 'underdog'"
        >
          Underdog
        </button>
        <button
          type="button"
          class="flex-1 min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="mobileView === 'favorite' ? 'bg-slate-800 text-slate-200' : 'text-slate-400'"
          @click="mobileView = 'favorite'"
        >
          Favorite
        </button>
      </div>

      <!-- Full Box Score Lineups -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-3.5">
        <!-- UNDERDOG COLUMN -->
        <section
          v-show="mobileView === 'both' || mobileView === 'underdog'"
          class="rounded-xl border border-emerald-500/25 bg-[#0c111d] overflow-hidden"
        >
          <div class="px-3.5 py-2.5 bg-slate-900/90 border-b border-slate-800 flex items-center justify-between gap-2">
            <span class="text-xs font-bold text-emerald-300 truncate">{{ upset.underdog_team_name }}</span>
            <span class="text-xs font-mono font-black text-emerald-400 tabular-nums shrink-0">
              {{ upset.underdog_actual.toFixed(1) }} pts
            </span>
          </div>

          <div class="px-3 py-1.5 bg-slate-950/70 border-b border-slate-800/80 grid grid-cols-[36px_1fr_46px_50px] gap-1.5 text-[9.5px] font-mono uppercase text-slate-500">
            <span>Slot</span>
            <span>Starter</span>
            <span class="text-right">Proj</span>
            <span class="text-right">Actual</span>
          </div>

          <div class="divide-y divide-slate-800/60">
            <div
              v-for="p in upset.underdog_starters"
              :key="`u-st-${p.player_id}-${p.slot_position}`"
              class="px-3 py-2 grid grid-cols-[36px_1fr_46px_50px] items-center gap-1.5 text-xs"
            >
              <span class="text-[10px] font-mono font-bold text-slate-500 uppercase">{{ p.slot_position }}</span>
              <div class="flex items-center gap-2 min-w-0">
                <PlayerAvatar :src="p.headshot_url" :name="p.full_name" :position="p.default_position" size="xs" />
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

          <!-- Underdog Bench -->
          <div v-if="upset.underdog_bench.length > 0" class="border-t border-slate-800">
            <div class="px-3 py-1.5 bg-slate-950/90 flex items-center justify-between text-[10px] font-mono uppercase text-slate-500">
              <span>Bench ({{ upset.underdog_bench.length }})</span>
              <span class="tabular-nums">{{ upset.underdog_bench_points.toFixed(1) }} pts</span>
            </div>
            <div class="divide-y divide-slate-800/50 bg-slate-950/40">
              <div
                v-for="p in upset.underdog_bench"
                :key="`u-be-${p.player_id}`"
                class="px-3 py-1.5 grid grid-cols-[36px_1fr_46px_50px] items-center gap-1.5 text-xs opacity-80"
              >
                <span class="text-[9.5px] font-mono text-slate-600 uppercase">{{ p.slot_position }}</span>
                <div class="min-w-0 truncate text-slate-300">
                  {{ p.full_name }}
                  <span class="text-[10px] font-mono ml-1" :class="positionTextClass(p.default_position)">
                    {{ p.default_position }}
                  </span>
                </div>
                <span class="text-right font-mono tabular-nums text-[10.5px] text-slate-600">
                  {{ p.projected_points.toFixed(1) }}
                </span>
                <span class="text-right font-mono tabular-nums text-slate-400 font-semibold">
                  {{ p.actual_points.toFixed(1) }}
                </span>
              </div>
            </div>
          </div>
        </section>

        <!-- FAVORITE COLUMN -->
        <section
          v-show="mobileView === 'both' || mobileView === 'favorite'"
          class="rounded-xl border border-slate-800 bg-[#0c111d] overflow-hidden"
        >
          <div class="px-3.5 py-2.5 bg-slate-900/90 border-b border-slate-800 flex items-center justify-between gap-2">
            <span class="text-xs font-bold text-slate-200 truncate">{{ upset.favorite_team_name }}</span>
            <span class="text-xs font-mono font-black text-slate-400 tabular-nums shrink-0">
              {{ upset.favorite_actual.toFixed(1) }} pts
            </span>
          </div>

          <div class="px-3 py-1.5 bg-slate-950/70 border-b border-slate-800/80 grid grid-cols-[36px_1fr_46px_50px] gap-1.5 text-[9.5px] font-mono uppercase text-slate-500">
            <span>Slot</span>
            <span>Starter</span>
            <span class="text-right">Proj</span>
            <span class="text-right">Actual</span>
          </div>

          <div class="divide-y divide-slate-800/60">
            <div
              v-for="p in upset.favorite_starters"
              :key="`f-st-${p.player_id}-${p.slot_position}`"
              class="px-3 py-2 grid grid-cols-[36px_1fr_46px_50px] items-center gap-1.5 text-xs"
            >
              <span class="text-[10px] font-mono font-bold text-slate-500 uppercase">{{ p.slot_position }}</span>
              <div class="flex items-center gap-2 min-w-0">
                <PlayerAvatar :src="p.headshot_url" :name="p.full_name" :position="p.default_position" size="xs" />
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

          <!-- Favorite Bench -->
          <div v-if="upset.favorite_bench.length > 0" class="border-t border-slate-800">
            <div class="px-3 py-1.5 bg-slate-950/90 flex items-center justify-between text-[10px] font-mono uppercase text-slate-500">
              <span>Bench ({{ upset.favorite_bench.length }})</span>
              <span class="tabular-nums">{{ upset.favorite_bench_points.toFixed(1) }} pts</span>
            </div>
            <div class="divide-y divide-slate-800/50 bg-slate-950/40">
              <div
                v-for="p in upset.favorite_bench"
                :key="`f-be-${p.player_id}`"
                class="px-3 py-1.5 grid grid-cols-[36px_1fr_46px_50px] items-center gap-1.5 text-xs opacity-80"
              >
                <span class="text-[9.5px] font-mono text-slate-600 uppercase">{{ p.slot_position }}</span>
                <div class="min-w-0 truncate text-slate-300">
                  {{ p.full_name }}
                  <span class="text-[10px] font-mono ml-1" :class="positionTextClass(p.default_position)">
                    {{ p.default_position }}
                  </span>
                </div>
                <span class="text-right font-mono tabular-nums text-[10.5px] text-slate-600">
                  {{ p.projected_points.toFixed(1) }}
                </span>
                <span class="text-right font-mono tabular-nums text-slate-400 font-semibold">
                  {{ p.actual_points.toFixed(1) }}
                </span>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  </SwipeDrawer>
</template>
