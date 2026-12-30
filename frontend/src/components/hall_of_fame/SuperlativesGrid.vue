<script setup lang="ts">
import type {
  BestWaiverPickupAccolade,
  BestKeeperAccolade,
  BestBenchWarmerAccolade,
  BiggestFleeceAccolade,
  LeastActiveManagerAccolade,
} from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import { gradeTileClass, positionTextClass } from '@/components/trades/tradeUi';
import {
  Gem,
  KeyRound,
  Armchair,
  Siren,
  Moon,
  Sparkles,
  ArrowRight,
} from 'lucide-vue-next';

defineProps<{
  bestWaiver: BestWaiverPickupAccolade | null;
  bestKeeper: BestKeeperAccolade | null;
  bestBenchWarmer: BestBenchWarmerAccolade | null;
  biggestFleece: BiggestFleeceAccolade | null;
  leastActive: LeastActiveManagerAccolade | null;
}>();
</script>

<template>
  <div class="grid grid-cols-1 md:grid-cols-2 gap-3.5 sm:gap-4">
    <!-- 1. BEST WAIVER PICKUP -->
    <div
      v-if="bestWaiver"
      class="rounded-2xl border border-emerald-500/35 bg-gradient-to-br from-emerald-950/35 via-slate-900 to-slate-950 p-4 flex flex-col justify-between shadow-md"
    >
      <div>
        <div class="flex items-start justify-between gap-2">
          <div class="flex items-center gap-2 min-w-0">
            <div class="w-9 h-9 rounded-xl bg-emerald-500/15 border border-emerald-500/40 flex items-center justify-center text-emerald-400 shrink-0">
              <Gem class="w-4 h-4" />
            </div>
            <div class="min-w-0">
              <span class="text-[10px] font-black font-mono uppercase tracking-widest text-emerald-400 block">
                BEST WAIVER PICKUP
              </span>
              <p class="text-[11px] text-slate-400 truncate">
                Diamond in the Rough · Starter + Playoff Weight
              </p>
            </div>
          </div>

          <span class="shrink-0 text-[10px] font-mono font-bold px-2 py-0.5 rounded-md bg-emerald-500/15 border border-emerald-500/35 text-emerald-300">
            Wk {{ bestWaiver.acquisition_week }} ·
            {{ bestWaiver.acquisition_type === 'WAIVER' ? (bestWaiver.faab_spent > 0 ? `$${bestWaiver.faab_spent} FAAB` : 'Waiver') : 'Free Agent' }}
          </span>
        </div>

        <!-- Player + Manager -->
        <div class="mt-3.5 rounded-xl bg-slate-950/75 border border-slate-800/90 p-3 flex items-center justify-between gap-3">
          <div class="flex items-center gap-2.5 min-w-0">
            <PlayerAvatar
              :src="bestWaiver.headshot_url"
              :name="bestWaiver.full_name"
              :position="bestWaiver.default_position"
              size="lg"
            />
            <div class="min-w-0">
              <div class="flex items-center gap-1.5">
                <span class="text-sm sm:text-base font-extrabold text-white truncate">
                  {{ bestWaiver.full_name }}
                </span>
                <span class="text-[10px] font-mono font-bold shrink-0" :class="positionTextClass(bestWaiver.default_position)">
                  {{ bestWaiver.default_position }}
                </span>
              </div>
              <div class="text-[11px] text-slate-400 truncate">
                {{ bestWaiver.team_name }} · {{ bestWaiver.manager_name }}
              </div>
            </div>
          </div>

          <div class="shrink-0 text-right font-mono tabular-nums">
            <div class="text-lg font-black text-emerald-400 leading-none">
              {{ bestWaiver.weighted_score.toFixed(1) }}
            </div>
            <div class="text-[9px] text-slate-400 uppercase mt-0.5">WEIGHTED</div>
          </div>
        </div>
      </div>

      <!-- Stat Chips -->
      <div class="mt-3 pt-2.5 border-t border-slate-800/80 grid grid-cols-3 gap-2 text-center font-mono tabular-nums">
        <div class="rounded-lg bg-slate-950/60 border border-slate-800/80 py-1.5 px-2">
          <div class="text-[9px] text-slate-400 uppercase">STARTER PTS</div>
          <div class="text-xs font-black text-white mt-0.5">{{ bestWaiver.starter_points.toFixed(1) }}</div>
        </div>
        <div class="rounded-lg bg-slate-950/60 border border-slate-800/80 py-1.5 px-2">
          <div class="text-[9px] text-slate-400 uppercase">PLAYOFF +</div>
          <div class="text-xs font-black mt-0.5" :class="bestWaiver.playoff_bonus_points > 0 ? 'text-amber-300' : 'text-slate-500'">
            {{ bestWaiver.playoff_bonus_points > 0 ? `+${bestWaiver.playoff_bonus_points.toFixed(1)}` : '0.0' }}
          </div>
        </div>
        <div class="rounded-lg bg-slate-950/60 border border-slate-800/80 py-1.5 px-2">
          <div class="text-[9px] text-slate-400 uppercase">STARTS</div>
          <div class="text-xs font-black text-emerald-300 mt-0.5">{{ bestWaiver.weeks_started }} ({{ bestWaiver.ppg_started.toFixed(1) }})</div>
        </div>
      </div>
    </div>

    <!-- 2. BEST KEEPER -->
    <div
      v-if="bestKeeper"
      class="rounded-2xl border border-amber-500/35 bg-gradient-to-br from-amber-950/35 via-slate-900 to-slate-950 p-4 flex flex-col justify-between shadow-md"
    >
      <div>
        <div class="flex items-start justify-between gap-2">
          <div class="flex items-center gap-2 min-w-0">
            <div class="w-9 h-9 rounded-xl bg-amber-500/15 border border-amber-500/40 flex items-center justify-center text-amber-400 shrink-0">
              <KeyRound class="w-4 h-4" />
            </div>
            <div class="min-w-0">
              <span class="text-[10px] font-black font-mono uppercase tracking-widest text-amber-400 block">
                BEST KEEPER
              </span>
              <p class="text-[11px] text-slate-400 truncate">
                Franchise Cornerstone · Top Keeper Return
              </p>
            </div>
          </div>

          <span class="shrink-0 text-[10px] font-mono font-bold px-2 py-0.5 rounded-md bg-amber-500/15 border border-amber-500/35 text-amber-300">
            Kept Rd {{ bestKeeper.kept_round }} (#{{ bestKeeper.kept_overall_pick }})
          </span>
        </div>

        <div class="mt-3.5 rounded-xl bg-slate-950/75 border border-slate-800/90 p-3 flex items-center justify-between gap-3">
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
                <span class="text-[10px] font-mono font-bold shrink-0" :class="positionTextClass(bestKeeper.default_position)">
                  {{ bestKeeper.default_position }}
                </span>
              </div>
              <div class="text-[11px] text-slate-400 truncate">
                {{ bestKeeper.team_name }} · {{ bestKeeper.manager_name }}
              </div>
            </div>
          </div>

          <div class="shrink-0 text-right font-mono tabular-nums">
            <div class="text-lg font-black text-amber-300 leading-none">
              {{ bestKeeper.starter_points.toFixed(1) }}
            </div>
            <div class="text-[9px] text-slate-400 uppercase mt-0.5">STARTER PTS</div>
          </div>
        </div>
      </div>

      <div class="mt-3 pt-2.5 border-t border-slate-800/80 grid grid-cols-3 gap-2 text-center font-mono tabular-nums">
        <div class="rounded-lg bg-slate-950/60 border border-slate-800/80 py-1.5 px-2">
          <div class="text-[9px] text-slate-400 uppercase">TOTAL PTS</div>
          <div class="text-xs font-black text-white mt-0.5">{{ bestKeeper.total_points.toFixed(1) }}</div>
        </div>
        <div class="rounded-lg bg-slate-950/60 border border-slate-800/80 py-1.5 px-2">
          <div class="text-[9px] text-slate-400 uppercase">PLAYOFFS</div>
          <div class="text-xs font-black mt-0.5" :class="bestKeeper.playoff_starter_points > 0 ? 'text-amber-300' : 'text-slate-500'">
            {{ bestKeeper.playoff_starter_points.toFixed(1) }}
          </div>
        </div>
        <div class="rounded-lg bg-slate-950/60 border border-slate-800/80 py-1.5 px-2">
          <div class="text-[9px] text-slate-400 uppercase">STARTS</div>
          <div class="text-xs font-black text-emerald-300 mt-0.5">{{ bestKeeper.weeks_started }} ({{ bestKeeper.ppg.toFixed(1) }})</div>
        </div>
      </div>
    </div>

    <!-- 3. BIGGEST FLEECE -->
    <div
      v-if="biggestFleece"
      class="rounded-2xl border border-rose-500/35 bg-gradient-to-br from-rose-950/35 via-slate-900 to-slate-950 p-4 flex flex-col justify-between shadow-md"
    >
      <div>
        <div class="flex items-start justify-between gap-2">
          <div class="flex items-center gap-2 min-w-0">
            <div class="w-9 h-9 rounded-xl bg-rose-500/15 border border-rose-500/40 flex items-center justify-center text-rose-400 shrink-0">
              <Siren class="w-4 h-4" />
            </div>
            <div class="min-w-0">
              <span class="text-[10px] font-black font-mono uppercase tracking-widest text-rose-400 block">
                BIGGEST FLEECE
              </span>
              <p class="text-[11px] text-slate-400 truncate">
                Highway Robbery{{ biggestFleece.week ? ` · Week ${biggestFleece.week}` : '' }} · {{ biggestFleece.total_points_involved.toFixed(0) }} Total Pts
              </p>
            </div>
          </div>

          <div class="flex items-center gap-1 shrink-0 font-mono font-black text-xs">
            <span class="px-1.5 py-0.5 rounded" :class="gradeTileClass(biggestFleece.winner_grade)">
              {{ biggestFleece.winner_grade }}
            </span>
            <span class="text-slate-600 text-[10px]">vs</span>
            <span class="px-1.5 py-0.5 rounded" :class="gradeTileClass(biggestFleece.loser_grade)">
              {{ biggestFleece.loser_grade }}
            </span>
          </div>
        </div>

        <!-- Winner vs Victim Comparison -->
        <div class="mt-3.5 grid grid-cols-2 gap-2">
          <!-- Bandit / Winner -->
          <div class="rounded-xl bg-emerald-950/25 border border-emerald-500/30 p-2.5 space-y-1.5">
            <div class="flex items-center justify-between gap-1">
              <span class="text-[9px] font-mono font-black uppercase text-emerald-400">BANDIT</span>
              <span class="text-[10px] font-mono font-bold text-emerald-300 tabular-nums">
                {{ biggestFleece.winner_starter_points.toFixed(1) }} pts
              </span>
            </div>
            <div class="text-xs font-extrabold text-white truncate" :title="biggestFleece.winner_team_name">
              {{ biggestFleece.winner_team_name }}
            </div>
            <div class="space-y-1 pt-1 border-t border-emerald-500/15">
              <div
                v-for="asset in biggestFleece.winner_assets.slice(0, 3)"
                :key="asset.player_id"
                class="flex items-center justify-between gap-1 text-[10.5px]"
              >
                <span class="text-slate-200 truncate font-medium">{{ asset.full_name }}</span>
                <span class="font-mono text-[9.5px] text-emerald-400 shrink-0 tabular-nums">
                  {{ asset.starter_points.toFixed(0) }}
                </span>
              </div>
            </div>
          </div>

          <!-- Victim / Loser -->
          <div class="rounded-xl bg-rose-950/20 border border-rose-500/25 p-2.5 space-y-1.5">
            <div class="flex items-center justify-between gap-1">
              <span class="text-[9px] font-mono font-black uppercase text-rose-400">FLEECED</span>
              <span class="text-[10px] font-mono font-bold text-slate-400 tabular-nums">
                {{ biggestFleece.loser_starter_points.toFixed(1) }} pts
              </span>
            </div>
            <div class="text-xs font-bold text-slate-200 truncate" :title="biggestFleece.loser_team_name">
              {{ biggestFleece.loser_team_name }}
            </div>
            <div class="space-y-1 pt-1 border-t border-rose-500/15">
              <div
                v-for="asset in biggestFleece.loser_assets.slice(0, 3)"
                :key="asset.player_id"
                class="flex items-center justify-between gap-1 text-[10.5px]"
              >
                <span class="text-slate-400 truncate">{{ asset.full_name }}</span>
                <span class="font-mono text-[9.5px] text-slate-500 shrink-0 tabular-nums">
                  {{ asset.starter_points.toFixed(0) }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Footer Margin + Trades Link -->
      <div class="mt-3 pt-2.5 border-t border-slate-800/80 flex items-center justify-between gap-2 text-[10.5px] font-mono">
        <span class="text-rose-300 font-bold tabular-nums">
          +{{ biggestFleece.score_differential.toFixed(1) }} value gap
        </span>
        <router-link
          to="/trades"
          class="inline-flex items-center gap-1 text-slate-300 hover:text-white font-bold transition-colors py-1"
        >
          <span>Full Trade Autopsy</span>
          <ArrowRight class="w-3 h-3" />
        </router-link>
      </div>
    </div>

    <!-- 4. BEST BENCH WARMER -->
    <div
      v-if="bestBenchWarmer"
      class="rounded-2xl border border-indigo-500/35 bg-gradient-to-br from-indigo-950/35 via-slate-900 to-slate-950 p-4 flex flex-col justify-between shadow-md"
    >
      <div>
        <div class="flex items-start justify-between gap-2">
          <div class="flex items-center gap-2 min-w-0">
            <div class="w-9 h-9 rounded-xl bg-indigo-500/15 border border-indigo-500/40 flex items-center justify-center text-indigo-300 shrink-0">
              <Armchair class="w-4 h-4" />
            </div>
            <div class="min-w-0">
              <span class="text-[10px] font-black font-mono uppercase tracking-widest text-indigo-300 block">
                BEST BENCH WARMER
              </span>
              <p class="text-[11px] text-slate-400 truncate">
                Pine Rider of the Year · Most Bench Points
              </p>
            </div>
          </div>

          <span class="shrink-0 text-[10px] font-mono font-bold px-2 py-0.5 rounded-md bg-indigo-500/15 border border-indigo-500/35 text-indigo-300">
            {{ bestBenchWarmer.bench_weeks }} Bench Wks
          </span>
        </div>

        <div class="mt-3.5 rounded-xl bg-slate-950/75 border border-slate-800/90 p-3 flex items-center justify-between gap-3">
          <div class="flex items-center gap-2.5 min-w-0">
            <PlayerAvatar
              :src="bestBenchWarmer.headshot_url"
              :name="bestBenchWarmer.full_name"
              :position="bestBenchWarmer.default_position"
              size="lg"
            />
            <div class="min-w-0">
              <div class="flex items-center gap-1.5">
                <span class="text-sm sm:text-base font-extrabold text-white truncate">
                  {{ bestBenchWarmer.full_name }}
                </span>
                <span class="text-[10px] font-mono font-bold shrink-0" :class="positionTextClass(bestBenchWarmer.default_position)">
                  {{ bestBenchWarmer.default_position }}
                </span>
              </div>
              <div class="text-[11px] text-slate-400 truncate">
                Benched most by {{ bestBenchWarmer.primary_team_name }}
              </div>
            </div>
          </div>

          <div class="shrink-0 text-right font-mono tabular-nums">
            <div class="text-lg font-black text-indigo-300 leading-none">
              {{ bestBenchWarmer.bench_points.toFixed(1) }}
            </div>
            <div class="text-[9px] text-slate-400 uppercase mt-0.5">BENCH PTS</div>
          </div>
        </div>
      </div>

      <div class="mt-3 pt-2.5 border-t border-slate-800/80 flex items-center justify-between gap-2 text-[10.5px] font-mono tabular-nums">
        <span class="inline-flex items-center gap-1 text-amber-300 font-bold">
          <Sparkles class="w-3 h-3 shrink-0" />
          <span>Peak: Wk {{ bestBenchWarmer.best_bench_week }} ({{ bestBenchWarmer.best_bench_week_points.toFixed(1) }} pts)</span>
        </span>
        <span class="text-slate-400 shrink-0">
          Started: {{ bestBenchWarmer.starter_points.toFixed(1) }}
        </span>
      </div>
    </div>

    <!-- 5. LEAST ACTIVE MANAGER -->
    <div
      v-if="leastActive"
      class="rounded-2xl border border-orange-500/30 bg-gradient-to-br from-orange-950/25 via-slate-900 to-slate-950 p-4 flex flex-col justify-between shadow-md"
      :class="{ 'md:col-span-2': [bestWaiver, bestKeeper, biggestFleece, bestBenchWarmer].filter(Boolean).length % 2 === 0 }"
    >
      <div>
        <div class="flex items-start justify-between gap-2">
          <div class="flex items-center gap-2 min-w-0">
            <div class="w-9 h-9 rounded-xl bg-orange-500/15 border border-orange-500/35 flex items-center justify-center text-orange-300 shrink-0">
              <Moon class="w-4 h-4" />
            </div>
            <div class="min-w-0">
              <span class="text-[10px] font-black font-mono uppercase tracking-widest text-orange-300 block">
                LEAST ACTIVE MANAGER
              </span>
              <p class="text-[11px] text-slate-400 truncate">
                Set It &amp; Forget It · Asleep at the Wheel
              </p>
            </div>
          </div>

          <div class="shrink-0 text-right bg-orange-950/50 border border-orange-500/35 rounded-xl px-2.5 py-1">
            <div class="text-sm font-black font-mono tabular-nums text-orange-300 leading-none">
              {{ leastActive.activity_score.toFixed(1) }}
            </div>
            <div class="text-[8.5px] font-mono text-slate-400 uppercase mt-0.5">
              AVG {{ leastActive.league_avg_activity_score.toFixed(1) }}
            </div>
          </div>
        </div>

        <div class="mt-3.5 rounded-xl bg-slate-950/75 border border-slate-800/90 p-3 flex items-center justify-between gap-3">
          <div class="flex items-center gap-2.5 min-w-0">
            <TeamAvatar
              :src="leastActive.logo_url"
              :name="leastActive.team_name"
              size="md"
              rounded="lg"
              class="shrink-0"
            />
            <div class="min-w-0">
              <div class="text-sm sm:text-base font-extrabold text-white truncate">
                {{ leastActive.team_name }}
              </div>
              <div class="text-xs text-slate-400 truncate">
                {{ leastActive.manager_name }}
              </div>
            </div>
          </div>

          <div class="shrink-0 text-right font-mono tabular-nums">
            <div class="text-sm font-black text-amber-300">
              ${{ leastActive.faab_remaining }}
            </div>
            <div class="text-[9px] text-slate-400 uppercase">
              OF ${{ leastActive.faab_budget }} LEFT
            </div>
          </div>
        </div>
      </div>

      <!-- Transparent Activity Breakdown -->
      <div class="mt-3 pt-2.5 border-t border-slate-800/80 space-y-2">
        <div class="grid grid-cols-4 gap-1.5 text-center font-mono tabular-nums">
          <div class="rounded-lg bg-slate-950/60 border border-slate-800/80 py-1.5 px-1">
            <div class="text-[8.5px] text-slate-400 uppercase">TRADES</div>
            <div class="text-xs font-black text-white mt-0.5">{{ leastActive.trades_count }}</div>
          </div>
          <div class="rounded-lg bg-slate-950/60 border border-slate-800/80 py-1.5 px-1">
            <div class="text-[8.5px] text-slate-400 uppercase">WAIVERS</div>
            <div class="text-xs font-black text-white mt-0.5">{{ leastActive.waiver_pickups }}</div>
          </div>
          <div class="rounded-lg bg-slate-950/60 border border-slate-800/80 py-1.5 px-1">
            <div class="text-[8.5px] text-slate-400 uppercase">FA ADDS</div>
            <div class="text-xs font-black text-white mt-0.5">{{ leastActive.free_agent_pickups }}</div>
          </div>
          <div class="rounded-lg bg-slate-950/60 border border-slate-800/80 py-1.5 px-1">
            <div class="text-[8.5px] text-slate-400 uppercase">FAAB LEFT</div>
            <div class="text-xs font-black text-orange-300 mt-0.5">${{ leastActive.faab_remaining }}</div>
          </div>
        </div>
        <div class="text-[9.5px] font-mono text-slate-500 text-center">
          Activity Score = {{ leastActive.formula_note }}
        </div>
      </div>
    </div>
  </div>
</template>
