<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import type {
  TacoAwardAccolade,
  TacoLeaderboardEntry,
  TacoIncidentReason,
} from '@/types/api';
import SwipeDrawer from '@/components/ui/SwipeDrawer.vue';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import { ChevronRight, ArrowLeft } from 'lucide-vue-next';

const props = defineProps<{
  modelValue: boolean;
  taco: TacoAwardAccolade | null;
  seasonYear?: number | null;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void;
}>();

type DrawerTab = 'league' | 'receipts';
const activeTab = ref<DrawerTab>('receipts');
const selectedEntry = ref<TacoLeaderboardEntry | null>(null);

watch(
  () => [props.modelValue, props.taco],
  ([open]) => {
    if (open && props.taco) {
      const winnerEntry =
        props.taco.leaderboard?.find((e) => e.team_id === props.taco?.team_id) ??
        props.taco.leaderboard?.[0] ??
        null;
      selectedEntry.value = winnerEntry;
      activeTab.value = 'receipts';
    }
  }
);

const leaderboard = computed(() => props.taco?.leaderboard ?? []);

const activeManager = computed(() => {
  if (selectedEntry.value) return selectedEntry.value;
  if (!props.taco) return null;
  return {
    rank: 1,
    manager_id: props.taco.manager_id,
    manager_name: props.taco.manager_name,
    team_id: props.taco.team_id,
    team_name: props.taco.team_name,
    logo_url: props.taco.logo_url,
    total_incidents: props.taco.total_incidents,
    weeks_affected: props.taco.weeks_affected,
    empty_slots: props.taco.empty_slots,
    out_ir_starts: props.taco.out_ir_starts,
    bye_inactive_starts: props.taco.bye_inactive_starts,
    losses_with_taco: props.taco.losses_with_taco,
    wins: props.taco.wins,
    losses: props.taco.losses,
    ties: props.taco.ties,
    final_standing: props.taco.final_standing,
    incidents: props.taco.incidents,
  };
});

function openManagerReceipts(entry: TacoLeaderboardEntry) {
  if (entry.total_incidents <= 0) return;
  selectedEntry.value = entry;
  activeTab.value = 'receipts';
}

function formatRecord(w: number, l: number, t: number): string {
  return t > 0 ? `${w}-${l}-${t}` : `${w}-${l}`;
}

function reasonPillClass(reason: TacoIncidentReason): string {
  switch (reason) {
    case 'EMPTY_SLOT':
      return 'bg-rose-500/20 text-rose-300 border-rose-500/40';
    case 'IR':
    case 'OUT':
    case 'SUSP':
      return 'bg-rose-500/15 text-rose-300 border-rose-500/35';
    case 'BYE':
    case 'INACTIVE':
    default:
      return 'bg-amber-500/15 text-amber-300 border-amber-500/35';
  }
}

function reasonShortTag(reason: TacoIncidentReason): string {
  switch (reason) {
    case 'EMPTY_SLOT':
      return 'EMPTY SLOT';
    case 'INACTIVE':
      return '0.0 PROJ · DNP';
    default:
      return reason;
  }
}

function shortResult(res: string | null): string {
  if (res === 'WIN') return 'W';
  if (res === 'LOSS') return 'L';
  if (res === 'TIE') return 'T';
  return '';
}

function resultClass(res: string | null): string {
  if (res === 'WIN') return 'text-emerald-400';
  if (res === 'LOSS') return 'text-rose-400';
  return 'text-slate-400';
}
</script>

