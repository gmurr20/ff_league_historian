<script setup lang="ts">
import type { LamarJacksonMvpAccolade } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import { Crown, Flame, Skull, Sparkles } from 'lucide-vue-next';

defineProps<{
  mvp: LamarJacksonMvpAccolade;
  seasonYear: number;
}>();
</script>

<template>
  <div
    class="relative rounded-2xl overflow-hidden border border-purple-500/40 bg-gradient-to-br from-purple-950/50 via-slate-900 to-slate-950 p-4 sm:p-5 shadow-lg flex flex-col justify-between"
  >
    <!-- Subtle top highlight stripe -->
    <div class="absolute top-0 inset-x-0 h-0.5 bg-gradient-to-r from-purple-500 via-amber-400 to-purple-500 opacity-80" />

    <!-- Header Row -->
    <div class="flex items-start justify-between gap-2.5">
      <div class="flex items-center gap-2.5 min-w-0">
        <!-- Iconic Lamar Jackson Medallion -->
        <div class="relative shrink-0">
          <div
            class="w-11 h-11 rounded-full overflow-hidden border-2 border-purple-400/70 bg-purple-950 shadow-[0_0_16px_rgba(168,85,247,0.35)] flex items-center justify-center"
          >
            <img
              src="https://a.espncdn.com/i/headshots/nfl/players/full/3916387.png"
              alt="Lamar Jackson MVP"
              class="w-full h-full object-cover object-top scale-110"
              loading="lazy"
            />
          </div>
          <span
            class="absolute -bottom-1 -right-1 w-5 h-5 rounded-full bg-amber-400 text-slate-950 flex items-center justify-center shadow border border-slate-900"
            title="Bounty King"
          >
            <Crown class="w-3 h-3 fill-slate-950" />
          </span>
        </div>

        <div class="min-w-0">
          <div class="flex items-center gap-1.5 flex-wrap">
            <span class="text-[10px] font-black font-mono uppercase tracking-widest text-purple-300">
              LAMAR JACKSON MVP
            </span>
          </div>
          <p class="text-[11px] text-slate-400 font-medium truncate">
            {{ seasonYear }} Bounty King · Most Weekly Bounties
          </p>
        </div>
      </div>

      <!-- Big Bounty Count Badge -->
      <div class="shrink-0 text-right bg-purple-950/70 border border-purple-400/40 rounded-xl px-2.5 py-1.5">
        <div class="text-lg sm:text-xl font-black font-mono tabular-nums text-amber-300 leading-none">
          {{ mvp.total_bounties }}
        </div>
        <div class="text-[9px] font-mono font-bold uppercase tracking-wider text-purple-300 mt-0.5">
          {{ mvp.total_bounties === 1 ? 'BOUNTY' : 'BOUNTIES' }}
        </div>
      </div>
    </div>

    <!-- Winner Identity Block -->
    <div class="mt-4 rounded-xl bg-slate-950/70 border border-slate-800/90 p-3 flex items-center justify-between gap-3">
      <div class="flex items-center gap-2.5 min-w-0">
        <TeamAvatar
          :src="mvp.logo_url"
          :name="mvp.team_name"
          size="md"
          rounded="lg"
          class="shrink-0 ring-1 ring-purple-400/40"
        />
        <div class="min-w-0">
          <div class="text-sm sm:text-base font-extrabold text-white truncate" :title="mvp.team_name">
            {{ mvp.team_name }}
          </div>
          <div class="text-xs text-purple-200/80 font-semibold truncate">
            {{ mvp.manager_name }}
          </div>
        </div>
      </div>

      <div class="shrink-0 text-right font-mono tabular-nums">
        <div class="text-sm sm:text-base font-black text-emerald-400">
          +${{ mvp.total_bounty_cash.toFixed(0) }}
        </div>
        <div class="text-[10px] text-slate-400">
          {{ mvp.points_for.toFixed(1) }} PF
        </div>
      </div>
    </div>

    <!-- Breakdown Chips -->
    <div class="mt-3 flex flex-wrap items-center gap-1.5 text-[10.5px] font-mono font-bold">
      <span class="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300">
        <Flame class="w-3 h-3 shrink-0" />
        <span>{{ mvp.high_score_bounties }} High {{ mvp.high_score_bounties === 1 ? 'Score' : 'Scores' }}</span>
      </span>

      <span class="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-amber-500/15 border border-amber-500/30 text-amber-300">
        <Skull class="w-3 h-3 shrink-0" />
        <span>{{ mvp.high_score_loss_bounties }} High-Score {{ mvp.high_score_loss_bounties === 1 ? 'Loss' : 'Losses' }}</span>
      </span>

      <span
        v-if="mvp.is_regular_season_points_leader"
        class="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-purple-500/20 border border-purple-400/40 text-purple-200"
      >
        <Sparkles class="w-3 h-3 shrink-0" />
        <span>#1 Scoring Crown</span>
      </span>
    </div>

    <!-- Bounty Receipts Strip -->
    <div v-if="mvp.bounty_receipts.length > 0" class="mt-3 pt-2.5 border-t border-slate-800/80">
      <div class="text-[9.5px] font-mono font-bold uppercase tracking-wider text-slate-400 mb-1.5">
        BOUNTY RECEIPTS
      </div>
      <div class="flex flex-wrap gap-1.5">
        <span
          v-for="r in mvp.bounty_receipts"
          :key="`${r.week}-${r.entry_type}`"
          class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-mono tabular-nums border"
          :class="
            r.entry_type === 'WEEKLY_HIGH_SCORE'
              ? 'bg-emerald-950/50 border-emerald-500/30 text-emerald-300'
              : 'bg-amber-950/50 border-amber-500/30 text-amber-300'
          "
        >
          <span class="font-bold">Wk {{ r.week }}</span>
          <span v-if="r.points > 0" class="opacity-85">· {{ r.points.toFixed(1) }}</span>
          <span class="text-[9px] uppercase opacity-75">
            {{ r.entry_type === 'WEEKLY_HIGH_SCORE' ? 'HI' : 'HSL' }}
          </span>
        </span>
      </div>
    </div>
  </div>
</template>
