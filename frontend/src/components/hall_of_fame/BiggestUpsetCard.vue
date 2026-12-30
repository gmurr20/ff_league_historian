<script setup lang="ts">
import type { BiggestUpsetAccolade } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import { Zap, TrendingUp, Flame } from 'lucide-vue-next';

defineProps<{
  upset: BiggestUpsetAccolade;
}>();
</script>

<template>
  <div
    class="relative rounded-2xl overflow-hidden border border-cyan-500/35 bg-gradient-to-br from-cyan-950/40 via-slate-900 to-slate-950 p-4 sm:p-5 shadow-lg flex flex-col justify-between"
  >
    <div class="absolute top-0 inset-x-0 h-0.5 bg-gradient-to-r from-cyan-400 via-emerald-400 to-cyan-400 opacity-80" />

    <!-- Header Row -->
    <div class="flex items-start justify-between gap-2">
      <div class="flex items-center gap-2.5 min-w-0">
        <div
          class="w-10 h-10 rounded-xl bg-cyan-500/15 border border-cyan-400/40 flex items-center justify-center text-cyan-300 shrink-0 shadow-[0_0_14px_rgba(34,211,238,0.2)]"
        >
          <Zap class="w-5 h-5 fill-cyan-400/30" />
        </div>
        <div class="min-w-0">
          <div class="flex items-center gap-1.5 flex-wrap">
            <span class="text-[10px] font-black font-mono uppercase tracking-widest text-cyan-300">
              BIGGEST UPSET
            </span>
            <span
              class="text-[9px] font-mono font-bold uppercase px-1.5 py-0.5 rounded border"
              :class="
                upset.is_playoff
                  ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                  : 'bg-slate-800/90 text-slate-300 border-slate-700'
              "
            >
              {{ upset.is_playoff ? `Playoffs · Wk ${upset.week}` : `Week ${upset.week}` }}
            </span>
          </div>
          <p class="text-[11px] text-slate-400 font-medium truncate">
            David vs. Goliath · Largest Pre-Game Projection Deficit
          </p>
        </div>
      </div>

      <!-- Deficit Pill -->
      <div class="shrink-0 text-right bg-cyan-950/70 border border-cyan-400/40 rounded-xl px-2.5 py-1.5">
        <div class="text-base sm:text-lg font-black font-mono tabular-nums text-cyan-300 leading-none">
          -{{ upset.projection_deficit.toFixed(1) }}
        </div>
        <div class="text-[9px] font-mono font-bold uppercase tracking-wider text-cyan-200/80 mt-0.5">
          PROJ DOG
        </div>
      </div>
    </div>

    <!-- Head-to-Head Upset Scoreboard -->
    <div class="mt-4 grid grid-cols-2 gap-2.5">
      <!-- Underdog Winner -->
      <div class="rounded-xl bg-emerald-950/35 border border-emerald-500/40 p-2.5 sm:p-3 flex flex-col justify-between gap-2">
        <div class="flex items-center gap-2 min-w-0">
          <TeamAvatar
            :src="upset.underdog_logo_url"
            :name="upset.underdog_team_name"
            size="sm"
            rounded="lg"
            class="shrink-0"
          />
          <div class="min-w-0">
            <span class="text-[9px] font-mono font-black uppercase tracking-wider text-emerald-400 block">
              UNDERDOG W
            </span>
            <div class="text-xs sm:text-sm font-extrabold text-white truncate" :title="upset.underdog_team_name">
              {{ upset.underdog_team_name }}
            </div>
            <div class="text-[10px] text-slate-400 truncate">
              {{ upset.underdog_manager_name }}
            </div>
          </div>
        </div>

        <div class="pt-2 border-t border-emerald-500/20 flex items-baseline justify-between font-mono tabular-nums">
          <span class="text-[10px] text-slate-400">
            Proj {{ upset.underdog_projected.toFixed(1) }}
          </span>
          <span class="text-base sm:text-lg font-black text-emerald-400">
            {{ upset.underdog_actual.toFixed(1) }}
          </span>
        </div>
      </div>

      <!-- Favorite Loser -->
      <div class="rounded-xl bg-slate-950/75 border border-slate-800 p-2.5 sm:p-3 flex flex-col justify-between gap-2 opacity-90">
        <div class="flex items-center gap-2 min-w-0">
          <TeamAvatar
            :src="upset.favorite_logo_url"
            :name="upset.favorite_team_name"
            size="sm"
            rounded="lg"
            class="shrink-0 grayscale-[30%]"
          />
          <div class="min-w-0">
            <span class="text-[9px] font-mono font-black uppercase tracking-wider text-rose-400 block">
              FAVORITE L
            </span>
            <div class="text-xs sm:text-sm font-bold text-slate-200 truncate" :title="upset.favorite_team_name">
              {{ upset.favorite_team_name }}
            </div>
            <div class="text-[10px] text-slate-500 truncate">
              {{ upset.favorite_manager_name }}
            </div>
          </div>
        </div>

        <div class="pt-2 border-t border-slate-800/80 flex items-baseline justify-between font-mono tabular-nums">
          <span class="text-[10px] text-slate-400">
            Proj {{ upset.favorite_projected.toFixed(1) }}
          </span>
          <span class="text-base sm:text-lg font-black text-slate-400">
            {{ upset.favorite_actual.toFixed(1) }}
          </span>
        </div>
      </div>
    </div>

    <!-- Swing Summary + Upset Hero -->
    <div class="mt-3 pt-2.5 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-2 text-[10.5px] font-mono">
      <div class="flex items-center gap-1.5 flex-wrap">
        <span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 font-bold tabular-nums">
          <TrendingUp class="w-3 h-3" />
          <span>Won by +{{ upset.actual_margin.toFixed(1) }}</span>
        </span>
        <span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-slate-800/90 border border-slate-700 text-cyan-300 font-bold tabular-nums">
          <span>{{ upset.total_swing.toFixed(1) }} pt swing</span>
        </span>
      </div>

      <div
        v-if="upset.top_hero_name"
        class="flex items-center gap-1.5 min-w-0 text-slate-300"
      >
        <Flame class="w-3 h-3 text-amber-400 shrink-0" />
        <PlayerAvatar
          :src="upset.top_hero_headshot_url"
          :name="upset.top_hero_name"
          :position="upset.top_hero_position"
          size="xs"
        />
        <span class="truncate font-sans text-[11px] font-semibold">
          {{ upset.top_hero_name }}
        </span>
        <span v-if="upset.top_hero_points != null" class="text-emerald-400 font-bold tabular-nums shrink-0">
          {{ upset.top_hero_points.toFixed(1) }}
        </span>
      </div>
    </div>
  </div>
</template>
