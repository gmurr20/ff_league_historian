<script setup lang="ts">
import type { MostPointsForAccolade } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import { ChevronRight } from 'lucide-vue-next';

defineProps<{
  pointsFor: MostPointsForAccolade;
  seasonYear: number;
}>();

const emit = defineEmits<{
  (e: 'select'): void;
}>();
</script>

<template>
  <article
    role="button"
    tabindex="0"
    class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-amber-500/45 bg-[#0c111d] hover:bg-[#0f1626] p-4 sm:p-5 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500/50"
    @click="emit('select')"
    @keydown.enter="emit('select')"
    @keydown.space.prevent="emit('select')"
  >
    <div class="absolute top-0 inset-x-0 h-[2px] bg-amber-400/80" />

    <div>
      <!-- Eyebrow with Lamar Jackson Medallion (Strictly Most Points For) -->
      <header class="flex items-center justify-between gap-2">
        <div class="flex items-center gap-2.5 min-w-0">
          <div class="w-9 h-9 rounded-full overflow-hidden border border-amber-400/60 bg-slate-900 shrink-0">
            <img
              src="https://a.espncdn.com/i/headshots/nfl/players/full/3916387.png"
              alt="Lamar Jackson Award"
              class="w-full h-full object-cover object-top scale-110"
              loading="lazy"
            />
          </div>
          <div class="min-w-0">
            <span class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-amber-400 block truncate">
              LAMAR JACKSON AWARD
            </span>
            <span class="text-[11px] text-slate-400 block truncate">
              {{ seasonYear }} Most Points For
            </span>
          </div>
        </div>

        <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-amber-300 transition-colors shrink-0">
          <span>Weekly Log</span>
          <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
        </span>
      </header>

      <!-- Winner + Oversized Points For Stat -->
      <div class="mt-4 flex items-center justify-between gap-3 pb-3.5 border-b border-slate-800/80">
        <div class="flex items-center gap-2.5 min-w-0">
          <TeamAvatar :src="pointsFor.logo_url" :name="pointsFor.team_name" size="md" rounded="lg" />
          <div class="min-w-0">
            <div class="text-sm sm:text-base font-extrabold text-white truncate" :title="pointsFor.team_name">
              {{ pointsFor.team_name }}
            </div>
            <div class="text-xs text-slate-400 truncate">
              {{ pointsFor.manager_name }}
              <span class="font-mono text-slate-500">
                · {{ pointsFor.wins }}-{{ pointsFor.losses }}<span v-if="pointsFor.ties">-{{ pointsFor.ties }}</span>
              </span>
            </div>
          </div>
        </div>

        <div class="text-right font-mono tabular-nums shrink-0">
          <div class="text-2xl sm:text-3xl font-black text-amber-300 leading-none">
            {{ pointsFor.points_for.toFixed(1) }}
          </div>
          <div class="text-[9.5px] font-bold uppercase tracking-wider text-slate-500 mt-1">
            Points For
          </div>
        </div>
      </div>
    </div>

    <!-- Bottom Stat Strip -->
    <div class="mt-3 flex items-center justify-between gap-2 flex-wrap text-[11px] font-mono tabular-nums">
      <div class="flex items-center gap-3 text-slate-300">
        <span><strong class="text-white">{{ pointsFor.ppg.toFixed(1) }}</strong> PPG</span>
        <span class="text-slate-700">|</span>
        <span>
          Peak <strong class="text-amber-300">{{ pointsFor.high_week_points.toFixed(1) }}</strong>
          <span class="text-slate-500"> (W{{ pointsFor.high_week }})</span>
        </span>
      </div>
      <span v-if="pointsFor.payout_amount > 0" class="text-xs font-black text-emerald-400">
        +${{ pointsFor.payout_amount.toFixed(0) }}
      </span>
    </div>
  </article>
</template>
