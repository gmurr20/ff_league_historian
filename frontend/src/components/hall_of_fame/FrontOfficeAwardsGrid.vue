<script setup lang="ts">
import { computed } from 'vue';
import type {
  BestKeeperAccolade,
  BiggestFleeceAccolade,
  LeastActiveManagerAccolade,
  TacoAwardAccolade,
  BestLoserAccolade,
} from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import TacoAwardCard from '@/components/hall_of_fame/TacoAwardCard.vue';
import BestLoserCard from '@/components/hall_of_fame/BestLoserCard.vue';
import AccoladeEmblem from '@/components/hall_of_fame/AccoladeEmblem.vue';
import { gradeTileClass, positionBadgeClass } from '@/components/trades/tradeUi';
import { ChevronRight } from 'lucide-vue-next';

const props = defineProps<{
  bestKeeper: BestKeeperAccolade | null;
  biggestFleece: BiggestFleeceAccolade | null;
  leastActive: LeastActiveManagerAccolade | null;
  tacoAward: TacoAwardAccolade | null;
  bestLoser: BestLoserAccolade | null;
}>();

const emit = defineEmits<{
  (e: 'select-keeper', keeper: BestKeeperAccolade): void;
  (e: 'select-fleece', fleece: BiggestFleeceAccolade): void;
  (e: 'select-activity', leastActive: LeastActiveManagerAccolade): void;
  (e: 'select-taco', taco: TacoAwardAccolade): void;
  (e: 'select-best-loser', loser: BestLoserAccolade): void;
}>();

const visibleCount = computed(
  () =>
    [
      props.bestKeeper,
      props.biggestFleece,
      props.leastActive,
      props.tacoAward,
      props.bestLoser,
    ].filter(Boolean).length
);

function formatRecord(m: LeastActiveManagerAccolade): string {
  const ties = m.ties > 0 ? `-${m.ties}` : '';
  return `${m.wins}-${m.losses}${ties}`;
}
</script>

