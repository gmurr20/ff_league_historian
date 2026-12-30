<script setup lang="ts">
import type { HallOfFameBanner } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import { Trophy, Crown, Check } from 'lucide-vue-next';

const props = withDefaults(
  defineProps<{
    banners: HallOfFameBanner[];
    selectedSeason?: number | null;
    singleMode?: boolean;
  }>(),
  {
    selectedSeason: null,
    singleMode: false,
  }
);

const emit = defineEmits<{
  (e: 'selectSeason', seasonYear: number): void;
}>();

function formatPointsFor(pf: number | null | undefined): string {
  return (pf ?? 0).toLocaleString('en-US', {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  });
}

function formatRecord(banner: HallOfFameBanner): string {
  return banner.ties > 0
    ? `${banner.wins}-${banner.losses}-${banner.ties}`
    : `${banner.wins}-${banner.losses}`;
}
</script>

<template>
  <div class="relative">
    <!-- Stadium Arena Rafters Steel Truss (Ceiling structure) -->
    <div class="relative bg-gradient-to-r from-slate-900 via-[#0f1626] to-slate-900 rounded-2xl border border-slate-700/80 p-3 mb-2 shadow-lg">
      <div class="flex items-center justify-between gap-2">
        <div class="flex items-center gap-2.5 min-w-0">
          <div class="w-7 h-7 rounded-lg bg-amber-500/20 border border-amber-500/40 flex items-center justify-center text-amber-400 shrink-0">
            <Trophy class="w-3.5 h-3.5 fill-amber-400/30" />
          </div>
          <h3 class="text-xs sm:text-sm font-black font-mono tracking-wider uppercase text-white truncate">
            {{ props.singleMode && banners[0] ? `${banners[0].season_year} CHAMPIONSHIP BANNER` : 'STADIUM RAFTERS' }}
          </h3>
        </div>

        <span class="text-[10px] sm:text-[11px] font-mono font-bold text-amber-400 bg-amber-500/10 px-2 sm:px-2.5 py-1 rounded-md border border-amber-500/30 shrink-0 whitespace-nowrap">
          {{
            props.singleMode
              ? 'OFFICIAL BANNER'
              : `${banners.length} ${banners.length === 1 ? 'BANNER' : 'BANNERS'} HOISTED`
          }}
        </span>
      </div>

      <!-- Industrial Steel Truss Rivets across the rafter beam -->
      <div class="mt-2.5 pt-2 border-t border-slate-700/60 flex items-center justify-around opacity-40">
        <span v-for="i in 12" :key="i" class="w-1.5 h-1.5 rounded-full bg-slate-400 shadow-inner"></span>
      </div>
    </div>

    <!-- Suspension Cables & Banners Row (2-col grid on mobile for 2 banners so neither clips) -->
    <div
      class="pb-4 pt-1 select-none"
      :class="
        banners.length === 2
          ? 'grid grid-cols-2 gap-2.5 sm:flex sm:items-stretch sm:justify-center sm:gap-4'
          : banners.length <= 1
            ? 'flex items-stretch justify-center gap-4'
            : 'flex items-stretch gap-3 sm:gap-4 overflow-x-auto px-2 -mx-2 snap-x snap-mandatory scroll-smooth no-scrollbar justify-start sm:justify-center'
      "
    >
      <div
        v-for="banner in banners"
        :key="banner.season_year"
        @click="!props.singleMode && emit('selectSeason', banner.season_year)"
        class="group relative flex flex-col items-center transition-transform duration-200"
        :class="[
          props.singleMode
            ? 'w-[220px] sm:w-[235px] shrink-0 cursor-default'
            : banners.length === 2
              ? 'w-full sm:w-[195px] sm:shrink-0 cursor-pointer hover:-translate-y-1'
              : 'shrink-0 w-[168px] sm:w-[195px] snap-center cursor-pointer hover:-translate-y-1',
        ]"
      >
        <!-- Authentic Steel Suspension Cables connecting banner to ceiling rafters -->
        <div class="w-full flex justify-between px-6 mb-[-1px] z-10">
          <!-- Left Suspension Cable & Clip -->
          <div class="flex flex-col items-center">
            <span class="w-1.5 h-4 bg-gradient-to-b from-slate-400 to-slate-500 shadow-sm rounded-t-sm"></span>
            <span class="w-2.5 h-2.5 rounded-full bg-slate-300 border border-slate-600 shadow-inner"></span>
          </div>

          <!-- Right Suspension Cable & Clip -->
          <div class="flex flex-col items-center">
            <span class="w-1.5 h-4 bg-gradient-to-b from-slate-400 to-slate-500 shadow-sm rounded-t-sm"></span>
            <span class="w-2.5 h-2.5 rounded-full bg-slate-300 border border-slate-600 shadow-inner"></span>
          </div>
        </div>

        <!-- The Rafter Championship Banner (Authentic Fabric Pennant with Stitched Border) -->
        <div
          class="relative w-full flex-1 rounded-b-2xl pt-4 pb-6 px-3 flex flex-col items-center text-center overflow-hidden transition-all duration-300 banner-shadow"
          :class="[
            selectedSeason === banner.season_year
              ? 'bg-gradient-to-b from-amber-950 via-slate-900 to-slate-950 border-2 border-amber-400 shadow-[0_12px_28px_rgba(245,158,11,0.3)] ring-1 ring-amber-300/40'
              : 'bg-gradient-to-b from-[#0f1626] via-slate-900 to-slate-950 border-2 border-slate-700/80 hover:border-slate-500/80 shadow-md',
          ]"
        >
          <!-- Embroidered Inset Stitched Border (heavy athletic felt embroidery look) -->
          <div
            class="absolute inset-1.5 rounded-b-xl border border-dashed pointer-events-none transition-colors"
            :class="selectedSeason === banner.season_year ? 'border-amber-400/50' : 'border-slate-700/60'"
          ></div>

          <!-- Top Grommet Holes Graphic -->
          <div class="w-full flex justify-between px-3 mb-2 z-10">
            <span class="w-2 h-2 rounded-full bg-slate-800 border border-slate-600"></span>
            <span class="w-2 h-2 rounded-full bg-slate-800 border border-slate-600"></span>
          </div>

          <!-- Season Year in Bold Varsity Athletic Block Letters -->
          <div class="relative z-10 my-0.5">
            <span
              class="font-black font-mono text-xl sm:text-2xl tracking-tighter transition-colors"
              :class="selectedSeason === banner.season_year ? 'text-amber-400 drop-shadow-[0_2px_4px_rgba(0,0,0,0.8)]' : 'text-slate-200'"
            >
              {{ banner.season_year }}
            </span>
          </div>

          <!-- Varsity CHAMPIONS Ribbon / Header -->
          <div
            class="relative z-10 px-3 py-0.5 rounded text-[10px] font-black tracking-widest uppercase font-mono my-1 border transition-colors"
            :class="[
              selectedSeason === banner.season_year
                ? 'bg-amber-500 text-slate-950 border-amber-400'
                : 'bg-slate-800 text-amber-300 border-slate-700',
            ]"
          >
            CHAMPIONS
          </div>

          <!-- Centered Championship Crest & Franchise Logo -->
          <div class="relative z-10 my-2">
            <div
              class="w-14 h-14 rounded-2xl bg-gradient-to-b from-slate-800 to-slate-950 p-0.5 border shadow-inner flex items-center justify-center transition-colors"
              :class="selectedSeason === banner.season_year ? 'border-amber-400/80 shadow-[0_0_12px_rgba(245,158,11,0.25)]' : 'border-slate-700'"
            >
              <TeamAvatar
                :src="banner.logo_url || banner.avatar_url"
                :name="banner.team_name"
                size="md"
                rounded="lg"
                class="!w-full !h-full"
              />
            </div>
            <span
              class="absolute -bottom-1 -right-1 p-1 rounded-full shadow transition-colors"
              :class="selectedSeason === banner.season_year ? 'bg-amber-400 text-slate-950' : 'bg-slate-700 text-slate-300'"
            >
              <Crown class="w-3 h-3 fill-current" />
            </span>
          </div>

          <!-- Full Franchise Name (never clamped or truncated) -->
          <h4 class="relative z-10 font-black text-xs sm:text-sm text-white tracking-tight uppercase break-words leading-snug mt-1 w-full">
            {{ banner.team_name }}
          </h4>
          <p class="relative z-10 text-[11px] font-bold text-amber-300/90 truncate max-w-full mb-3">
            {{ banner.manager_name }}
          </p>

          <!-- Banner Bottom Stats (Record, Finals, Points For) -->
          <div class="relative z-10 w-full mt-auto pt-2.5 border-t border-slate-800/80 text-[10px] font-mono text-slate-400 flex flex-col gap-1 tabular-nums">
            <div class="flex items-center justify-between gap-1.5">
              <span class="tracking-wider shrink-0">RECORD</span>
              <span class="font-bold text-slate-200 whitespace-nowrap">{{ formatRecord(banner) }}</span>
            </div>
            <div class="flex items-center justify-between gap-1.5">
              <span class="tracking-wider shrink-0">FINALS</span>
              <span class="font-bold text-emerald-400 whitespace-nowrap">{{ banner.championship_score.toFixed(1) }} pts</span>
            </div>
            <div class="flex items-center justify-between gap-1.5">
              <span class="tracking-wider shrink-0">POINTS FOR</span>
              <span class="font-bold text-amber-400 whitespace-nowrap">{{ formatPointsFor(banner.points_for) }}</span>
            </div>
          </div>

          <!-- Bottom Banner Tail Detail: Gold Fringe / Hem Trim -->
          <div class="absolute bottom-0 inset-x-0 h-1.5 flex items-center justify-center gap-1 opacity-80">
            <span
              v-for="j in 8"
              :key="j"
              class="w-1.5 h-1.5 rounded-b-sm transition-colors"
              :class="selectedSeason === banner.season_year ? 'bg-amber-400' : 'bg-slate-700'"
            ></span>
          </div>

          <!-- Active Spotlight Selection Pill (hidden in single-year banner mode) -->
          <template v-if="!props.singleMode">
            <div
              v-if="selectedSeason === banner.season_year"
              class="relative z-10 mt-3 w-full py-1 rounded-md bg-amber-500/20 border border-amber-500/50 text-amber-300 text-[10px] font-mono font-bold flex items-center justify-center gap-1"
            >
              <Check class="w-3 h-3 stroke-[3]" />
              <span>SPOTLIGHTED</span>
            </div>
            <div
              v-else
              class="relative z-10 mt-3 w-full py-1 text-[10px] font-mono text-slate-400 group-hover:text-amber-300 transition-colors"
            >
              Open {{ banner.season_year }} Room ›
            </div>
          </template>
        </div>
      </div>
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
.banner-shadow {
  box-shadow:
    0 10px 15px -3px rgba(0, 0, 0, 0.4),
    0 4px 6px -2px rgba(0, 0, 0, 0.2);
}
</style>
