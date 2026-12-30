<script setup lang="ts">
import type { MostBountiesAccolade } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import AccoladeEmblem from '@/components/hall_of_fame/AccoladeEmblem.vue';
import { ChevronRight } from 'lucide-vue-next';

defineProps<{
  bounties: MostBountiesAccolade;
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
    class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-emerald-500/45 bg-[#0c111d] hover:bg-[#0f1626] p-4 sm:p-5 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500/50"
    @click="emit('select')"
    @keydown.enter="emit('select')"
    @keydown.space.prevent="emit('select')"
  >
    <div class="absolute top-0 inset-x-0 h-[2px] bg-emerald-500/75" />

    <div>
      <!-- Eyebrow + Bespoke Bounty Emblem -->
      <header class="flex items-center justify-between gap-2">
        <div class="flex items-center gap-2.5 min-w-0">
          <AccoladeEmblem kind="bounties" size="md" />
          <div class="min-w-0">
            <span class="text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-emerald-400 block truncate">
              MOST BOUNTIES
            </span>
            <span class="text-[11px] text-slate-400 block truncate">
              {{ seasonYear }} Weekly Bounty Leader
            </span>
          </div>
        </div>

        <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-emerald-300 transition-colors shrink-0">
          <span>Ledger</span>
          <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
        </span>
      </header>

      <!-- Winner + Oversized Bounty Count -->
      <div class="mt-4 flex items-center justify-between gap-3 pb-3.5 border-b border-slate-800/80">
        <div class="flex items-center gap-2.5 min-w-0">
          <TeamAvatar :src="bounties.logo_url" :name="bounties.team_name" size="md" rounded="lg" />
          <div class="min-w-0">
            <div class="text-sm sm:text-base font-extrabold text-white truncate" :title="bounties.team_name">
              {{ bounties.team_name }}
            </div>
            <div class="text-xs text-slate-400 truncate">{{ bounties.manager_name }}</div>
          </div>
        </div>

        <div class="text-right font-mono tabular-nums shrink-0">
          <div class="text-2xl sm:text-3xl font-black text-emerald-400 leading-none">
            {{ bounties.total_bounties }}
          </div>
          <div class="text-[9.5px] font-bold uppercase tracking-wider text-slate-500 mt-1">
            {{ bounties.total_bounties === 1 ? 'Bounty' : 'Bounties' }}
          </div>
        </div>
      </div>
    </div>

    <!-- Bottom Stat Strip -->
    <div class="mt-3 flex items-center justify-between gap-2 flex-wrap text-xs font-mono tabular-nums">
      <div class="flex items-center gap-3 text-[11px]">
        <span class="text-slate-300">
          <strong class="text-emerald-400">{{ bounties.high_score_bounties }}</strong> High
        </span>
        <span class="text-slate-700">|</span>
        <span class="text-slate-300">
          <strong class="text-amber-300">{{ bounties.high_score_loss_bounties }}</strong> High Loss
        </span>
      </div>
      <span class="text-xs font-black text-emerald-400">
        +${{ bounties.total_bounty_cash.toFixed(0) }}
      </span>
    </div>
  </article>
</template>
