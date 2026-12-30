<script setup lang="ts">
import { computed } from 'vue';
import type { TacoAwardAccolade, TacoIncident } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import { ChevronRight } from 'lucide-vue-next';

const props = defineProps<{
  taco: TacoAwardAccolade;
  spanFull?: boolean;
}>();

const emit = defineEmits<{
  (e: 'select'): void;
}>();

function formatRecord(t: TacoAwardAccolade): string {
  return t.ties > 0 ? `${t.wins}-${t.losses}-${t.ties}` : `${t.wins}-${t.losses}`;
}

const featuredIncident = computed<TacoIncident | null>(() => {
  const list = props.taco.incidents ?? [];
  if (!list.length) return null;
  // Prefer a playoff or loss empty-slot/OUT incident, otherwise latest incident
  return (
    list.find((i) => i.is_playoff && i.result === 'LOSS') ??
    list.find((i) => i.result === 'LOSS' && i.reason === 'EMPTY_SLOT') ??
    list.find((i) => i.result === 'LOSS') ??
    list[list.length - 1]
  );
});

const incidentPreview = computed<string>(() => {
  const inc = featuredIncident.value;
  if (!inc) return '';
  if (inc.reason === 'EMPTY_SLOT') {
    return `Wk ${inc.week} · ${inc.player_name}`;
  }
  return `Wk ${inc.week} · ${inc.player_name} (${inc.reason_label})`;
});
</script>

<template>
  <article
    role="button"
    tabindex="0"
    class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-amber-500/45 bg-[#0c111d] hover:bg-[#0f1626] p-4 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500/50"
    :class="spanFull ? 'md:col-span-2' : ''"
    @click="emit('select')"
    @keydown.enter="emit('select')"
    @keydown.space.prevent="emit('select')"
  >
    <div class="absolute top-0 inset-x-0 h-[2px] bg-amber-400/75" />

    <div>
      <!-- Header with subtle taco medallion -->
      <header class="flex items-center justify-between gap-2">
        <div class="flex items-center gap-2.5 min-w-0">
          <span
            class="w-9 h-9 rounded-full bg-slate-900 border border-amber-500/40 flex items-center justify-center text-lg shrink-0 select-none"
            role="img"
            aria-label="Taco"
          >
            🌮
          </span>
          <div class="min-w-0">
            <span class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-amber-400 block">
              THE TACO AWARD
            </span>
            <span class="text-[11px] text-slate-400 block">
              Unset slots &amp; inactive starts
            </span>
          </div>
        </div>

        <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-amber-300 transition-colors shrink-0">
          <span>Receipts</span>
          <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
        </span>
      </header>

      <!-- Winner Identity + Hero Unset Starts Count -->
      <div class="mt-3.5 flex items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
        <div class="flex items-center gap-2.5 min-w-0">
          <TeamAvatar :src="taco.logo_url" :name="taco.team_name" size="md" rounded="lg" />
          <div class="min-w-0">
            <div class="text-sm sm:text-base font-extrabold text-white truncate" :title="taco.team_name">
              {{ taco.team_name }}
            </div>
            <div class="flex items-center gap-1.5 text-xs text-slate-400 truncate mt-0.5">
              <span class="truncate">{{ taco.manager_name }}</span>
              <span class="font-mono text-slate-200 font-bold shrink-0">· {{ formatRecord(taco) }}</span>
              <span
                v-if="taco.final_standing != null"
                class="px-1.5 py-0.2 rounded bg-slate-900 border border-slate-800 font-mono text-[10px] text-slate-300 shrink-0"
              >
                #{{ taco.final_standing }}
              </span>
            </div>
          </div>
        </div>

        <div class="text-right font-mono tabular-nums shrink-0">
          <div class="text-2xl sm:text-3xl font-black text-amber-300 leading-none">
            {{ taco.total_incidents }}
          </div>
          <div class="text-[9px] font-bold uppercase tracking-wider text-slate-500 mt-1">
            {{ taco.total_incidents === 1 ? 'Unset Start' : 'Unset Starts' }}
          </div>
        </div>
      </div>
    </div>

    <!-- Compact Receipt Preview + Breakdown Footer -->
    <div class="mt-3 flex items-center justify-between gap-2 flex-wrap text-[11px] font-mono tabular-nums">
      <span v-if="incidentPreview" class="text-rose-300 font-semibold truncate max-w-full">
        {{ incidentPreview }}
      </span>
      <span class="text-slate-400 shrink-0">
        {{ taco.weeks_affected }} {{ taco.weeks_affected === 1 ? 'wk' : 'wks' }}
        <span v-if="taco.losses_with_taco > 0">
          · <strong class="text-rose-400">{{ taco.losses_with_taco }}</strong> {{ taco.losses_with_taco === 1 ? 'loss' : 'losses' }}
        </span>
      </span>
    </div>
  </article>
</template>
