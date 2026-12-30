<script setup lang="ts">
import type { PositionalMvpAccolade } from '@/types/api';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import { positionBadgeClass, compactName } from '@/components/trades/tradeUi';
import { ChevronRight } from 'lucide-vue-next';

defineProps<{
  mvps: PositionalMvpAccolade[];
  seasonYear: number;
}>();

const emit = defineEmits<{
  (e: 'select-player', mvp: PositionalMvpAccolade): void;
}>();

function playoffPts(mvp: PositionalMvpAccolade): number {
  return mvp.playoff_points ?? mvp.playoff_starter_points;
}
</script>

<template>
  <section class="space-y-3">
    <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-1">
      <div>
        <span class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-slate-500">
          ALL-LEAGUE FIRST TEAM
        </span>
        <h3 class="text-base sm:text-lg font-black text-white tracking-tight">
          {{ seasonYear }} Positional MVPs
        </h3>
      </div>
      <span class="text-[10.5px] font-mono text-slate-500">
        Ranked by total points · Tap for Top 12 &amp; game logs
      </span>
    </div>

    <div class="grid grid-cols-2 sm:grid-cols-3 gap-2.5 sm:gap-3">
      <article
        v-for="mvp in mvps"
        :key="mvp.position"
        role="button"
        tabindex="0"
        class="group rounded-2xl border border-slate-800/90 hover:border-slate-600 bg-[#0c111d] hover:bg-[#0f1626] p-3 sm:p-3.5 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500/50"
        @click="emit('select-player', mvp)"
        @keydown.enter="emit('select-player', mvp)"
        @keydown.space.prevent="emit('select-player', mvp)"
      >
        <div>
          <!-- Position Tag + Top 12 Tap Cue -->
          <div class="flex items-center justify-between gap-1 mb-2.5">
            <span
              class="text-[10px] font-mono font-black uppercase tracking-wider px-1.5 py-0.5 rounded border"
              :class="positionBadgeClass(mvp.position)"
            >
              {{ mvp.position }}
            </span>

            <span class="inline-flex items-center gap-0.5 text-[10px] font-mono font-semibold text-slate-400 group-hover:text-amber-300 transition-colors shrink-0">
              <span>Top 12</span>
              <ChevronRight class="w-3 h-3 group-hover:translate-x-0.5 transition-transform" />
            </span>
          </div>

          <!-- Player Identity -->
          <div class="flex items-center gap-2 sm:gap-2.5 min-w-0">
            <PlayerAvatar
              :src="mvp.headshot_url"
              :name="mvp.full_name"
              :position="mvp.position"
              size="sm"
              class="sm:w-9 sm:h-9"
            />
            <div class="min-w-0 flex-1">
              <div class="sm:hidden text-xs font-bold text-white leading-tight truncate" :title="mvp.full_name">
                {{ compactName(mvp.full_name, 14) }}
              </div>
              <div class="hidden sm:block text-sm font-bold text-white leading-tight truncate" :title="mvp.full_name">
                {{ mvp.full_name }}
              </div>
              <div class="text-[10px] font-mono text-slate-400 mt-0.5 truncate">
                {{ mvp.pro_team }} · {{ mvp.ppg.toFixed(1) }} PPG
              </div>
            </div>
          </div>
        </div>

        <!-- Clean Total Points + Playoff Points Footer -->
        <div class="mt-3 pt-2.5 border-t border-slate-800/80 space-y-1">
          <div class="flex items-baseline justify-between gap-1 font-mono tabular-nums">
            <span class="text-base sm:text-lg font-black text-white leading-none">
              {{ mvp.total_points.toFixed(1) }}
              <span class="text-[9.5px] font-semibold text-slate-500">pts</span>
            </span>
            <span
              v-if="playoffPts(mvp) > 0"
              class="text-[10px] text-amber-300 font-bold shrink-0"
            >
              PO {{ playoffPts(mvp).toFixed(1) }}
            </span>
          </div>

          <div class="text-[10px] text-slate-400 truncate" :title="`${mvp.primary_team_name} (${mvp.primary_manager_name})`">
            {{ mvp.primary_team_name }}
          </div>
        </div>
      </article>
    </div>
  </section>
</template>
