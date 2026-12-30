<script setup lang="ts">
import type { PositionalMvpAccolade } from '@/types/api';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import { Award, Sparkles } from 'lucide-vue-next';

defineProps<{
  mvps: PositionalMvpAccolade[];
  seasonYear: number;
}>();

function posAccent(pos: string): {
  border: string;
  badge: string;
  glow: string;
  score: string;
  label: string;
} {
  switch (pos.toUpperCase()) {
    case 'QB':
      return {
        border: 'border-rose-500/30 hover:border-rose-400/50',
        badge: 'bg-rose-500/15 text-rose-300 border-rose-500/35',
        glow: 'from-rose-950/30',
        score: 'text-rose-300',
        label: 'BEST QB',
      };
    case 'RB':
      return {
        border: 'border-emerald-500/30 hover:border-emerald-400/50',
        badge: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
        glow: 'from-emerald-950/30',
        score: 'text-emerald-300',
        label: 'BEST RB',
      };
    case 'WR':
      return {
        border: 'border-sky-500/30 hover:border-sky-400/50',
        badge: 'bg-sky-500/15 text-sky-300 border-sky-500/35',
        glow: 'from-sky-950/30',
        score: 'text-sky-300',
        label: 'BEST WR',
      };
    case 'TE':
      return {
        border: 'border-amber-500/30 hover:border-amber-400/50',
        badge: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
        glow: 'from-amber-950/30',
        score: 'text-amber-300',
        label: 'BEST TE',
      };
    case 'D/ST':
      return {
        border: 'border-purple-500/30 hover:border-purple-400/50',
        badge: 'bg-purple-500/15 text-purple-300 border-purple-500/35',
        glow: 'from-purple-950/30',
        score: 'text-purple-300',
        label: 'BEST D/ST',
      };
    case 'K':
      return {
        border: 'border-indigo-500/30 hover:border-indigo-400/50',
        badge: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/35',
        glow: 'from-indigo-950/30',
        score: 'text-indigo-300',
        label: 'BEST K',
      };
    default:
      return {
        border: 'border-slate-700/80',
        badge: 'bg-slate-800 text-slate-300 border-slate-700',
        glow: 'from-slate-900',
        score: 'text-slate-200',
        label: `BEST ${pos}`,
      };
  }
}
</script>

<template>
  <div class="space-y-3">
    <!-- Section Subheader -->
    <div class="flex flex-col sm:flex-row sm:items-end justify-between gap-1.5">
      <div>
        <div class="flex items-center gap-2">
          <Award class="w-4 h-4 text-amber-400 shrink-0" />
          <h3 class="text-sm sm:text-base font-black text-white uppercase tracking-tight">
            {{ seasonYear }} All-League First Team
          </h3>
        </div>
        <p class="text-[11px] text-slate-400 mt-0.5">
          Top player at every position — starter production + 1.5× playoff clutch bonus
        </p>
      </div>
      <span class="text-[10px] font-mono text-slate-500 self-start sm:self-auto">
        Starter 1.0× · Playoffs 1.5× · Bench 0.3×
      </span>
    </div>

    <!-- 2-Col Mobile / 3-Col Desktop Trading Card Grid -->
    <div class="grid grid-cols-2 sm:grid-cols-3 gap-2.5 sm:gap-3.5">
      <div
        v-for="mvp in mvps"
        :key="mvp.position"
        class="relative rounded-2xl bg-gradient-to-b via-slate-900/95 to-slate-950 border p-3 sm:p-3.5 flex flex-col justify-between transition-colors shadow-sm"
        :class="[posAccent(mvp.position).glow, posAccent(mvp.position).border]"
      >
        <!-- Top Row: Position Crown Pill + Playoff Bonus -->
        <div class="flex items-center justify-between gap-1 mb-2.5">
          <span
            class="text-[9.5px] font-black font-mono uppercase tracking-wider px-2 py-0.5 rounded-md border shrink-0"
            :class="posAccent(mvp.position).badge"
          >
            {{ posAccent(mvp.position).label }}
          </span>
          <span
            v-if="mvp.playoff_bonus_points > 0"
            class="inline-flex items-center gap-0.5 text-[9px] font-mono font-bold text-amber-300 bg-amber-500/15 border border-amber-500/30 px-1.5 py-0.5 rounded truncate"
            :title="`Playoff Starter Pts: ${mvp.playoff_starter_points.toFixed(1)} (+${mvp.playoff_bonus_points.toFixed(1)} bonus)`"
          >
            <Sparkles class="w-2.5 h-2.5 shrink-0" />
            <span>+{{ mvp.playoff_bonus_points.toFixed(0) }} PO</span>
          </span>
        </div>

        <!-- Player Avatar + Identity -->
        <div class="flex items-center gap-2.5 min-w-0">
          <PlayerAvatar
            :src="mvp.headshot_url"
            :name="mvp.full_name"
            :position="mvp.position"
            size="lg"
            class="ring-1 ring-slate-700/80"
          />
          <div class="min-w-0 flex-1">
            <div class="text-xs sm:text-sm font-extrabold text-white leading-tight truncate" :title="mvp.full_name">
              {{ mvp.full_name }}
            </div>
            <div class="text-[10px] font-mono text-slate-400 mt-0.5 truncate">
              {{ mvp.pro_team }} · {{ mvp.ppg.toFixed(1) }} PPG
            </div>
          </div>
        </div>

        <!-- Primary Score + Breakdown -->
        <div class="mt-3 pt-2.5 border-t border-slate-800/80 space-y-1.5">
          <div class="flex items-baseline justify-between gap-1 font-mono tabular-nums">
            <div>
              <span class="text-base sm:text-lg font-black" :class="posAccent(mvp.position).score">
                {{ mvp.weighted_score.toFixed(1) }}
              </span>
              <span class="text-[9px] text-slate-400 ml-0.5 uppercase">SCR</span>
            </div>
            <span class="text-[10px] text-slate-300 font-bold">
              {{ mvp.total_points.toFixed(1) }} pts
            </span>
          </div>

          <div class="flex items-center justify-between gap-1 text-[10px] text-slate-400">
            <span class="truncate" :title="`${mvp.primary_team_name} (${mvp.primary_manager_name})`">
              {{ mvp.primary_team_name }}
            </span>
            <span class="font-mono shrink-0 text-slate-500">
              {{ mvp.weeks_started }}W
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
