<script setup lang="ts">
import type { TradeDetail, TradePlayerAsset, TradeSide } from '@/types/api';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import PlayerAvatar from '@/components/ui/PlayerAvatar.vue';
import { ChevronRight, Sparkles, Ticket } from 'lucide-vue-next';
import {
  positionTextClass,
  gradeTileClass,
  rosRankPillClass,
  rosRankLabel,
  weekLabel,
  shortDate,
} from '@/components/trades/tradeUi';

defineProps<{
  trade: TradeDetail;
}>();

const emit = defineEmits<{
  (e: 'select', trade: TradeDetail): void;
}>();

function isPending(trade: TradeDetail): boolean {
  return trade.scored_weeks_count === 0 && trade.sides.every((s) => s.grade === 'INC');
}

function isUnresolvedPickOnlySide(side: TradeSide): boolean {
  return (
    side.assets_received.length > 0 &&
    side.assets_received.every((a) => a.asset_type === 'PICK' && a.pick_state !== 'RESOLVED')
  );
}

function hasMultiplePlayoffContributors(side: TradeSide): boolean {
  return side.assets_received.filter((a) => a.post_trade_playoff_bonus_points > 0.05).length > 1;
}

function formatRankPill(asset: TradePlayerAsset): string {
  const base = asset.ros_rank_label || rosRankLabel(asset.default_position, asset.ros_positional_rank);
  if (!base) return asset.injured_post_trade ? 'Injured' : '';
  return asset.injured_post_trade ? `${base} · IR` : base;
}

function pickTitle(asset: TradePlayerAsset): string {
  const parts: string[] = [];
  if (asset.pick_season) parts.push(String(asset.pick_season));
  if (asset.pick_round != null) parts.push(`Rd ${asset.pick_round}`);
  const header = parts.length ? parts.join(' ') : asset.full_name;
  const pickNum = asset.pick_number ? ` (#${asset.pick_number})` : '';
  return `${header}${pickNum}`;
}
</script>