<template>
  <SwipeDrawer
    :model-value="modelValue"
    max-height="max-h-[92dvh]"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <template #header>
      <div v-if="taco && activeManager" class="flex items-start gap-3 min-w-0 pr-1">
        <span
          class="w-9 h-9 rounded-full bg-slate-900 border border-amber-500/40 flex items-center justify-center text-lg shrink-0 mt-0.5 select-none"
          role="img"
          aria-label="Taco"
        >
          🌮
        </span>
        <div class="min-w-0">
          <div class="text-[10px] font-mono font-bold uppercase tracking-[0.14em] text-amber-400">
            THE TACO AWARD{{ seasonYear ? ` · ${seasonYear}` : '' }}
          </div>
          <h2 class="text-base font-black text-white tracking-tight leading-snug mt-0.5">
            {{ activeTab === 'league' ? 'League Unset Lineups' : activeManager.team_name }}
          </h2>
          <p class="text-xs text-slate-400 leading-snug mt-0.5">
            {{
              activeTab === 'league'
                ? 'Ranked from most unset starts to cleanest lineups'
                : `${activeManager.manager_name} · ${activeManager.total_incidents} unset ${activeManager.total_incidents === 1 ? 'start' : 'starts'}`
            }}
          </p>
        </div>
      </div>
    </template>

    <div v-if="taco && activeManager" class="space-y-4 pb-8">
      <!-- Top Tabs: League | Receipts (44px touch targets) -->
      <div class="grid grid-cols-2 gap-1 p-1 rounded-xl bg-slate-950 border border-slate-800">
        <button
          type="button"
          class="min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer"
          :class="activeTab === 'league' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-slate-200'"
          @click="activeTab = 'league'"
        >
          League ({{ leaderboard.length }})
        </button>
        <button
          type="button"
          class="min-h-[44px] rounded-lg text-xs font-mono font-bold transition-colors cursor-pointer truncate px-2"
          :class="activeTab === 'receipts' ? 'bg-slate-800 text-amber-300' : 'text-slate-400 hover:text-slate-200'"
          @click="activeTab = 'receipts'"
        >
          Receipts ({{ activeManager.incidents.length }})
        </button>
      </div>

      <!-- TAB 1: LEAGUE TACO STANDINGS -->
      <div v-if="activeTab === 'league'" class="space-y-3">
        <!-- Transparent Counting Formula Box -->
        <div class="rounded-xl bg-[#0c111d] border border-slate-800/90 px-3.5 py-2.5 text-[11px] text-slate-400 leading-relaxed">
          <span class="font-mono font-bold uppercase tracking-wider text-slate-300 text-[10px] block mb-0.5">
            How The Taco Award Is Counted
          </span>
          Counts <strong class="text-slate-200">Empty Starter Slots</strong> (in losses/ties) and starters left in lineups while pre-game <strong class="text-slate-200">OUT / IR / SUSP / BYE</strong> (0.0 proj &amp; 0.0 actual). Strategic empty slots in matchups you <strong class="text-slate-200">won</strong> (e.g. sitting a late/MNF starter after clinching to avoid negative points) and healthy 0-point duds are excluded.
        </div>

        <section class="rounded-xl border border-slate-800 bg-[#0c111d] overflow-hidden divide-y divide-slate-800/70">
          <component
            :is="entry.total_incidents > 0 ? 'button' : 'div'"
            v-for="entry in leaderboard"
            :key="entry.team_id"
            :type="entry.total_incidents > 0 ? 'button' : undefined"
            class="w-full min-h-[56px] px-3 sm:px-4 py-2.5 flex items-center gap-2.5 text-left transition-colors"
            :class="[
              entry.total_incidents > 0 ? 'hover:bg-slate-900/80 cursor-pointer' : 'opacity-70',
              entry.rank === 1 && entry.total_incidents > 0 ? 'bg-amber-950/15' : '',
            ]"
            @click="openManagerReceipts(entry)"
          >
            <span
              class="w-5 text-xs font-mono font-black tabular-nums shrink-0"
              :class="entry.rank === 1 && entry.total_incidents > 0 ? 'text-amber-300' : 'text-slate-500'"
            >
              #{{ entry.rank }}
            </span>

            <TeamAvatar
              :src="entry.logo_url"
              :name="entry.team_name"
              size="xs"
              rounded="lg"
              class="hidden sm:flex"
            />

            <div class="min-w-0 flex-1 space-y-0.5">
              <div class="flex items-center justify-between gap-2">
                <span class="text-xs sm:text-sm font-bold text-white truncate">
                  {{ entry.team_name }}
                </span>
                <span
                  class="text-xs font-mono font-black tabular-nums whitespace-nowrap shrink-0"
                  :class="entry.total_incidents > 0 ? 'text-amber-300' : 'text-emerald-400'"
                >
                  {{ entry.total_incidents > 0 ? `${entry.total_incidents} unset` : 'Clean' }}
                </span>
              </div>

              <div class="flex items-center justify-between gap-2 text-[10.5px] leading-snug">
                <span class="text-slate-400 truncate">
                  {{ entry.manager_name }}
                  <span class="font-mono text-slate-300 font-semibold">
                    · {{ formatRecord(entry.wins, entry.losses, entry.ties) }}
                  </span>
                </span>
                <div v-if="entry.total_incidents > 0" class="flex items-center gap-1.5 font-mono text-[10px] text-slate-400 shrink-0">
                  <span v-if="entry.empty_slots > 0" class="text-rose-300">{{ entry.empty_slots }} Empty</span>
                  <span v-if="entry.out_ir_starts > 0" class="text-rose-300">{{ entry.out_ir_starts }} OUT/IR</span>
                  <span v-if="entry.bye_inactive_starts > 0" class="text-amber-300">{{ entry.bye_inactive_starts }} BYE</span>
                </div>
              </div>
            </div>

            <ChevronRight v-if="entry.total_incidents > 0" class="w-4 h-4 text-slate-600 shrink-0" />
          </component>
        </section>
      </div>

      <!-- TAB 2: SELECTED MANAGER INCIDENT RECEIPTS -->
      <div v-else class="space-y-4">
        <div class="flex items-center justify-between gap-2 flex-wrap">
          <button
            type="button"
            class="min-h-[44px] px-3 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 text-xs font-mono font-semibold text-slate-300 inline-flex items-center gap-1.5 cursor-pointer"
            @click="activeTab = 'league'"
          >
            <ArrowLeft class="w-3.5 h-3.5" />
            <span>All {{ leaderboard.length }} Managers</span>
          </button>

          <span class="text-xs font-mono text-slate-400">
            Record: <strong class="text-slate-200">{{ formatRecord(activeManager.wins, activeManager.losses, activeManager.ties) }}</strong>
          </span>
        </div>

        <!-- 3-Stat Summary -->
        <section class="grid grid-cols-3 gap-2 font-mono tabular-nums text-center">
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-2.5">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Unset Starts</div>
            <div class="text-lg font-black text-amber-300 mt-0.5">{{ activeManager.total_incidents }}</div>
          </div>
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-2.5">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Weeks Hit</div>
            <div class="text-lg font-black text-white mt-0.5">{{ activeManager.weeks_affected }}</div>
          </div>
          <div class="rounded-xl bg-[#0c111d] border border-slate-800 p-2.5">
            <div class="text-[9.5px] font-sans uppercase font-semibold text-slate-500">Losses w/ Taco</div>
            <div class="text-lg font-black text-rose-400 mt-0.5">{{ activeManager.losses_with_taco }}</div>
          </div>
        </section>

        <!-- Chronological Incident Receipts -->
        <section
          v-if="activeManager.incidents.length > 0"
          class="rounded-xl border border-slate-800 bg-[#0c111d] overflow-hidden divide-y divide-slate-800/70"
        >
          <div
            v-for="(inc, idx) in activeManager.incidents"
            :key="`${inc.week}-${inc.slot_position}-${inc.player_id ?? idx}`"
            class="px-3.5 py-3 space-y-1.5"
          >
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-2 min-w-0">
                <span class="font-mono text-xs font-black text-slate-200 shrink-0">
                  W{{ inc.week }}
                  <span v-if="inc.is_playoff" class="ml-0.5 text-[9px] text-amber-300">PO</span>
                </span>
                <PlayerAvatar
                  v-if="inc.reason !== 'EMPTY_SLOT'"
                  :src="inc.headshot_url"
                  :name="inc.player_name"
                  :position="inc.default_position"
                  size="xs"
                />
                <span
                  v-else
                  class="w-6 h-6 rounded-full bg-rose-500/15 border border-rose-500/35 text-rose-300 text-[9px] font-mono font-black flex items-center justify-center shrink-0"
                >
                  {{ inc.slot_position.slice(0, 3) }}
                </span>
                <span class="text-xs sm:text-sm font-bold text-white truncate">
                  {{ inc.player_name }}
                </span>
              </div>

              <span
                class="px-1.5 py-0.5 rounded border text-[9.5px] font-mono font-bold uppercase whitespace-nowrap shrink-0"
                :class="reasonPillClass(inc.reason)"
              >
                {{ reasonShortTag(inc.reason) }}
              </span>
            </div>

            <div class="flex items-center justify-between gap-2 text-[11px] font-mono tabular-nums text-slate-400">
              <span class="font-sans truncate">
                <template v-if="inc.opponent_team_name">
                  vs {{ inc.opponent_team_name }}
                  <span v-if="inc.result" class="font-mono font-bold ml-1" :class="resultClass(inc.result)">
                    ({{ shortResult(inc.result) }})
                  </span>
                </template>
                <template v-else>
                  Slot: {{ inc.slot_position }}
                </template>
              </span>
              <span v-if="inc.opponent_score != null" class="shrink-0 whitespace-nowrap">
                {{ inc.team_score.toFixed(1) }}–{{ inc.opponent_score.toFixed(1) }}
              </span>
            </div>
          </div>
        </section>

        <!-- Formula footer -->
        <p class="text-[11px] text-slate-500 leading-relaxed px-0.5">
          Counts empty starter slots in losses/ties and pre-game OUT / IR / SUSP / BYE / 0.0-proj DNP starts. Strategic empty slots in clinched wins (e.g. sitting a late/MNF starter) and healthy 0-point duds are excluded.
        </p>
      </div>
    </div>
  </SwipeDrawer>
</template>
