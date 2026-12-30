<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue';
import { fetchHallOfFame } from '@/api/client';
import { useLeagueMeta } from '@/composables/useLeagueMeta';
import type {
  HallOfFameResponse,
  MostBountiesAccolade,
  MostPointsForAccolade,
  LeastActiveManagerAccolade,
  TacoAwardAccolade,
  BestLoserAccolade,
  SeasonLuckAccolade,
  WorstManagerWeekAccolade,
  BiggestUpsetAccolade,
  ChampionshipPendingTeam,
  TradeDetail,
} from '@/types/api';
import ChampionshipBanners from '@/components/hall_of_fame/ChampionshipBanners.vue';
import ChampionshipSpotlight from '@/components/hall_of_fame/ChampionshipSpotlight.vue';
import TrophyRoomAccolades from '@/components/hall_of_fame/TrophyRoomAccolades.vue';
import UpsetLineupsDrawer from '@/components/hall_of_fame/UpsetLineupsDrawer.vue';
import PlayerGameLogDrawer, {
  type PlayerLogDrawerPayload,
} from '@/components/hall_of_fame/PlayerGameLogDrawer.vue';
import TeamAccoladeDrawer from '@/components/hall_of_fame/TeamAccoladeDrawer.vue';
import TeamLuckDrawer from '@/components/hall_of_fame/TeamLuckDrawer.vue';
import TacoAwardDrawer from '@/components/hall_of_fame/TacoAwardDrawer.vue';
import WorstWeekLineupDrawer from '@/components/hall_of_fame/WorstWeekLineupDrawer.vue';
import TradeAutopsyDrawer from '@/components/trades/TradeAutopsyDrawer.vue';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import LoadingState from '@/components/ui/LoadingState.vue';
import EmptyState from '@/components/ui/EmptyState.vue';
import { RefreshCw, AlertCircle, CalendarClock, Trophy } from 'lucide-vue-next';

const { selectedSeason: globalSelectedSeason, setSelectedSeason } = useLeagueMeta();

const hallOfFameData = ref<HallOfFameResponse | null>(null);
const loading = ref(true);
const error = ref<string | null>(null);

// In-place drilldown drawer states
const upsetDrawerOpen = ref(false);
const activeUpset = ref<BiggestUpsetAccolade | null>(null);

const playerDrawerOpen = ref(false);
const activePlayerPayload = ref<PlayerLogDrawerPayload | null>(null);

const teamDrawerOpen = ref(false);
const teamDrawerMode = ref<'bounties' | 'points' | 'activity' | 'best_loser'>('bounties');
const activeBounties = ref<MostBountiesAccolade | null>(null);
const activePointsFor = ref<MostPointsForAccolade | null>(null);
const activeLeastActive = ref<LeastActiveManagerAccolade | null>(null);
const activeBestLoser = ref<BestLoserAccolade | null>(null);

const luckDrawerOpen = ref(false);
const activeLuckAccolade = ref<SeasonLuckAccolade | null>(null);
const activeLuckMode = ref<'luckiest' | 'unluckiest'>('luckiest');

const tradeDrawerOpen = ref(false);
const activeFleeceTrade = ref<TradeDetail | null>(null);

const tacoDrawerOpen = ref(false);
const activeTaco = ref<TacoAwardAccolade | null>(null);

const worstWeekDrawerOpen = ref(false);
const activeWorstWeek = ref<WorstManagerWeekAccolade | null>(null);

const isAllTime = computed(() => globalSelectedSeason.value === null);

const activeSeasonYear = computed<number | null>(() => {
  return globalSelectedSeason.value ?? hallOfFameData.value?.selected_season ?? null;
});

const latestEligibleSeason = computed<number | null>(() => {
  const seasons = hallOfFameData.value?.available_seasons ?? [];
  if (seasons.length === 0) return null;
  return Math.max(...seasons);
});