<template>
  <article
    role="button"
    tabindex="0"
    class="group rounded-2xl border border-slate-800/80 bg-slate-900/50 hover:bg-slate-900/80 hover:border-slate-700 transition-colors cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500/50"
    @click="emit('select', trade)"
    @keydown.enter="emit('select', trade)"
    @keydown.space.prevent="emit('select', trade)"
  >
    <!-- Header meta -->
    <header class="flex items-center justify-between gap-2 px-4 pt-3 pb-2 text-[11px]">
      <div class="flex items-center gap-1.5 min-w-0 text-slate-400 font-mono tabular-nums">
        <span class="text-slate-200 font-semibold">{{ trade.season_year }}</span>
        <template v-if="trade.week != null">
          <span class="text-slate-600">/</span>
          <span>{{ weekLabel(trade.week, true) }}</span>
        </template>
        <template v-if="trade.executed_at">
          <span class="text-slate-600">/</span>
          <span>{{ shortDate(trade.executed_at) }}</span>
        </template>
        <span
          v-if="isPending(trade)"
          class="ml-1 px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 font-sans text-[10px] font-semibold"
        >
          Pending
        </span>
        <span
          v-else-if="trade.is_projected"
          class="ml-1 inline-flex items-center gap-1 text-cyan-300 font-sans text-[10px] font-semibold"
        >
          <span class="w-1.5 h-1.5 rounded-full bg-cyan-400" />
          In Season
        </span>
      </div>

      <div class="flex items-center gap-1.5 shrink-0">
        <span
          v-if="trade.verdict_label && !isPending(trade)"
          class="hidden sm:inline text-[10px] font-mono font-semibold text-slate-400 truncate max-w-[180px]"
        >
          {{ trade.verdict_label }}
        </span>
        <ChevronRight class="w-4 h-4 text-slate-600 group-hover:text-slate-300 group-hover:translate-x-0.5 transition" />
      </div>
    </header>

    <!-- Two Sides -->
    <div class="grid grid-cols-1 md:grid-cols-2 divide-y md:divide-y-0 md:divide-x divide-slate-800/80 border-t border-slate-800/80">
      <section
        v-for="(side, sideIdx) in trade.sides"
        :key="side.manager_id"
        class="px-3.5 sm:px-4 py-3 space-y-2.5 min-w-0"
      >
        <!-- Team header + clean stacked stats + grade -->
        <div class="flex items-center gap-2.5">
          <TeamAvatar :src="side.logo_url" :name="side.team_name || side.manager_name" size="sm" />
          <div class="min-w-0 flex-1">
            <div class="text-sm font-semibold text-slate-100 truncate leading-tight" :title="side.team_name">
              {{ side.team_name }}
            </div>
            <div class="text-[11px] text-slate-400 truncate mt-0.5">
              {{ side.manager_name }}
            </div>
            <div
              v-if="trade.scored_weeks_count > 0 && !isUnresolvedPickOnlySide(side)"
              class="flex items-center gap-1.5 text-[11px] font-mono tabular-nums mt-0.5 whitespace-nowrap"
            >
              <span class="text-emerald-400 font-semibold">
                {{ side.total_starter_points_gained.toFixed(1) }} start
              </span>
              <span class="text-slate-600">·</span>
              <span class="text-slate-400">
                {{ side.total_ros_points_gained.toFixed(1) }} ROS
              </span>
            </div>
          </div>

          <div
            class="w-10 h-10 rounded-lg flex items-center justify-center text-sm font-black font-mono tracking-tight shrink-0"
            :class="gradeTileClass(side.grade)"
            :title="`Trade grade ${side.grade}`"
          >
            {{ side.grade || '–' }}
          </div>
        </div>

        <!-- Received Assets (full width on mobile, indented under avatar on sm+) -->
        <ul class="space-y-2 pl-0 sm:pl-10">
          <li
            v-for="asset in side.assets_received"
            :key="`${asset.asset_type}-${asset.player_id}-${asset.pick_round ?? 0}-${asset.pick_number ?? 0}`"
            class="flex items-start gap-2.5 min-w-0"
          >
            <!-- DRAFT PICK -->
            <template v-if="asset.asset_type === 'PICK'">
              <div class="w-7 h-7 rounded-md bg-violet-500/15 text-violet-300 border border-violet-500/30 text-[10px] font-bold font-mono flex items-center justify-center shrink-0">
                <Ticket v-if="asset.pick_round == null" class="w-3.5 h-3.5" />
                <span v-else>R{{ asset.pick_round }}</span>
              </div>
              <div class="min-w-0 flex-1">
                <div class="flex items-center justify-between gap-2">
                  <div class="text-[13px] font-medium text-slate-200 truncate leading-tight">
                    <span>{{ pickTitle(asset) }}</span>
                    <template v-if="asset.drafted_player_name">
                      <span class="text-slate-500 mx-1">→</span>
                      <span class="text-violet-200 font-semibold">{{ asset.drafted_player_name }}</span>
                    </template>
                  </div>
                  <span
                    v-if="asset.pick_state === 'RESOLVED' && formatRankPill(asset)"
                    class="px-1.5 py-0.5 rounded border text-[10px] font-mono font-bold shrink-0"
                    :class="rosRankPillClass(asset.ros_positional_rank, asset.drafted_player_position || asset.default_position, asset.injured_post_trade)"
                  >
                    {{ formatRankPill(asset) }}
                  </span>
                </div>
                <div class="text-[11px] text-slate-400 font-mono tabular-nums mt-0.5 truncate">
                  <template v-if="asset.pick_state === 'RESOLVED'">
                    <span class="text-emerald-400 font-semibold">{{ asset.post_trade_starter_points.toFixed(1) }} start</span>
                    <span class="text-slate-600 mx-1">·</span>
                    <span>{{ asset.post_trade_total_points.toFixed(1) }} total</span>
                  </template>
                  <template v-else-if="asset.pick_state === 'DRAFTED_PENDING'">
                    <span>Drafted · {{ asset.trade_score.toFixed(1) }} pick val</span>
                  </template>
                  <template v-else>
                    <span>Future pick</span>
                    <span v-if="asset.original_manager_name"> ({{ asset.original_manager_name }})</span>
                    <span v-if="asset.trade_score > 0"> · {{ asset.trade_score.toFixed(1) }} val</span>
                  </template>
                </div>
              </div>
            </template>

            <!-- PLAYER -->
            <template v-else>
              <PlayerAvatar
                :src="asset.headshot_url"
                :name="asset.full_name"
                :position="asset.default_position"
                size="sm"
              />
              <div class="min-w-0 flex-1">
                <div class="flex items-center justify-between gap-2">
                  <div class="min-w-0 truncate text-[13px] font-medium text-slate-100 leading-tight" :title="asset.full_name">
                    {{ asset.full_name }}
                    <span class="ml-1 text-[11px] font-semibold" :class="positionTextClass(asset.default_position)">
                      {{ asset.default_position }}
                    </span>
                    <span v-if="asset.pro_team" class="text-[11px] text-slate-500"> · {{ asset.pro_team }}</span>
                  </div>
                  <span
                    v-if="trade.scored_weeks_count > 0 && formatRankPill(asset)"
                    class="px-1.5 py-0.5 rounded border text-[10px] font-mono font-bold shrink-0 leading-none"
                    :class="rosRankPillClass(asset.ros_positional_rank, asset.default_position, asset.injured_post_trade)"
                  >
                    {{ formatRankPill(asset) }}
                  </span>
                </div>

                <!-- Plain-English stats line -->
                <div class="text-[11px] text-slate-400 font-mono tabular-nums mt-0.5 flex items-center gap-1.5 flex-wrap">
                  <template v-if="trade.scored_weeks_count === 0">
                    <span class="font-sans text-slate-500">Awaiting post-trade games</span>
                  </template>
                  <template v-else>
                    <span :class="asset.post_trade_starter_points > 0 ? 'text-emerald-400 font-semibold' : 'text-slate-500'">
                      {{ asset.post_trade_starter_points.toFixed(1) }} start ({{ asset.post_trade_weeks_started }})
                    </span>
                    <span class="text-slate-600">·</span>
                    <span>{{ asset.post_trade_total_points.toFixed(1) }} ROS</span>
                    <span
                      v-if="asset.post_trade_playoff_bonus_points > 0.05"
                      class="inline-flex items-center gap-0.5 text-amber-300 font-semibold"
                    >
                      <Sparkles class="w-2.5 h-2.5" />+{{ asset.post_trade_playoff_bonus_points.toFixed(1) }} PO
                    </span>
                    <span
                      v-if="asset.flipped_chain_label"
                      class="px-1 py-0.2 rounded bg-indigo-500/15 text-indigo-300 font-sans text-[10px]"
                    >
                      Flipped
                    </span>
                    <span
                      v-if="asset.dropped_post_trade"
                      class="px-1 py-0.2 rounded bg-slate-800 text-slate-400 font-sans text-[10px]"
                    >
                      Dropped
                    </span>
                  </template>
                </div>
              </div>
            </template>
          </li>

          <!-- FAAB -->
          <li v-if="side.faab_received > 0" class="flex items-center gap-2.5">
            <div class="w-7 h-7 rounded-md bg-amber-500/10 text-amber-300 border border-amber-500/25 text-xs font-bold flex items-center justify-center shrink-0">
              $
            </div>
            <div class="text-xs font-medium text-slate-200 font-mono tabular-nums">
              ${{ side.faab_received }} FAAB
              <span v-if="side.faab_value > 0" class="text-slate-500"> (+{{ side.faab_value.toFixed(1) }} val)</span>
            </div>
          </li>

          <!-- Transparent 2-for-1 open roster spot credit or multi-player playoff bonus -->
          <li
            v-if="side.waiver_slot_credit > 0 || hasMultiplePlayoffContributors(side)"
            class="flex items-center gap-2 flex-wrap pt-0.5 text-[10px] font-mono"
          >
            <span
              v-if="side.waiver_slot_credit > 0"
              class="px-1.5 py-0.5 rounded border"
              :class="
                sideIdx === 0
                  ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/25'
                  : 'bg-sky-500/10 text-sky-300 border-sky-500/25'
              "
            >
              +{{ side.waiver_slot_credit.toFixed(1) }} 2-for-1 open roster spot
            </span>
            <span
              v-if="hasMultiplePlayoffContributors(side)"
              class="px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-300 border border-amber-500/25"
            >
              +{{ side.total_playoff_bonus_points.toFixed(1) }} playoff bonus
            </span>
          </li>

          <li
            v-if="side.assets_received.length === 0 && side.faab_received <= 0"
            class="text-xs text-slate-500 italic"
          >
            Nothing recorded
          </li>
        </ul>
      </section>
    </div>

    <!-- Plain-English Grade Summary Footer (up to 2 readable lines on mobile) -->
    <footer class="px-4 py-2.5 border-t border-slate-800/80 text-xs text-slate-400 flex items-start justify-between gap-3">
      <span class="line-clamp-2 leading-snug">{{ trade.grade_summary || trade.verdict_label || 'Tap for full breakdown' }}</span>
      <span class="text-[11px] font-semibold text-slate-300 group-hover:text-emerald-300 transition-colors shrink-0 pt-0.5">
        Breakdown
      </span>
    </footer>
  </article>
</template>
