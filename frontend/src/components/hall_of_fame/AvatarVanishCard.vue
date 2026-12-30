<script setup lang="ts">
import type { AvatarVanishAccolade } from '@/types/api';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import AangIcon from '@/components/hall_of_fame/AangIcon.vue';
import { positionBadgeClass } from '@/components/trades/tradeUi';
import { ChevronRight } from 'lucide-vue-next';

defineProps<{
  vanish: AvatarVanishAccolade;
}>();

const emit = defineEmits<{
  (e: 'select'): void;
}>();
</script>

<template>
  <article
    role="button"
    tabindex="0"
    class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-sky-400/50 bg-[#0c111d] hover:bg-[#0f1626] p-4 sm:p-5 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-400/50"
    @click="emit('select')"
    @keydown.enter="emit('select')"
    @keydown.space.prevent="emit('select')"
  >
    <div class="absolute top-0 inset-x-0 h-[2px] bg-gradient-to-r from-sky-400/80 via-rose-400/70 to-sky-400/80" />

    <div>
      <!-- Editorial Header with Custom Aang Medallion -->
      <header class="space-y-1.5">
        <div class="flex items-center justify-between gap-2">
          <div class="flex items-center gap-2.5 min-w-0">
            <AangIcon size="md" />
            <div class="min-w-0">
              <span class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-sky-300 block">
                AVATAR: THE LAST AIRBENDER
              </span>
              <span class="text-[10px] font-mono text-slate-500 block">
                Playoff No-Show of the Year
              </span>
            </div>
          </div>

          <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-sky-300 transition-colors shrink-0">
            <span>Top 12</span>
            <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
          </span>
        </div>

        <p class="text-[11px] text-slate-400 italic leading-snug">
          "When the world needed him most, he vanished."
        </p>
      </header>

      <!-- Player + Projection Shortfall Hero -->
      <div class="mt-4 flex items-center justify-between gap-3 pb-3.5 border-b border-slate-800/80">
        <div class="flex items-center gap-2.5 min-w-0">
          <PlayerAvatar
            :src="vanish.headshot_url"
            :name="vanish.full_name"
            :position="vanish.default_position"
            size="lg"
          />
          <div class="min-w-0">
            <div class="flex items-center gap-1.5">
              <span class="text-sm sm:text-base font-extrabold text-white truncate">
                {{ vanish.full_name }}
              </span>
              <span
                class="px-1.5 py-0.2 rounded border text-[9.5px] font-mono font-bold shrink-0"
                :class="positionBadgeClass(vanish.default_position)"
              >
                {{ vanish.default_position }}
              </span>
            </div>
            <div class="text-xs text-slate-400 truncate mt-0.5">
              {{ vanish.team_name }} · {{ vanish.manager_name }}
            </div>
            <div class="text-[10.5px] font-mono text-slate-500 mt-0.5">
              {{ vanish.playoff_round_label }} · Wk {{ vanish.week }}
            </div>
          </div>
        </div>

        <div class="text-right font-mono tabular-nums shrink-0">
          <div class="text-2xl sm:text-3xl font-black text-rose-400 leading-none">
            &minus;{{ vanish.points_shortfall.toFixed(1) }}
          </div>
          <div class="text-[9.5px] font-bold uppercase tracking-wider text-slate-500 mt-1">
            Under Proj
          </div>
        </div>
      </div>
    </div>

    <!-- Proj -> Actual + Loss Margin Footer -->
    <div class="mt-3 flex items-center justify-between gap-2 flex-wrap text-[11px] font-mono tabular-nums">
      <div class="flex items-center gap-2 text-slate-300">
        <span class="text-slate-400">Proj <strong class="text-slate-200">{{ vanish.projected_points.toFixed(1) }}</strong></span>
        <span class="text-slate-600">→</span>
        <span class="text-rose-400 font-black">{{ vanish.actual_points.toFixed(1) }} pts</span>
      </div>
      <span class="text-slate-400">
        Lost by <strong class="text-rose-300">{{ vanish.loss_margin.toFixed(1) }}</strong> vs {{ vanish.opponent_team_name }}
      </span>
    </div>
  </article>
</template>