const isMidSeasonLocked = computed<boolean>(() => {
  if (isAllTime.value || !hallOfFameData.value) return false;
  return !hallOfFameData.value.featured_champion && !hallOfFameData.value.season_accolades;
});

const activeSeasonBanner = computed(() => {
  const champ = hallOfFameData.value?.featured_champion;
  if (!champ) return null;
  return hallOfFameData.value?.banners.find((b) => b.season_year === champ.season_year) ?? null;
});

async function loadHallOfFame(season: number | null): Promise<void> {
  loading.value = true;
  error.value = null;
  try {
    hallOfFameData.value = await fetchHallOfFame(season);
  } catch (err: unknown) {
    error.value = err instanceof Error ? err.message : 'Failed to load Trophy Room records.';
    console.error('Error fetching Trophy Room data:', err);
  } finally {
    loading.value = false;
  }
}

function handleBannerSelect(year: number): void {
  setSelectedSeason(year);
}

function openBountiesDrawer(bounties: MostBountiesAccolade): void {
  activeBounties.value = bounties;
  teamDrawerMode.value = 'bounties';
  teamDrawerOpen.value = true;
}

function openPointsDrawer(pointsFor: MostPointsForAccolade): void {
  activePointsFor.value = pointsFor;
  teamDrawerMode.value = 'points';
  teamDrawerOpen.value = true;
}

function openActivityDrawer(leastActive: LeastActiveManagerAccolade): void {
  activeLeastActive.value = leastActive;
  teamDrawerMode.value = 'activity';
  teamDrawerOpen.value = true;
}

function openBestLoserDrawer(loser: BestLoserAccolade): void {
  activeBestLoser.value = loser;
  teamDrawerMode.value = 'best_loser';
  teamDrawerOpen.value = true;
}

function openLuckDrawer(accolade: SeasonLuckAccolade, mode: 'luckiest' | 'unluckiest'): void {
  activeLuckAccolade.value = accolade;
  activeLuckMode.value = mode;
  luckDrawerOpen.value = true;
}

function openUpsetDrawer(upset: BiggestUpsetAccolade): void {
  activeUpset.value = upset;
  upsetDrawerOpen.value = true;
}

function openPlayerDrawer(payload: PlayerLogDrawerPayload): void {
  activePlayerPayload.value = payload;
  playerDrawerOpen.value = true;
}

function openTradeDrawer(trade: TradeDetail): void {
  activeFleeceTrade.value = trade;
  tradeDrawerOpen.value = true;
}

function openTacoDrawer(taco: TacoAwardAccolade): void {
  activeTaco.value = taco;
  tacoDrawerOpen.value = true;
}

function openWorstWeekDrawer(fumble: WorstManagerWeekAccolade): void {
  activeWorstWeek.value = fumble;
  worstWeekDrawerOpen.value = true;
}

function formatPendingRecord(team: ChampionshipPendingTeam): string {
  return team.ties > 0 ? `${team.wins}-${team.losses}-${team.ties}` : `${team.wins}-${team.losses}`;
}

function pendingWeeksLabel(weeks: number[], fallbackWeek: number): string {
  if (weeks && weeks.length > 1) {
    return `WEEKS ${weeks[0]}–${weeks[weeks.length - 1]}`;
  }
  return `WEEK ${fallbackWeek}`;
}

watch(globalSelectedSeason, (newSeason) => {
  loadHallOfFame(newSeason);
});

onMounted(() => {
  loadHallOfFame(globalSelectedSeason.value);
});
</script>