<template>
  <div v-if="visibleCount > 0" class="grid grid-cols-1 md:grid-cols-2 gap-3.5">
      <!-- 1. BEST KEEPER (Clickable -> PlayerGameLogDrawer) -->
      <article
        v-if="bestKeeper"
        role="button"
        tabindex="0"
        class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-amber-500/45 bg-[#0c111d] hover:bg-[#0f1626] p-4 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-500/50"
        @click="emit('select-keeper', bestKeeper)"
        @keydown.enter="emit('select-keeper', bestKeeper)"
        @keydown.space.prevent="emit('select-keeper', bestKeeper)"
      >
        <div>
          <header class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-2 min-w-0">
              <AccoladeEmblem kind="keeper" size="sm" />
              <span class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-amber-400 truncate">
                BEST KEEPER · RD {{ bestKeeper.kept_round }} (#{{ bestKeeper.kept_overall_pick }})
              </span>
            </div>
            <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-amber-300 transition-colors shrink-0">
              <span>Top 12</span>
              <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
            </span>
          </header>

          <div class="mt-3.5 flex items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
            <div class="flex items-center gap-2.5 min-w-0">
              <PlayerAvatar
                :src="bestKeeper.headshot_url"
                :name="bestKeeper.full_name"
                :position="bestKeeper.default_position"
                size="lg"
              />
              <div class="min-w-0">
                <div class="flex items-center gap-1.5">
                  <span class="text-sm sm:text-base font-extrabold text-white truncate">
                    {{ bestKeeper.full_name }}
                  </span>
                  <span
                    class="px-1.5 py-0.2 rounded border text-[9.5px] font-mono font-bold shrink-0"
                    :class="positionBadgeClass(bestKeeper.default_position)"
                  >
                    {{ bestKeeper.default_position }}
                  </span>
                </div>
                <div class="text-xs text-slate-400 truncate mt-0.5">
                  {{ bestKeeper.team_name }} · {{ bestKeeper.manager_name }}
                </div>
              </div>
            </div>

            <div class="text-right font-mono tabular-nums shrink-0">
              <div class="text-xl sm:text-2xl font-black text-amber-300 leading-none">
                {{ bestKeeper.starter_points.toFixed(1) }}
              </div>
              <div class="text-[9px] font-bold uppercase tracking-wider text-slate-500 mt-1">
                Starter Pts
              </div>
            </div>
          </div>
        </div>

        <div class="mt-3 flex items-center justify-between gap-2 text-[11px] font-mono tabular-nums text-slate-400">
          <span><strong class="text-white">{{ bestKeeper.total_points.toFixed(1) }}</strong> total pts</span>
          <span>
            <strong class="text-emerald-400">{{ bestKeeper.weeks_started }}</strong> starts ({{ bestKeeper.ppg.toFixed(1) }} PPG)
          </span>
        </div>
      </article>

      <!-- 2. BIGGEST FLEECE (Clickable -> In-place TradeAutopsyDrawer) -->
      <article
        v-if="biggestFleece"
        role="button"
        tabindex="0"
        class="group relative rounded-2xl overflow-hidden border border-slate-800/90 hover:border-rose-500/45 bg-[#0c111d] hover:bg-[#0f1626] p-4 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-rose-500/50"
        @click="emit('select-fleece', biggestFleece)"
        @keydown.enter="emit('select-fleece', biggestFleece)"
        @keydown.space.prevent="emit('select-fleece', biggestFleece)"
      >
        <div>
          <header class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-2 min-w-0">
              <AccoladeEmblem kind="fleece" size="sm" />
              <span class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-rose-400 truncate">
                BIGGEST FLEECE{{ biggestFleece.week ? ` · WK ${biggestFleece.week}` : '' }}
              </span>
              <span class="inline-flex items-center gap-1 font-mono font-black text-[10px] shrink-0">
                <span class="px-1.5 py-0.5 rounded" :class="gradeTileClass(biggestFleece.winner_grade)">
                  {{ biggestFleece.winner_grade }}
                </span>
                <span class="text-slate-600">vs</span>
                <span class="px-1.5 py-0.5 rounded" :class="gradeTileClass(biggestFleece.loser_grade)">
                  {{ biggestFleece.loser_grade }}
                </span>
              </span>
            </div>

            <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-rose-300 transition-colors shrink-0">
              <span>Trade</span>
              <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
            </span>
          </header>

          <!-- Winner vs Loser Side-by-Side -->
          <div class="mt-3.5 grid grid-cols-2 gap-2">
            <div class="rounded-xl bg-slate-950/85 border border-emerald-500/25 p-2.5 space-y-1.5">
              <div class="flex items-center justify-between gap-1 font-mono">
                <span class="text-[9px] font-bold uppercase text-emerald-400">Winner</span>
                <span class="text-[10px] font-bold text-emerald-300 tabular-nums">
                  {{ biggestFleece.winner_starter_points.toFixed(1) }} st
                </span>
              </div>
              <div class="text-xs font-bold text-white truncate">{{ biggestFleece.winner_team_name }}</div>
              <div class="space-y-0.5 pt-1 border-t border-slate-800/80">
                <div
                  v-for="asset in biggestFleece.winner_assets.slice(0, 3)"
                  :key="`w-${asset.player_id}-${asset.full_name}`"
                  class="flex items-center justify-between gap-1 text-[10.5px]"
                >
                  <span class="text-slate-200 truncate">{{ asset.full_name }}</span>
                  <span class="font-mono text-[10px] text-emerald-400 shrink-0 tabular-nums">
                    {{ asset.starter_points.toFixed(0) }}
                  </span>
                </div>
              </div>
            </div>

            <div class="rounded-xl bg-slate-950/75 border border-slate-800 p-2.5 space-y-1.5">
              <div class="flex items-center justify-between gap-1 font-mono">
                <span class="text-[9px] font-bold uppercase text-rose-400">Fleeced</span>
                <span class="text-[10px] font-bold text-slate-400 tabular-nums">
                  {{ biggestFleece.loser_starter_points.toFixed(1) }} st
                </span>
              </div>
              <div class="text-xs font-bold text-slate-300 truncate">{{ biggestFleece.loser_team_name }}</div>
              <div class="space-y-0.5 pt-1 border-t border-slate-800/80">
                <div
                  v-for="asset in biggestFleece.loser_assets.slice(0, 3)"
                  :key="`l-${asset.player_id}-${asset.full_name}`"
                  class="flex items-center justify-between gap-1 text-[10.5px]"
                >
                  <span class="text-slate-400 truncate">{{ asset.full_name }}</span>
                  <span class="font-mono text-[10px] text-slate-500 shrink-0 tabular-nums">
                    {{ asset.starter_points.toFixed(0) }}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="mt-3 pt-2.5 border-t border-slate-800/80 flex items-center justify-between gap-2 text-[11px] font-mono tabular-nums">
          <span class="text-rose-300 font-bold">
            +{{ biggestFleece.score_differential.toFixed(1) }} value gap
          </span>
          <span class="text-slate-400">{{ biggestFleece.verdict_label }}</span>
        </div>
      </article>

      <!-- 3. LEAST ACTIVE MANAGER (Clickable -> Full League Activity Drawer) -->
      <article
        v-if="leastActive"
        role="button"
        tabindex="0"
        class="group rounded-2xl border border-slate-800/90 hover:border-slate-600 bg-[#0c111d] hover:bg-[#0f1626] p-4 flex flex-col justify-between transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-400/50"
        :class="{ 'md:col-span-2': !tacoAward && !bestLoser && visibleCount % 2 === 1 }"
        @click="emit('select-activity', leastActive)"
        @keydown.enter="emit('select-activity', leastActive)"
        @keydown.space.prevent="emit('select-activity', leastActive)"
      >
        <div>
          <header class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-2.5 min-w-0">
              <AccoladeEmblem kind="least_active" size="md" />
              <span class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-slate-300 truncate">
                LEAST ACTIVE MANAGER
              </span>
            </div>
            <span class="inline-flex items-center gap-0.5 text-[11px] font-mono font-semibold text-slate-400 group-hover:text-white transition-colors shrink-0">
              <span>All {{ leastActive.leaderboard?.length || 12 }}</span>
              <ChevronRight class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform" />
            </span>
          </header>

          <div class="mt-3.5 flex items-center justify-between gap-3 pb-3 border-b border-slate-800/80">
            <div class="flex items-center gap-2.5 min-w-0">
              <TeamAvatar :src="leastActive.logo_url" :name="leastActive.team_name" size="md" rounded="lg" />
              <div class="min-w-0">
                <div class="text-sm sm:text-base font-bold text-white truncate">{{ leastActive.team_name }}</div>
                <div class="flex items-center gap-1.5 text-xs text-slate-400 truncate mt-0.5">
                  <span class="truncate">{{ leastActive.manager_name }}</span>
                  <span class="font-mono text-slate-200 font-bold shrink-0">· {{ formatRecord(leastActive) }}</span>
                  <span
                    v-if="leastActive.final_standing != null"
                    class="px-1.5 py-0.2 rounded bg-slate-900 border border-slate-800 font-mono text-[10px] text-slate-300 shrink-0"
                  >
                    #{{ leastActive.final_standing }}
                  </span>
                </div>
              </div>
            </div>
            <div class="text-right font-mono tabular-nums shrink-0">
              <div class="text-base font-black text-slate-100 leading-none">
                {{ leastActive.total_moves }} <span class="text-[10px] font-semibold text-slate-500">moves</span>
              </div>
              <div class="text-[10px] text-amber-300 font-bold mt-1">
                ${{ leastActive.faab_remaining }} / ${{ leastActive.faab_budget }} left
              </div>
            </div>
          </div>
        </div>

        <div class="mt-3 grid grid-cols-4 gap-2 text-center font-mono tabular-nums">
          <div class="rounded-lg bg-slate-950/75 border border-slate-800/80 py-1.5">
            <div class="text-[9px] font-sans uppercase text-slate-500">Record</div>
            <div class="text-xs font-black text-white mt-0.5">{{ formatRecord(leastActive) }}</div>
          </div>
          <div class="rounded-lg bg-slate-950/75 border border-slate-800/80 py-1.5">
            <div class="text-[9px] font-sans uppercase text-slate-500">Trades</div>
            <div class="text-xs font-black text-white mt-0.5">{{ leastActive.trades_count }}</div>
          </div>
          <div class="rounded-lg bg-slate-950/75 border border-slate-800/80 py-1.5">
            <div class="text-[9px] font-sans uppercase text-slate-500">Waivers</div>
            <div class="text-xs font-black text-white mt-0.5">{{ leastActive.waiver_pickups }}</div>
          </div>
          <div class="rounded-lg bg-slate-950/75 border border-slate-800/80 py-1.5">
            <div class="text-[9px] font-sans uppercase text-slate-500">FA Adds</div>
            <div class="text-xs font-black text-white mt-0.5">{{ leastActive.free_agent_pickups }}</div>
          </div>
        </div>
      </article>

      <!-- 4. THE TACO AWARD (Unset Lineups -> TacoAwardDrawer) -->
      <TacoAwardCard
        v-if="tacoAward"
        :taco="tacoAward"
        :span-full="!bestLoser && visibleCount % 2 === 1"
        @select="emit('select-taco', tacoAward)"
      />

      <!-- 5. BEST LOSER (Most High-Score Losses -> TeamAccoladeDrawer) -->
      <BestLoserCard
        v-if="bestLoser"
        :loser="bestLoser"
        :span-full="visibleCount % 2 === 1"
        @select="emit('select-best-loser', bestLoser)"
      />
  </div>
</template>
