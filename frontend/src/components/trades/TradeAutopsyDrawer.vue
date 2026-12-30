<script setup lang="ts">
import { computed } from 'vue';
import type { TradeDetail, TradeSide } from '@/types/api';
import SwipeDrawer from '@/components/ui/SwipeDrawer.vue';
import TeamAvatar from '@/components/ui/TeamAvatar.vue';
import TradeAssetDetailCard from '@/components/trades/TradeAssetDetailCard.vue';
import TradeTrajectoryChart from '@/components/trades/TradeTrajectoryChart.vue';
import {
  ArrowLeftRight,
  Calendar,
  ChevronDown,
  Hash,
  HelpCircle,
  Scale,
  Sparkles,
} from 'lucide-vue-next';
import { gradeBadgeClass, weekLabel, shortDate } from '@/components/trades/tradeUi';

const props = defineProps<{
  modelValue: boolean;
  trade: TradeDetail | null;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void;
}>();

const sideA = computed<TradeSide | null>(() => props.trade?.sides[0] ?? null);
const sideB = computed<TradeSide | null>(() => props.trade?.sides[1] ?? null);

const isPending = computed<boolean>(() => {
  if (!props.trade) return false;
  return props.trade.scored_weeks_count === 0 && props.trade.sides.every((s) => s.grade === 'INC');
});

function sharePct(a: number, b: number): number {
  const safeA = Math.max(0, a);
  const safeB = Math.max(0, b);
  const total = safeA + safeB;
  if (total <= 0) return 50;
  return Math.min(94, Math.max(6, (safeA / total) * 100));
}

const comparisonRows = computed(() => {
  if (!sideA.value || !sideB.value) return [];
  return [
    {
      key: 'starter',
      label: 'Starter Points Realized',
      hint: 'Points scored while in the starting lineup',
      valA: sideA.value.total_starter_points_gained,
      valB: sideB.value.total_starter_points_gained,
      unit: 'pts',
    },
    {
      key: 'ros',
      label: 'Total ROS Points',
      hint: 'All points scored post-trade (starts + bench)',
      valA: sideA.value.total_ros_points_gained,
      valB: sideB.value.total_ros_points_gained,
      unit: 'pts',
    },
    {
      key: 'score',
      label: '3-Pillar Trade Value',
      hint: 'Starter + 30% bench + playoff bonus × ROS rank',
      valA: sideA.value.total_trade_score,
      valB: sideB.value.total_trade_score,
      unit: 'val',
    },
  ];
});
</script>

