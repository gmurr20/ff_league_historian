<script setup lang="ts">
import { computed } from 'vue';
import type { BestLoserAccolade, BestLoserReceipt } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import AccoladeEmblem from '@/components/hall_of_fame/AccoladeEmblem.vue';
import { ChevronRight } from 'lucide-vue-next';

const props = defineProps<{
  loser: BestLoserAccolade;
  spanFull?: boolean;
}>();

const emit = defineEmits<{
  (e: 'select'): void;
}>();

function formatRecord(b: BestLoserAccolade): string {
  return b.ties > 0 ? `${b.wins}-${b.losses}-${b.ties}` : `${b.wins}-${b.losses}`;
}

const peakReceipt = computed<BestLoserReceipt | null>(() => {
  const list = props.loser.receipts ?? [];
  if (!list.length) return null;
  return [...list].sort((a, b) => b.points - a.points)[0];
});

const peakPreview = computed<string>(() => {
  const r = peakReceipt.value;
  if (!r) {
    return props.loser.highest_loss_week > 0
      ? `Wk ${props.loser.highest_loss_week} · ${props.loser.highest_loss_points.toFixed(1)} pts`
      : '';
  }
  if (r.opponent_points != null) {
    return `Wk ${r.week} · ${r.points.toFixed(1)} vs ${r.opponent_points.toFixed(1)}`;
  }
  return `Wk ${r.week} · ${r.points.toFixed(1)} pts`;
});
</script>

<template>
  <article
    role="button"
    tabindex="0"
    class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-slate-500 bg-[#0c111d] hover:bg-[#0f1626] p-4 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-400/50"
    :class="spanFull ? 'md:col-span-2' : ''"
    @click="emit('select')"
    @keydown.enter="emit('select')"
    @keydown.space.prevent="emit('select')"
  >
    <div class="absolute top-0 inset-x-0 h-[2px] bg-slate-400/70" />

    <div>
      <header class="flex items-center justify-between gap-2">
        <div class="flex items-center gap-2.5 min-w-0">
          <AccoladeEmblem kind="best_loser" size="md" />
          <span class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-slate-300 truncate">
            BEST LOSER · HIGH LOSSES
          </span>
        </div>

        <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-white transition-colors shrink-0">
          <span>Receipts</span>
          <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
        </span>
      </header>

      <div class="mt-3.5 flex items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
        <div class="flex items-center gap-2.5 min-w-0">
          <TeamAvatar :src="loser.logo_url" :name="loser.team_name" size="md" rounded="lg" class="shrink-0" />
          <div class="min-w-0">
            <div class="text-sm sm:text-base font-extrabold text-white truncate" :title="loser.team_name">
              {{ loser.team_name }}
            </div>
            <div class="flex items-center gap-1.5 text-xs text-slate-400 truncate mt-0.5">
              <span class="truncate">{{ loser.manager_name }}</span>
              <span class="font-mono text-slate-200 font-bold shrink-0">· {{ formatRecord(loser) }}</span>
              <span
                v-if="loser.final_standing != null"
                class="px-1.5 py-0.2 rounded bg-slate-900 border border-slate-800 font-mono text-[10px] text-slate-300 shrink-0"
              >
                #{{ loser.final_standing }}
              </span>
            </div>
          </div>
        </div>

        <div class="text-right font-mono tabular-nums shrink-0">
          <div class="text-2xl sm:text-3xl font-black text-sky-300 leading-none">
            {{ loser.high_loss_count }}
          </div>
          <div class="text-[9.5px] font-bold uppercase tracking-wider text-slate-500 mt-1 whitespace-nowrap">
            {{ loser.high_loss_count === 1 ? 'High Loss' : 'High Losses' }}
          </div>
        </div>
      </div>
    </div>

    <div class="mt-3 flex items-center justify-between gap-2 flex-wrap text-[11px] font-mono tabular-nums">
      <span v-if="peakPreview" class="text-slate-300 font-semibold truncate max-w-full">
        {{ peakPreview }}
      </span>
      <span class="text-slate-400 shrink-0 whitespace-nowrap">
        Avg <strong class="text-white">{{ loser.avg_loss_points.toFixed(1) }}</strong>
        <span v-if="loser.total_cash_won > 0" class="text-emerald-400 font-bold ml-1.5">
          +${{ loser.total_cash_won.toFixed(0) }}
        </span>
      </span>
    </div>
  </article>
</template>
