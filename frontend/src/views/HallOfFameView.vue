<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue';
import { fetchHallOfFame } from '@/api/client';
import { useLeagueMeta } from '@/composables/useLeagueMeta';
import type { HallOfFameResponse } from '@/types/api';
import ChampionshipBanners from '@/components/hall_of_fame/ChampionshipBanners.vue';
import ChampionshipSpotlight from '@/components/hall_of_fame/ChampionshipSpotlight.vue';
import TrophyRoomAccolades from '@/components/hall_of_fame/TrophyRoomAccolades.vue';
import LoadingState from '@/components/ui/LoadingState.vue';
import EmptyState from '@/components/ui/EmptyState.vue';
import { Trophy, Crown, RefreshCw, AlertCircle, Medal, Sparkles, Flame } from 'lucide-vue-next';

const { selectedSeason: globalSelectedSeason } = useLeagueMeta();

const hallOfFameData = ref<HallOfFameResponse | null>(null);
const loading = ref<boolean>(true);
const error = ref<string | null>(null);
const selectedSeasonYear = ref<number | null>(null);

const bannerYears = computed<Set<number>>(() => {
  return new Set((hallOfFameData.value?.banners ?? []).map((b) => b.season_year));
});

const quickJumpLinks = computed(() => {
  const links: Array<{ id: string; label: string }> = [];
  if (hallOfFameData.value?.banners.length) {
    links.push({ id: 'rafters', label: 'Rafters' });
  }
  if (hallOfFameData.value?.featured_champion) {
    links.push({ id: 'champion-spotlight', label: 'Champion' });
  }
  const acc = hallOfFameData.value?.season_accolades;
  if (acc) {
    if (acc.lamar_jackson_mvp || acc.biggest_upset) {
      links.push({ id: 'marquee-awards', label: 'MVP & Upset' });
    }
    if (acc.positional_mvps.length > 0) {
      links.push({ id: 'all-league', label: 'All-Pro' });
    }
    if (
      acc.best_waiver_pickup ||
      acc.best_keeper ||
      acc.biggest_fleece ||
      acc.best_bench_warmer ||
      acc.least_active_manager
    ) {
      links.push({ id: 'superlatives', label: 'Superlatives' });
    }
    if (acc.worst_manager_week) {
      links.push({ id: 'worst-week', label: 'Lineup Fumble' });
    }
  }
  return links;
});

async function loadHallOfFame(season?: number | null): Promise<void> {
  loading.value = true;
  error.value = null;
  try {
    const res = await fetchHallOfFame(season);
    hallOfFameData.value = res;
    selectedSeasonYear.value = res.selected_season;
  } catch (err: unknown) {
    if (err instanceof Error) {
      error.value = err.message;
    } else {
      error.value = 'Failed to load Trophy Room records.';
    }
    console.error('Error fetching Trophy Room data:', err);
  } finally {
    loading.value = false;
  }
}

function handleSelectSeason(seasonYear: number): void {
  if (selectedSeasonYear.value === seasonYear) return;
  loadHallOfFame(seasonYear);
}

function scrollToSection(sectionId: string): void {
  const el = document.getElementById(sectionId);
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
}

watch(globalSelectedSeason, (newYear) => {
  if (newYear != null && newYear !== selectedSeasonYear.value) {
    loadHallOfFame(newYear);
  }
});

onMounted(() => {
  loadHallOfFame(globalSelectedSeason.value ?? undefined);
});
</script>