<template>
  <SwipeDrawer
    :model-value="modelValue"
    max-height="max-h-[92dvh]"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <template #header>
      <div class="flex items-center gap-2.5">
        <div class="w-8 h-8 rounded-lg bg-emerald-500/15 border border-emerald-500/35 text-emerald-400 flex items-center justify-center shrink-0">
          <ArrowLeftRight class="w-4 h-4" />
        </div>
        <div class="min-w-0">
          <h2 class="text-base font-black tracking-tight text-slate-100 uppercase">
            Trade Breakdown
          </h2>
          <p v-if="trade" class="text-xs text-slate-400 font-mono flex items-center gap-1.5">
            <Calendar class="w-3 h-3 text-slate-500" />
            <span>{{ trade.season_year }}</span>
            <span v-if="trade.week != null">· {{ weekLabel(trade.week, true) }}</span>
            <span v-if="trade.executed_at">· {{ shortDate(trade.executed_at) }}</span>
          </p>
        </div>
      </div>
    </template>

    <div v-if="trade && sideA && sideB" class="space-y-4 pb-8">
      <!-- 1. COMPACT MATCHUP HERO + PLAIN-ENGLISH VERDICT -->
      <section class="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
        <div class="grid grid-cols-[1fr_auto_1fr] items-center gap-2 sm:gap-4">
          <!-- Side A -->
          <div class="flex flex-col items-start gap-2 min-w-0">
            <div class="flex items-center gap-2 min-w-0 w-full">
              <TeamAvatar :src="sideA.logo_url" :name="sideA.team_name" size="sm" />
              <div class="min-w-0">
                <div class="text-xs sm:text-sm font-bold text-emerald-300 truncate">{{ sideA.team_name }}</div>
                <div class="text-[11px] text-slate-400 truncate">{{ sideA.manager_name }}</div>
              </div>
            </div>
            <span
              class="px-2.5 py-1 rounded-lg text-sm font-black font-mono border"
              :class="gradeBadgeClass(sideA.grade)"
            >
              Grade {{ sideA.grade }}
            </span>
          </div>

          <span class="text-[10px] font-mono font-bold uppercase text-slate-500">VS</span>

          <!-- Side B -->
          <div class="flex flex-col items-end gap-2 min-w-0 text-right">
            <div class="flex items-center justify-end gap-2 min-w-0 w-full">
              <div class="min-w-0">
                <div class="text-xs sm:text-sm font-bold text-sky-300 truncate">{{ sideB.team_name }}</div>
                <div class="text-[11px] text-slate-400 truncate">{{ sideB.manager_name }}</div>
              </div>
              <TeamAvatar :src="sideB.logo_url" :name="sideB.team_name" size="sm" />
            </div>
            <span
              class="px-2.5 py-1 rounded-lg text-sm font-black font-mono border"
              :class="gradeBadgeClass(sideB.grade)"
            >
              Grade {{ sideB.grade }}
            </span>
          </div>
        </div>

        <!-- Plain-English Summary Callout -->
        <div class="rounded-xl bg-slate-950/70 border border-slate-800/80 px-3.5 py-2.5 text-xs text-slate-200 leading-relaxed">
          <div v-if="trade.verdict_label" class="text-[10px] font-mono font-bold uppercase tracking-wider text-emerald-400 mb-0.5">
            {{ trade.verdict_label }}
          </div>
          <p v-if="isPending" class="text-slate-400">
            No post-trade games have been scored yet — grades unlock automatically once at least one week is played.
          </p>
          <p v-else>{{ trade.grade_summary }}</p>
        </div>
      </section>

      <!-- 2. HEAD-TO-HEAD 3-PILLAR SCOREBOARD -->
      <section v-if="!isPending" class="rounded-2xl border border-slate-800 bg-slate-900/60 p-4 space-y-3.5">
        <div class="flex items-center justify-between gap-2 text-xs">
          <span class="font-black uppercase tracking-wider text-slate-200 flex items-center gap-1.5">
            <Scale class="w-4 h-4 text-emerald-400" />
            Head-to-Head Production
          </span>
          <span class="text-[11px] font-mono text-slate-400 shrink-0 whitespace-nowrap">
            {{ trade.scored_weeks_count }} scored {{ trade.scored_weeks_count === 1 ? 'wk' : 'wks' }}
          </span>
        </div>

        <div class="space-y-3">
          <div v-for="row in comparisonRows" :key="row.key" class="space-y-1">
            <div class="flex items-baseline justify-between gap-2 text-xs font-mono tabular-nums">
              <span class="font-bold text-emerald-400">{{ row.valA.toFixed(1) }} {{ row.unit }}</span>
              <span class="font-sans text-[11px] font-semibold text-slate-300 text-center">{{ row.label }}</span>
              <span class="font-bold text-sky-400">{{ row.valB.toFixed(1) }} {{ row.unit }}</span>
            </div>
            <div class="w-full h-2 rounded-full bg-slate-800 overflow-hidden flex">
              <div
                class="h-full bg-emerald-500 transition-all duration-300"
                :style="{ width: `${sharePct(row.valA, row.valB)}%` }"
              />
              <div
                class="h-full bg-sky-400 transition-all duration-300"
                :style="{ width: `${100 - sharePct(row.valA, row.valB)}%` }"
              />
            </div>
          </div>
        </div>

        <!-- Optional Adjustments Strip (Playoff Bonus / Extra Slot Credit / Picks) -->
        <div
          v-if="
            sideA.total_playoff_bonus_points > 0.05 ||
            sideB.total_playoff_bonus_points > 0.05 ||
            sideA.waiver_slot_credit > 0 ||
            sideB.waiver_slot_credit > 0
          "
          class="flex flex-wrap gap-2 pt-1 text-[11px] font-mono"
        >
          <span
            v-if="sideA.total_playoff_bonus_points > 0.05"
            class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-amber-500/10 text-amber-300 border border-amber-500/30"
          >
            <Sparkles class="w-3 h-3" />{{ sideA.team_name }}: +{{ sideA.total_playoff_bonus_points.toFixed(1) }} playoff bonus
          </span>
          <span
            v-if="sideB.total_playoff_bonus_points > 0.05"
            class="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-amber-500/10 text-amber-300 border border-amber-500/30"
          >
            <Sparkles class="w-3 h-3" />{{ sideB.team_name }}: +{{ sideB.total_playoff_bonus_points.toFixed(1) }} playoff bonus
          </span>
          <span
            v-if="sideA.waiver_slot_credit > 0"
            class="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300 border border-emerald-500/30"
          >
            {{ sideA.team_name }}: +{{ sideA.waiver_slot_credit.toFixed(1) }} roster-slot credit
          </span>
          <span
            v-if="sideB.waiver_slot_credit > 0"
            class="px-2 py-0.5 rounded bg-sky-500/10 text-sky-300 border border-sky-500/30"
          >
            {{ sideB.team_name }}: +{{ sideB.waiver_slot_credit.toFixed(1) }} roster-slot credit
          </span>
        </div>

        <!-- Collapsible "How is this trade graded?" disclosure -->
        <details class="group rounded-xl bg-slate-950/60 border border-slate-800/80 text-xs">
          <summary class="flex items-center justify-between gap-2 px-3.5 min-h-[44px] cursor-pointer select-none text-slate-400 hover:text-slate-200 list-none">
            <span class="inline-flex items-center gap-1.5 font-semibold">
              <HelpCircle class="w-3.5 h-3.5 text-slate-500" />
              How is this grade calculated?
            </span>
            <ChevronDown class="w-3.5 h-3.5 transition-transform group-open:rotate-180" />
          </summary>
          <ul class="px-3.5 pb-3 pt-1 space-y-1.5 text-[11px] text-slate-400 leading-relaxed border-t border-slate-800/60">
            <li><strong class="text-slate-200">1. Starter &amp; Bench Output:</strong> Full credit for actual points scored in your starting lineup + 30% credit for bench points post-trade.</li>
            <li><strong class="text-slate-200">2. Playoff Bonus (+25%):</strong> Starter points scored in playoff bracket money games earn a 1.25× championship bonus.</li>
            <li><strong class="text-slate-200">3. ROS Positional Rank:</strong> Each player's output is scaled by where they finished at their position from the trade week onward (studs boosted, injured/busts discounted).</li>
            <li><strong class="text-slate-200">4. Uneven Deals &amp; Picks:</strong> In 2-for-1 deals, the smaller side gets +7.5/wk only in weeks the other side actually starts the extra player. Future picks use round value until drafted and played.</li>
          </ul>
        </details>
      </section>

      <!-- 3. PLAYER & ASSET BREAKDOWN (Rendered once per side) -->
      <section class="space-y-3">
        <div
          v-for="(side, idx) in trade.sides"
          :key="side.manager_id"
          class="rounded-2xl border bg-slate-900/60 p-3.5 sm:p-4 space-y-3"
          :class="idx === 0 ? 'border-emerald-500/25' : 'border-sky-500/25'"
        >
          <div class="flex items-center justify-between gap-2 pb-2 border-b border-slate-800/80">
            <div class="flex items-center gap-2 min-w-0">
              <TeamAvatar :src="side.logo_url" :name="side.team_name" size="sm" />
              <div class="min-w-0">
                <div class="text-[10px] font-mono uppercase tracking-wider text-slate-400 leading-none">
                  Received by
                </div>
                <div class="text-sm font-bold truncate mt-0.5" :class="idx === 0 ? 'text-emerald-300' : 'text-sky-300'">
                  {{ side.team_name }}
                </div>
                <div class="text-[11px] text-slate-400 truncate">{{ side.manager_name }}</div>
              </div>
            </div>
            <div v-if="!isPending" class="text-right font-mono text-xs tabular-nums shrink-0">
              <div class="font-bold text-slate-100">{{ side.total_starter_points_gained.toFixed(1) }} start</div>
              <div class="text-[10px] text-slate-400">{{ side.total_ros_points_gained.toFixed(1) }} total ROS</div>
            </div>
          </div>

          <div class="space-y-2.5">
            <TradeAssetDetailCard
              v-for="asset in side.assets_received"
              :key="`${asset.asset_type}-${asset.player_id}-${asset.pick_round ?? 0}`"
              :asset="asset"
              :is-pending="isPending"
            />

            <div
              v-if="side.faab_received > 0"
              class="rounded-xl p-2.5 bg-slate-950/60 border border-amber-500/25 flex items-center justify-between text-xs font-mono"
            >
              <span class="text-amber-300 font-bold">+${{ side.faab_received }} FAAB Budget</span>
              <span class="text-slate-400">+{{ side.faab_value.toFixed(1) }} val</span>
            </div>

            <div
              v-if="side.assets_received.length === 0 && side.faab_received <= 0"
              class="text-xs text-slate-500 italic py-2 text-center"
            >
              No assets recorded
            </div>
          </div>
        </div>
      </section>

      <!-- 4. WEEK-BY-WEEK POINTS TRAJECTORY -->
      <section class="rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
        <TradeTrajectoryChart :trade="trade" />
      </section>

      <!-- Transaction Reference -->
      <div class="text-[11px] font-mono text-slate-500 text-center flex items-center justify-center gap-1.5">
        <Hash class="w-3 h-3" />
        <span>ESPN TX {{ trade.espn_transaction_id }}</span>
      </div>
    </div>
  </SwipeDrawer>
</template>
