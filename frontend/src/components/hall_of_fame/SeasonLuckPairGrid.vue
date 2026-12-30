<script setup lang="ts">
import type { SeasonLuckAccolade } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import AccoladeEmblem from '@/components/hall_of_fame/AccoladeEmblem.vue';
import { ChevronRight } from 'lucide-vue-next';

defineProps<{
  luckiest: SeasonLuckAccolade | null;
  unluckiest: SeasonLuckAccolade | null;
}>();

const emit = defineEmits<{
  (e: 'select', accolade: SeasonLuckAccolade, mode: 'luckiest' | 'unluckiest'): void;
}>();

function formatRec(w: number, l: number, t: number): string {
  return t > 0 ? `${w}–${l}–${t}` : `${w}–${l}`;
}

function formatDelta(val: number): string {
  if (val > 0) return `+${val.toFixed(1)}`;
  if (val < 0) return `\u2212${Math.abs(val).toFixed(1)}`;
  return '0.0';
}
</script>

<template>
  <div
    v-if="luckiest || unluckiest"
    class="grid grid-cols-1 lg:grid-cols-2 gap-3.5"
  >
    <!-- 1. LUCKIEST TEAM -->
    <article
      v-if="luckiest"
      role="button"
      tabindex="0"
      class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-emerald-500/45 bg-[#0c111d] hover:bg-[#0f1626] p-4 sm:p-5 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500/50"
      :class="!unluckiest ? 'lg:col-span-2' : ''"
      @click="emit('select', luckiest, 'luckiest')"
      @keydown.enter="emit('select', luckiest, 'luckiest')"
      @keydown.space.prevent="emit('select', luckiest, 'luckiest')"
    >
      <div class="absolute top-0 inset-x-0 h-[2px] bg-emerald-500/75" />

      <div>
        <header class="flex items-center justify-between gap-2">
          <div class="flex items-center gap-2.5 min-w-0">
            <AccoladeEmblem kind="luckiest" size="md" />
            <div class="min-w-0">
              <span class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-emerald-400 block">
                LUCKIEST TEAM
              </span>
              <span class="text-[11px] text-slate-400 block">
                Regular Season
              </span>
            </div>
          </div>

          <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-emerald-300 transition-colors shrink-0">
            <span>All {{ luckiest.leaderboard?.length || 12 }}</span>
            <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
          </span>
        </header>

        <div class="mt-3.5 flex items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
          <div class="flex items-center gap-2.5 min-w-0">
            <TeamAvatar :src="luckiest.logo_url" :name="luckiest.team_name" size="md" rounded="lg" class="shrink-0" />
            <div class="min-w-0">
              <div class="text-sm sm:text-base font-extrabold text-white truncate" :title="luckiest.team_name">
                {{ luckiest.team_name }}
              </div>
              <div class="text-xs text-slate-400 truncate">{{ luckiest.manager_name }}</div>
            </div>
          </div>

          <div class="text-right font-mono tabular-nums shrink-0">
            <div class="text-2xl sm:text-3xl font-black text-emerald-400 leading-none">
              {{ formatDelta(luckiest.luck_wins_delta) }}
            </div>
            <div class="text-[9.5px] font-bold uppercase tracking-wider text-slate-500 mt-1 whitespace-nowrap">
              Wins vs Median
            </div>
          </div>
        </div>
      </div>

      <div class="mt-3 flex items-center justify-between gap-2 flex-wrap text-[11px] font-mono tabular-nums">
        <span class="text-slate-300 whitespace-nowrap">
          Actual <strong class="text-white">{{ formatRec(luckiest.actual_wins, luckiest.actual_losses, luckiest.actual_ties) }}</strong>
          <span class="text-slate-600 mx-1">·</span>
          Median <strong class="text-slate-200">{{ formatRec(luckiest.median_wins, luckiest.median_losses, luckiest.median_ties) }}</strong>
        </span>
        <span class="text-emerald-400 font-bold whitespace-nowrap">
          {{ luckiest.lucky_wins }} {{ luckiest.lucky_wins === 1 ? 'lucky win' : 'lucky wins' }}
        </span>
      </div>
    </article>

    <!-- 2. UNLUCKIEST TEAM -->
    <article
      v-if="unluckiest"
      role="button"
      tabindex="0"
      class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-rose-500/45 bg-[#0c111d] hover:bg-[#0f1626] p-4 sm:p-5 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-rose-500/50"
      :class="!luckiest ? 'lg:col-span-2' : ''"
      @click="emit('select', unluckiest, 'unluckiest')"
      @keydown.enter="emit('select', unluckiest, 'unluckiest')"
      @keydown.space.prevent="emit('select', unluckiest, 'unluckiest')"
    >
      <div class="absolute top-0 inset-x-0 h-[2px] bg-rose-500/75" />

      <div>
        <header class="flex items-center justify-between gap-2">
          <div class="flex items-center gap-2.5 min-w-0">
            <AccoladeEmblem kind="unluckiest" size="md" />
            <div class="min-w-0">
              <span class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-rose-400 block">
                UNLUCKIEST TEAM
              </span>
              <span class="text-[11px] text-slate-400 block">
                Regular Season
              </span>
            </div>
          </div>

          <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-rose-300 transition-colors shrink-0">
            <span>All {{ unluckiest.leaderboard?.length || 12 }}</span>
            <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
          </span>
        </header>

        <div class="mt-3.5 flex items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
          <div class="flex items-center gap-2.5 min-w-0">
            <TeamAvatar :src="unluckiest.logo_url" :name="unluckiest.team_name" size="md" rounded="lg" class="shrink-0" />
            <div class="min-w-0">
              <div class="text-sm sm:text-base font-extrabold text-white truncate" :title="unluckiest.team_name">
                {{ unluckiest.team_name }}
              </div>
              <div class="text-xs text-slate-400 truncate">{{ unluckiest.manager_name }}</div>
            </div>
          </div>

          <div class="text-right font-mono tabular-nums shrink-0">
            <div class="text-2xl sm:text-3xl font-black text-rose-400 leading-none">
              {{ formatDelta(unluckiest.luck_wins_delta) }}
            </div>
            <div class="text-[9.5px] font-bold uppercase tracking-wider text-slate-500 mt-1 whitespace-nowrap">
              Wins vs Median
            </div>
          </div>
        </div>
      </div>

      <div class="mt-3 flex items-center justify-between gap-2 flex-wrap text-[11px] font-mono tabular-nums">
        <span class="text-slate-300 whitespace-nowrap">
          Actual <strong class="text-white">{{ formatRec(unluckiest.actual_wins, unluckiest.actual_losses, unluckiest.actual_ties) }}</strong>
          <span class="text-slate-600 mx-1">·</span>
          Median <strong class="text-slate-200">{{ formatRec(unluckiest.median_wins, unluckiest.median_losses, unluckiest.median_ties) }}</strong>
        </span>
        <span class="text-rose-400 font-bold whitespace-nowrap">
          {{ unluckiest.unlucky_losses }} {{ unluckiest.unlucky_losses === 1 ? 'unlucky loss' : 'unlucky losses' }}
        </span>
      </div>
    </article>
  </div>
</template>
