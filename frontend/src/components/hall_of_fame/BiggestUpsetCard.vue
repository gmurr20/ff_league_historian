<script setup lang="ts">
import type { BiggestUpsetAccolade } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import AccoladeEmblem from '@/components/hall_of_fame/AccoladeEmblem.vue';
import { ChevronRight } from 'lucide-vue-next';

defineProps<{
  upset: BiggestUpsetAccolade;
}>();

const emit = defineEmits<{
  (e: 'select'): void;
}>();
</script>

<template>
  <article
    role="button"
    tabindex="0"
    class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-sky-500/45 bg-[#0c111d] hover:bg-[#0f1626] p-4 sm:p-5 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500/50"
    @click="emit('select')"
    @keydown.enter="emit('select')"
    @keydown.space.prevent="emit('select')"
  >
    <div class="absolute top-0 inset-x-0 h-[2px] bg-sky-400/70" />

    <!-- Eyebrow Header with David's Slingshot Emblem -->
    <header class="flex items-start justify-between gap-2">
      <div class="flex items-center gap-2.5 min-w-0">
        <AccoladeEmblem kind="upset" size="md" />
        <div class="min-w-0">
          <div class="flex items-center gap-2 flex-wrap">
            <span class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-sky-400">
              BIGGEST UPSET
            </span>
            <span
              class="text-[10px] font-mono font-bold uppercase px-1.5 py-0.5 rounded border"
              :class="
                upset.is_playoff
                  ? 'bg-amber-500/15 text-amber-300 border-amber-500/35'
                  : 'bg-slate-900 text-slate-300 border-slate-800'
              "
            >
              {{ upset.is_playoff ? `Playoffs · Wk ${upset.week}` : `Week ${upset.week}` }}
            </span>
          </div>
          <p class="text-[11px] text-slate-400 mt-0.5">
            Overcame &minus;{{ upset.projection_deficit.toFixed(1) }} pt projection
          </p>
        </div>
      </div>

      <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-sky-300 transition-colors shrink-0">
        <span>Lineups</span>
        <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
      </span>
    </header>

    <!-- Broadcast Scoreboard -->
    <div class="mt-3.5 grid grid-cols-2 gap-2.5">
      <!-- Underdog Winner -->
      <div class="rounded-xl bg-slate-950/85 border border-emerald-500/35 p-2.5 sm:p-3 flex flex-col justify-between gap-2">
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
            <div class="text-xs sm:text-sm font-bold text-white truncate" :title="upset.underdog_team_name">
              {{ upset.underdog_team_name }}
            </div>
            <div class="text-[10px] text-slate-400 truncate">{{ upset.underdog_manager_name }}</div>
          </div>
        </div>
        <div class="pt-2 border-t border-slate-800/80 flex items-baseline justify-between gap-1 font-mono tabular-nums">
          <span class="text-[10px] text-slate-500 whitespace-nowrap">Proj {{ upset.underdog_projected.toFixed(1) }}</span>
          <span class="text-base sm:text-lg font-black text-emerald-400 whitespace-nowrap">{{ upset.underdog_actual.toFixed(1) }}</span>
        </div>
      </div>

      <!-- Favorite Loser -->
      <div class="rounded-xl bg-slate-950/75 border border-slate-800 p-2.5 sm:p-3 flex flex-col justify-between gap-2">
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
            <div class="text-xs sm:text-sm font-bold text-slate-300 truncate" :title="upset.favorite_team_name">
              {{ upset.favorite_team_name }}
            </div>
            <div class="text-[10px] text-slate-500 truncate">{{ upset.favorite_manager_name }}</div>
          </div>
        </div>
        <div class="pt-2 border-t border-slate-800/80 flex items-baseline justify-between gap-1 font-mono tabular-nums">
          <span class="text-[10px] text-slate-500 whitespace-nowrap">Proj {{ upset.favorite_projected.toFixed(1) }}</span>
          <span class="text-base sm:text-lg font-black text-slate-400 whitespace-nowrap">{{ upset.favorite_actual.toFixed(1) }}</span>
        </div>
      </div>
    </div>

    <!-- Bottom Margin + Upset Hero -->
    <div class="mt-3 pt-2.5 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono tabular-nums">
      <div class="flex items-center gap-2 text-slate-300">
        <span class="text-emerald-400 font-bold">+{{ upset.actual_margin.toFixed(1) }} win</span>
        <span class="text-slate-700">·</span>
        <span class="text-sky-300 font-semibold">{{ upset.total_swing.toFixed(1) }} pt swing</span>
      </div>

      <div v-if="upset.top_hero_name" class="flex items-center gap-1.5 min-w-0 text-slate-300">
        <PlayerAvatar
          :src="upset.top_hero_headshot_url"
          :name="upset.top_hero_name"
          :position="upset.top_hero_position"
          size="xs"
        />
        <span class="truncate font-sans text-[11px] font-semibold">{{ upset.top_hero_name }}</span>
        <span v-if="upset.top_hero_points != null" class="text-emerald-400 font-bold shrink-0">
          {{ upset.top_hero_points.toFixed(1) }}
        </span>
      </div>
    </div>
  </article>
</template>