<template>
  <div class="space-y-6 pb-20 max-w-5xl mx-auto">
    <!-- Editorial Page Header (driven directly by global top-right season selector) -->
    <header class="border-b border-slate-800/80 pb-3.5">
      <div class="text-[10px] font-mono font-bold uppercase tracking-[0.18em] text-amber-400">
        {{ isAllTime ? 'ALL-TIME ARCHIVE' : `${globalSelectedSeason} SEASON` }}
      </div>
      <h1 class="text-xl sm:text-2xl font-black uppercase tracking-tight text-white leading-tight mt-0.5">
        {{ isAllTime ? 'The Rafters' : 'Trophy Room' }}
      </h1>
    </header>

    <!-- Initial Loading -->
    <div v-if="loading && !hallOfFameData" class="py-16">
      <LoadingState message="Opening the Trophy Room..." />
    </div>

    <!-- Error State -->
    <div
      v-else-if="error"
      class="rounded-2xl border border-rose-500/30 bg-[#0c111d] p-6 text-center space-y-3"
    >
      <AlertCircle class="w-6 h-6 text-rose-400 mx-auto" />
      <h3 class="text-base font-bold text-white">Couldn't Load Trophy Room</h3>
      <p class="text-xs text-slate-400 max-w-sm mx-auto">{{ error }}</p>
      <button
        type="button"
        class="min-h-[44px] px-4 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold inline-flex items-center gap-2 cursor-pointer"
        @click="loadHallOfFame(globalSelectedSeason)"
      >
        <RefreshCw class="w-3.5 h-3.5" />
        <span>Try Again</span>
      </button>
    </div>

    <!-- Main Content -->
    <div v-else-if="hallOfFameData" class="space-y-8 relative">
      <!-- Subtle Season Switch Loading Pill -->
      <div
        v-if="loading"
        class="fixed bottom-20 left-1/2 -translate-x-1/2 z-30 px-3.5 py-1.5 rounded-full bg-slate-900/95 border border-slate-700 text-slate-200 text-xs font-mono font-bold shadow-xl flex items-center gap-2"
      >
        <RefreshCw class="w-3.5 h-3.5 animate-spin text-amber-400" />
        <span>Loading {{ isAllTime ? 'All-Time Rafters' : `${globalSelectedSeason} Trophy Room` }}...</span>
      </div>

      <!-- VIEW A: ALL-TIME = THE RAFTERS (Championship Banners only) -->
      <template v-if="isAllTime">
        <section v-if="hallOfFameData.banners.length > 0" id="rafters" class="scroll-mt-20">
          <ChampionshipBanners
            :banners="hallOfFameData.banners"
            :selected-season="null"
            @select-season="handleBannerSelect"
          />
        </section>
        <EmptyState
          v-else
          title="No Championship Banners Yet"
          description="Championship banners will be hoisted into the rafters as seasons conclude."
        />
      </template>

      <!-- VIEW B: ACTIVE MID-SEASON YEAR (Before Championship Week -> Clean Notice) -->
      <template v-else-if="isMidSeasonLocked">
        <section class="rounded-2xl border border-slate-800 bg-[#0c111d] p-6 sm:p-8 text-center space-y-4">
          <div class="w-11 h-11 rounded-xl bg-slate-900 border border-slate-800 text-amber-400 flex items-center justify-center mx-auto">
            <CalendarClock class="w-5 h-5" />
          </div>
          <div class="space-y-1.5 max-w-md mx-auto">
            <div class="text-[10px] font-mono font-bold uppercase tracking-[0.18em] text-amber-400">
              {{ globalSelectedSeason }} SEASON IN PROGRESS
            </div>
            <h2 class="text-lg font-black text-white tracking-tight">
              Trophy Room Unlocks Championship Week
            </h2>
            <p class="text-xs text-slate-400 leading-relaxed">
              Seasonal honors, positional leaders, waiver awards, and full game-log receipts go live automatically once the championship round begins.
            </p>
          </div>
          <div class="flex flex-wrap items-center justify-center gap-2.5 pt-1">
            <button
              v-if="latestEligibleSeason != null"
              type="button"
              class="min-h-[44px] px-4 rounded-xl bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-bold transition-colors cursor-pointer"
              @click="setSelectedSeason(latestEligibleSeason)"
            >
              View {{ latestEligibleSeason }} Trophy Room
            </button>
            <button
              type="button"
              class="min-h-[44px] px-4 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-200 text-xs font-bold transition-colors cursor-pointer"
              @click="setSelectedSeason(null)"
            >
              View All-Time Rafters
            </button>
          </div>
        </section>
      </template>

      <!-- VIEW C: SPECIFIC YEAR (Completed OR Championship Week Live) -->
      <template v-else>
        <!-- Decided Season Championship Banner hoisted at top -->
        <section v-if="activeSeasonBanner" id="season-banner" class="scroll-mt-20">
          <ChampionshipBanners
            :banners="[activeSeasonBanner]"
            :selected-season="activeSeasonBanner.season_year"
            single-mode
          />
        </section>

        <!-- Champion Spotlight OR "Banner Pending" Championship Matchup Plaque -->
        <section id="champion-spotlight" class="scroll-mt-20">
          <ChampionshipSpotlight
            v-if="hallOfFameData.featured_champion"
            :champion="hallOfFameData.featured_champion"
          />
          <div
            v-else-if="hallOfFameData.championship_pending"
            class="relative rounded-2xl overflow-hidden border border-slate-800 bg-[#0c111d] p-4 sm:p-5 space-y-4"
          >
            <div class="absolute top-0 inset-x-0 h-[2px] bg-amber-400/80" />

            <!-- Header -->
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex items-center gap-2.5 min-w-0">
                <div class="w-9 h-9 rounded-xl bg-slate-900 border border-amber-500/40 flex items-center justify-center text-amber-400 shrink-0">
                  <Trophy class="w-4 h-4" />
                </div>
                <div class="min-w-0">
                  <div class="flex items-center gap-2 text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-amber-400">
                    <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse shrink-0" />
                    <span>
                      BANNER PENDING · {{ pendingWeeksLabel(hallOfFameData.championship_pending.weeks, hallOfFameData.championship_pending.week) }}
                    </span>
                  </div>
                  <h2 class="text-base sm:text-lg font-black text-white tracking-tight mt-0.5">
                    {{ hallOfFameData.championship_pending.season_year }} Championship Matchup
                  </h2>
                </div>
              </div>
              <span class="text-[10px] font-mono font-bold uppercase px-2.5 py-1 rounded bg-slate-900 border border-amber-500/30 text-amber-300 shrink-0">
                Banner Pending
              </span>
            </div>

            <!-- Two Finalists Head-to-Head -->
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div
                v-for="finalist in [hallOfFameData.championship_pending.team_a, hallOfFameData.championship_pending.team_b]"
                :key="finalist.team_id"
                class="rounded-xl bg-slate-950/80 border border-slate-800/90 p-3.5 flex items-center justify-between gap-3"
              >
                <div class="flex items-center gap-2.5 min-w-0">
                  <TeamAvatar
                    :src="finalist.logo_url"
                    :name="finalist.team_name"
                    size="md"
                    rounded="lg"
                    class="shrink-0"
                  />
                  <div class="min-w-0">
                    <div class="flex items-center gap-1.5 flex-wrap">
                      <span
                        v-if="finalist.playoff_seed != null"
                        class="text-[10px] font-mono font-bold text-amber-300 bg-amber-500/10 border border-amber-500/30 px-1.5 py-0.2 rounded shrink-0"
                      >
                        #{{ finalist.playoff_seed }} Seed
                      </span>
                      <span class="text-[10px] font-mono text-slate-400 shrink-0">
                        {{ formatPendingRecord(finalist) }}
                      </span>
                    </div>
                    <div class="text-sm sm:text-base font-extrabold text-white break-words leading-snug mt-0.5">
                      {{ finalist.team_name }}
                    </div>
                    <div class="text-xs text-slate-400 truncate">
                      {{ finalist.manager_name }}
                    </div>
                  </div>
                </div>

                <div
                  v-if="finalist.score > 0 || finalist.projected_score > 0"
                  class="text-right font-mono tabular-nums shrink-0"
                >
                  <div
                    v-if="finalist.score > 0"
                    class="text-xl sm:text-2xl font-black text-emerald-400 leading-none"
                  >
                    {{ finalist.score.toFixed(1) }}
                  </div>
                  <div
                    v-if="finalist.projected_score > 0"
                    class="text-[10px] text-slate-400 mt-1 whitespace-nowrap"
                  >
                    Proj {{ finalist.projected_score.toFixed(1) }}
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div
            v-else-if="hallOfFameData.season_accolades?.is_in_progress"
            class="relative rounded-2xl overflow-hidden border border-slate-800 bg-[#0c111d] p-4 sm:p-5 flex items-center justify-between gap-3"
          >
            <div class="absolute top-0 inset-x-0 h-[2px] bg-amber-400/80" />
            <div class="flex items-center gap-2.5 min-w-0">
              <div class="w-9 h-9 rounded-xl bg-slate-900 border border-amber-500/40 flex items-center justify-center text-amber-400 shrink-0">
                <Trophy class="w-4 h-4" />
              </div>
              <div class="min-w-0">
                <div class="flex items-center gap-2 text-[10px] font-mono font-bold uppercase tracking-[0.16em] text-amber-400">
                  <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse shrink-0" />
                  <span>BANNER PENDING · CHAMPIONSHIP WEEK</span>
                </div>
                <h2 class="text-sm sm:text-base font-black text-white mt-0.5">
                  {{ activeSeasonYear }} Championship Matchup
                </h2>
              </div>
            </div>
            <span class="text-[10px] font-mono font-bold uppercase px-2.5 py-1 rounded bg-slate-900 border border-amber-500/30 text-amber-300 shrink-0">
              Banner Pending
            </span>
          </div>
        </section>

        <!-- Yearly League Accolades -->
        <TrophyRoomAccolades
          v-if="hallOfFameData.season_accolades"
          :accolades="hallOfFameData.season_accolades"
          @open-bounties="openBountiesDrawer"
          @open-points="openPointsDrawer"
          @open-activity="openActivityDrawer"
          @open-best-loser="openBestLoserDrawer"
          @open-luck="openLuckDrawer"
          @open-taco="openTacoDrawer"
          @open-worst-week="openWorstWeekDrawer"
          @open-upset="openUpsetDrawer"
          @open-player="openPlayerDrawer"
          @open-trade="openTradeDrawer"
        />
      </template>
    </div>

    <!-- IN-PLACE DRILLDOWN DRAWERS -->
    <UpsetLineupsDrawer
      v-model="upsetDrawerOpen"
      :upset="activeUpset"
      :season-year="activeSeasonYear"
    />
    <PlayerGameLogDrawer
      v-model="playerDrawerOpen"
      :payload="activePlayerPayload"
      :season-year="activeSeasonYear"
    />
    <TeamAccoladeDrawer
      v-model="teamDrawerOpen"
      :mode="teamDrawerMode"
      :bounties="activeBounties"
      :points-for="activePointsFor"
      :least-active="activeLeastActive"
      :best-loser="activeBestLoser"
      :season-year="activeSeasonYear"
    />
    <TeamLuckDrawer
      v-model="luckDrawerOpen"
      :accolade="activeLuckAccolade"
      :initial-mode="activeLuckMode"
      :season-year="activeSeasonYear"
    />
    <TacoAwardDrawer
      v-model="tacoDrawerOpen"
      :taco="activeTaco"
      :season-year="activeSeasonYear"
    />
    <WorstWeekLineupDrawer
      v-model="worstWeekDrawerOpen"
      :fumble="activeWorstWeek"
      :season-year="activeSeasonYear"
    />
    <TradeAutopsyDrawer
      v-model="tradeDrawerOpen"
      :trade="activeFleeceTrade"
    />
  </div>
</template>
