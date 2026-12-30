<script setup lang="ts">
import type { TradePlayerAsset } from '@/types/api';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import { Ticket, Sparkles, Repeat2, AlertTriangle } from 'lucide-vue-next';
import {
  positionBadgeClass,
  rosRankPillClass,
  rosRankTextClass,
  rosRankLabel,
} from '@/components/trades/tradeUi';

defineProps<{
  asset: TradePlayerAsset;
  isPending: boolean;
}>();

function pickHeader(asset: TradePlayerAsset): string {
  const parts: string[] = [];
  if (asset.pick_season) parts.push(String(asset.pick_season));
  if (asset.pick_round != null) parts.push(`Round ${asset.pick_round}`);
  const base = parts.length ? parts.join(' ') : asset.full_name;
  return asset.pick_number ? `${base} (#${asset.pick_number})` : base;
}

function pickStateBadge(state: TradePlayerAsset['pick_state']): { label: string; cls: string } {
  switch (state) {
    case 'RESOLVED':
      return { label: 'Resolved', cls: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35' };
    case 'DRAFTED_PENDING':
      return { label: 'Drafted · Pending', cls: 'bg-sky-500/15 text-sky-300 border-sky-500/35' };
    default:
      return { label: 'Future Pick', cls: 'bg-violet-500/15 text-violet-300 border-violet-500/35' };
  }
}

function displayRosRank(asset: TradePlayerAsset): string {
  return asset.ros_rank_label || rosRankLabel(asset.default_position, asset.ros_positional_rank) || '—';
}
</script>

<template>
  <div class="rounded-xl p-3 bg-slate-950/60 border border-slate-800/90 space-y-2.5">
    <!-- DRAFT PICK ASSET -->
    <template v-if="asset.asset_type === 'PICK'">
      <div class="flex items-start justify-between gap-2">
        <div class="flex items-center gap-2.5 min-w-0">
          <div class="w-9 h-9 rounded-lg bg-violet-500/15 border border-violet-500/35 text-violet-300 flex items-center justify-center shrink-0">
            <Ticket class="w-4 h-4" />
          </div>
          <div class="min-w-0">
            <div class="text-xs font-bold text-violet-200 truncate">
              {{ pickHeader(asset) }}
            </div>
            <div class="flex items-center gap-1.5 mt-0.5 flex-wrap text-[10px] font-mono">
              <span
                class="px-1.5 py-0.5 rounded border font-semibold"
                :class="pickStateBadge(asset.pick_state).cls"
              >
                {{ pickStateBadge(asset.pick_state).label }}
              </span>
              <span v-if="asset.original_manager_name" class="text-slate-400">
                Orig: {{ asset.original_manager_name }}
              </span>
            </div>
          </div>
        </div>

        <div class="text-right font-mono shrink-0">
          <div class="text-xs font-bold text-violet-300 tabular-nums">
            {{ asset.trade_score.toFixed(1) }} val
          </div>
          <div v-if="asset.pick_state !== 'RESOLVED' && asset.pick_round_value > 0" class="text-[10px] text-slate-500 tabular-nums">
            Full rd: {{ asset.pick_round_value.toFixed(0) }}
          </div>
        </div>
      </div>

      <!-- Drafted Player Resolution Strip -->
      <div
        v-if="asset.drafted_player_name"
        class="rounded-lg p-2.5 bg-slate-900/90 border border-violet-500/25 flex items-center justify-between gap-2"
      >
        <div class="flex items-center gap-2 min-w-0">
          <PlayerAvatar
            :src="asset.drafted_player_headshot_url"
            :name="asset.drafted_player_name"
            :position="asset.drafted_player_position"
            size="sm"
          />
          <div class="min-w-0">
            <div class="text-xs font-bold text-slate-100 truncate">
              {{ asset.drafted_player_name }}
            </div>
            <div class="flex items-center gap-1.5 mt-0.5 text-[10px] font-mono text-slate-400">
              <span
                v-if="asset.drafted_player_position"
                class="px-1 py-0.2 rounded border font-bold"
                :class="positionBadgeClass(asset.drafted_player_position)"
              >
                {{ asset.drafted_player_position }}
              </span>
              <span v-if="asset.pick_state === 'RESOLVED' && asset.ros_rank_label" class="text-emerald-300 font-semibold">
                {{ asset.ros_rank_label }}
              </span>
            </div>
          </div>
        </div>

        <div class="text-right font-mono shrink-0 tabular-nums">
          <div v-if="asset.pick_state === 'RESOLVED'" class="text-xs font-bold text-emerald-400">
            {{ asset.post_trade_starter_points.toFixed(1) }} start
          </div>
          <div class="text-[10px] text-slate-400">
            {{ asset.drafted_player_points.toFixed(1) }} total pts
          </div>
        </div>
      </div>
    </template>

    <!-- PLAYER ASSET -->
    <template v-else>
      <div class="flex items-start justify-between gap-2.5">
        <div class="flex items-center gap-2.5 min-w-0">
          <PlayerAvatar
            :src="asset.headshot_url"
            :name="asset.full_name"
            :position="asset.default_position"
            size="md"
          />
          <div class="min-w-0">
            <div class="text-xs sm:text-sm font-bold text-slate-100 truncate">
              {{ asset.full_name }}
            </div>
            <div class="flex items-center gap-1.5 mt-1 flex-wrap text-[10px] font-mono">
              <span
                class="px-1.5 py-0.2 rounded border font-bold"
                :class="positionBadgeClass(asset.default_position)"
              >
                {{ asset.default_position }}
              </span>
              <span v-if="asset.pro_team" class="text-slate-400 font-semibold">{{ asset.pro_team }}</span>
              <span
                v-if="!isPending && asset.ros_positional_rank"
                class="px-1.5 py-0.2 rounded border font-bold"
                :class="rosRankPillClass(asset.ros_positional_rank, asset.default_position, asset.injured_post_trade)"
              >
                {{ displayRosRank(asset) }}
              </span>
              <span
                v-if="asset.injured_post_trade"
                class="inline-flex items-center gap-0.5 px-1.5 py-0.2 rounded bg-rose-500/15 text-rose-300 border border-rose-500/35 font-semibold"
              >
                <AlertTriangle class="w-2.5 h-2.5" /> Injured
              </span>
              <span
                v-if="asset.dropped_post_trade"
                class="px-1.5 py-0.2 rounded bg-slate-800 text-slate-400 border border-slate-700"
              >
                Dropped
              </span>
            </div>
          </div>
        </div>

        <div v-if="!isPending" class="text-right font-mono shrink-0 tabular-nums">
          <div class="text-xs font-black text-slate-100">
            {{ asset.trade_score.toFixed(1) }}
          </div>
          <div class="text-[10px] text-slate-400">
            ×{{ asset.ros_rank_multiplier.toFixed(2) }} rank
          </div>
        </div>
      </div>

      <!-- Multi-flip chain badge -->
      <div
        v-if="asset.flipped_chain_label"
        class="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-indigo-500/10 border border-indigo-500/30 text-[11px] text-indigo-200"
      >
        <Repeat2 class="w-3.5 h-3.5 text-indigo-400 shrink-0" />
        <span class="truncate">{{ asset.flipped_chain_label }}</span>
      </div>

      <!-- 3-Pillar Mini-Grid -->
      <div v-if="!isPending" class="grid grid-cols-3 gap-2 text-center font-mono tabular-nums">
        <div class="rounded-lg py-1.5 px-1.5 bg-slate-900/80 border border-slate-800">
          <div class="text-[9px] font-sans uppercase font-semibold text-slate-400">Starter Pts</div>
          <div class="text-xs font-bold text-emerald-400 mt-0.5">
            {{ asset.post_trade_starter_points.toFixed(1) }}
          </div>
          <div class="text-[9px] text-slate-500">
            {{ asset.post_trade_weeks_started }} {{ asset.post_trade_weeks_started === 1 ? 'start' : 'starts' }}
          </div>
        </div>

        <div class="rounded-lg py-1.5 px-1.5 bg-slate-900/80 border border-slate-800">
          <div class="text-[9px] font-sans uppercase font-semibold text-slate-400">Total ROS</div>
          <div class="text-xs font-bold text-slate-100 mt-0.5">
            {{ asset.post_trade_total_points.toFixed(1) }}
          </div>
          <div class="text-[9px] text-slate-500">
            {{ asset.post_trade_bench_points.toFixed(1) }} bench
          </div>
        </div>

        <div class="rounded-lg py-1.5 px-1.5 bg-slate-900/80 border border-slate-800">
          <div class="text-[9px] font-sans uppercase font-semibold text-slate-400">ROS Rank</div>
          <div
            class="text-xs font-bold mt-0.5"
            :class="rosRankTextClass(asset.ros_positional_rank, asset.default_position, asset.injured_post_trade)"
          >
            {{ displayRosRank(asset) }}
          </div>
          <div class="text-[9px] text-slate-500 truncate">
            {{ asset.ros_rank_tier || `×${asset.ros_rank_multiplier.toFixed(2)}` }}
          </div>
        </div>
      </div>

      <!-- Playoff Starter Bonus Callout -->
      <div
        v-if="asset.post_trade_playoff_bonus_points > 0.05"
        class="flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-[11px] font-mono text-amber-200"
      >
        <span class="inline-flex items-center gap-1.5 font-sans font-medium">
          <Sparkles class="w-3.5 h-3.5 text-amber-400 shrink-0" />
          Playoff starter bonus (+25%)
        </span>
        <span class="font-bold text-amber-300 tabular-nums">
          +{{ asset.post_trade_playoff_bonus_points.toFixed(1) }} pts
        </span>
      </div>
    </template>

    <!-- Weekly Game Log Strip (shown for players AND resolved picks) -->
    <div
      v-if="asset.weekly_breakdown && asset.weekly_breakdown.length > 0"
      class="pt-2 border-t border-slate-800/70 space-y-1.5"
    >
      <div class="flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-slate-500">
        <span>Post-Trade Game Log</span>
        <span class="font-mono">
          {{ asset.weekly_breakdown.length }} {{ asset.weekly_breakdown.length === 1 ? 'wk' : 'wks' }}
        </span>
      </div>
      <div class="flex flex-wrap gap-1.5">
        <div
          v-for="wk in asset.weekly_breakdown"
          :key="`${asset.player_id}-wk-${wk.week}`"
          class="px-2 py-1 rounded-md text-[10px] font-mono border flex items-center gap-1 tabular-nums"
          :class="
            !wk.on_acquiring_team
              ? 'bg-indigo-950/50 text-indigo-300 border-indigo-500/30'
              : wk.slot_position === 'IR' || wk.injury_status === 'INJURY_RESERVE'
                ? 'bg-rose-950/50 text-rose-300 border-rose-500/40'
                : wk.injury_status === 'OUT'
                  ? 'bg-amber-950/40 text-amber-300 border-amber-500/35'
                  : wk.is_playoff_game && wk.is_starter
                    ? 'bg-amber-500/15 text-amber-200 border-amber-500/40 font-bold'
                    : wk.is_starter
                      ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30 font-bold'
                      : 'bg-slate-900 text-slate-400 border-slate-800'
          "
        >
          <span>W{{ wk.week }}:</span>
          <span>{{ wk.points.toFixed(1) }}</span>
          <span
            v-if="wk.is_playoff_game && wk.is_starter"
            class="text-[9px] text-amber-300 uppercase"
          >
            PO
          </span>
          <span
            v-else-if="!wk.on_acquiring_team"
            class="text-[9px] opacity-80"
          >
            Flipped
          </span>
          <span
            v-else-if="wk.slot_position === 'IR' || wk.injury_status === 'INJURY_RESERVE'"
            class="text-[9px] text-rose-400 font-bold"
          >
            IR
          </span>
          <span
            v-else-if="wk.injury_status === 'OUT'"
            class="text-[9px] text-amber-400 font-bold"
          >
            OUT
          </span>
          <span v-else class="text-[9px] opacity-75">
            {{ wk.is_starter ? 'Start' : 'Bench' }}
          </span>
        </div>
      </div>
    </div>
  </div>
</template>