<template>
  <div class="min-h-screen pb-24 pt-3 px-3 sm:px-6 max-w-5xl mx-auto space-y-6">
    <!-- Header Section -->
    <header class="flex flex-col gap-3 border-b border-slate-800/80 pb-4">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div class="min-w-0">
          <div class="flex items-center gap-2">
            <div
              class="w-8 h-8 rounded-xl bg-amber-500/20 border border-amber-500/40 flex items-center justify-center text-amber-400 shadow-[0_0_15px_rgba(245,158,11,0.2)] shrink-0"
            >
              <Trophy class="w-4 h-4 fill-amber-400/40" />
            </div>
            <h1 class="text-xl sm:text-2xl font-black text-white tracking-tight">
              Trophy Room
            </h1>
            <span
              class="text-[10px] font-mono font-bold text-amber-400 bg-amber-500/15 px-2 py-0.5 rounded-full border border-amber-500/30 uppercase shrink-0"
            >
              Awards &amp; Legends
            </span>
          </div>
          <p class="text-xs text-slate-400 mt-1 font-medium">
            Championship Banners, Title Spotlight &amp; Yearly League Accolades
          </p>
        </div>

        <!-- Season Selector Pills -->
        <div
          v-if="hallOfFameData && hallOfFameData.available_seasons.length > 0"
          class="flex items-center gap-1.5 overflow-x-auto py-1 no-scrollbar shrink-0"
        >
          <button
            v-for="year in hallOfFameData.available_seasons"
            :key="year"
            type="button"
            @click="handleSelectSeason(year)"
            class="min-h-[36px] px-3 py-1.5 rounded-xl text-xs font-mono font-bold transition-all shrink-0 flex items-center gap-1.5 border cursor-pointer"
            :class="[
              selectedSeasonYear === year
                ? 'bg-amber-500 text-slate-950 border-amber-400 shadow-sm'
                : 'bg-slate-900 text-slate-400 hover:text-white border-slate-800 hover:border-slate-700',
            ]"
          >
            <Crown v-if="bannerYears.has(year)" class="w-3 h-3 fill-current" />
            <span
              v-else
              class="w-2 h-2 rounded-full"
              :class="selectedSeasonYear === year ? 'bg-slate-950' : 'bg-emerald-400 animate-pulse'"
            />
            <span>
              {{ year }}
              {{
                year === hallOfFameData.reigning_champion_year
                  ? 'Reigning'
                  : bannerYears.has(year)
                    ? ''
                    : 'Live'
              }}
            </span>
          </button>
        </div>
      </div>

      <!-- Mobile-Friendly Quick-Jump Section Strip -->
      <div
        v-if="hallOfFameData && quickJumpLinks.length > 1"
        class="flex items-center gap-1.5 overflow-x-auto no-scrollbar pt-0.5"
      >
        <button
          v-for="link in quickJumpLinks"
          :key="link.id"
          type="button"
          @click="scrollToSection(link.id)"
          class="px-2.5 py-1.5 rounded-lg bg-slate-900/90 hover:bg-slate-800 border border-slate-800 text-[11px] font-mono font-bold text-slate-300 hover:text-amber-300 transition-colors shrink-0 cursor-pointer"
        >
          {{ link.label }}
        </button>
      </div>
    </header>

    <!-- Loading State -->
    <div v-if="loading && !hallOfFameData" class="py-16">
      <LoadingState message="Opening the Trophy Room..." />
    </div>

    <!-- Error State -->
    <div
      v-else-if="error"
      class="bg-rose-950/30 border border-rose-500/30 rounded-2xl p-6 text-center space-y-3"
    >
      <div class="w-12 h-12 rounded-full bg-rose-500/20 text-rose-400 flex items-center justify-center mx-auto">
        <AlertCircle class="w-6 h-6" />
      </div>
      <h3 class="text-base font-bold text-white">Failed to Load Trophy Room</h3>
      <p class="text-xs text-slate-400 max-w-sm mx-auto">{{ error }}</p>
      <button
        type="button"
        @click="loadHallOfFame(selectedSeasonYear)"
        class="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white text-xs font-bold transition-colors inline-flex items-center gap-2"
      >
        <RefreshCw class="w-3.5 h-3.5" />
        <span>Try Again</span>
      </button>
    </div>

    <!-- Content View -->
    <div v-else-if="hallOfFameData" class="space-y-8 relative">
      <!-- Subtle Season Switch Loading Pill -->
      <div
        v-if="loading"
        class="fixed bottom-20 left-1/2 -translate-x-1/2 z-30 px-3.5 py-1.5 rounded-full bg-slate-900/95 border border-amber-500/40 text-amber-300 text-xs font-mono font-bold shadow-xl flex items-center gap-2"
      >
        <RefreshCw class="w-3.5 h-3.5 animate-spin" />
        <span>Loading {{ selectedSeasonYear ?? '' }} Trophy Room...</span>
      </div>

      <!-- 1. Stadium Championship Banners Section -->
      <section v-if="hallOfFameData.banners.length > 0" id="rafters" class="scroll-mt-20">
        <ChampionshipBanners
          :banners="hallOfFameData.banners"
          :selected-season="hallOfFameData.selected_season"
          @select-season="handleSelectSeason"
        />
      </section>

      <!-- 2. Championship Showcase Spotlight (or In-Progress Banner) -->
      <section id="champion-spotlight" class="scroll-mt-20">
        <ChampionshipSpotlight
          v-if="hallOfFameData.featured_champion"
          :champion="hallOfFameData.featured_champion"
        />
        <div
          v-else-if="hallOfFameData.season_accolades?.is_in_progress"
          class="rounded-2xl border border-emerald-500/30 bg-gradient-to-r from-emerald-950/35 via-slate-900 to-slate-950 p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
        >
          <div class="flex items-center gap-3 min-w-0">
            <div class="w-10 h-10 rounded-xl bg-emerald-500/15 border border-emerald-500/40 flex items-center justify-center text-emerald-400 shrink-0">
              <Flame class="w-5 h-5" />
            </div>
            <div class="min-w-0">
              <div class="flex items-center gap-2">
                <span class="text-[10px] font-mono font-black uppercase tracking-widest text-emerald-400">
                  {{ hallOfFameData.selected_season }} TITLE RACE LIVE
                </span>
              </div>
              <h2 class="text-sm sm:text-base font-black text-white mt-0.5">
                No Champion Crowned Yet — Tracking Live {{ hallOfFameData.selected_season }} Accolades Below
              </h2>
            </div>
          </div>
          <span class="inline-flex items-center gap-1.5 text-[10px] font-mono font-bold text-amber-300 bg-amber-500/10 px-2.5 py-1 rounded-full border border-amber-500/30 self-start sm:self-auto shrink-0">
            <Sparkles class="w-3 h-3" />
            <span>BANNER PENDING</span>
          </span>
        </div>
        <EmptyState
          v-else
          title="No Champion Crowned Yet"
          description="Championship banners will be hoisted once the playoffs conclude and the final game is played."
        />
      </section>

      <!-- 3. Yearly League Accolades & Superlatives Trophy Case -->
      <TrophyRoomAccolades
        v-if="hallOfFameData.season_accolades"
        :accolades="hallOfFameData.season_accolades"
      />
      <section v-else class="rounded-2xl border border-slate-800 bg-slate-900/50 p-6 text-center space-y-2">
        <Medal class="w-7 h-7 text-slate-500 mx-auto" />
        <h3 class="text-sm font-bold text-slate-200">No Accolades Logged for This Season</h3>
        <p class="text-xs text-slate-400">
          Select another season above to browse yearly awards and superlatives.
        </p>
      </section>
    </div>
  </div>
</template>

<style scoped>
.no-scrollbar::-webkit-scrollbar {
  display: none;
}
.no-scrollbar {
  -ms-overflow-style: none;
  scrollbar-width: none;
}
</style>
