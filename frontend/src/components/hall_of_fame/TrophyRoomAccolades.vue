<script setup lang="ts">
import { computed } from 'vue';
import type {
  SeasonAccolades,
  MostBountiesAccolade,
  MostPointsForAccolade,
  BiggestUpsetAccolade,
  PositionalMvpAccolade,
  BestWaiverPickupAccolade,
  BestBenchWarmerAccolade,
  BestKeeperAccolade,
  BiggestFleeceAccolade,
  LeastActiveManagerAccolade,
  AvatarVanishAccolade,
  TacoAwardAccolade,
  BestLoserAccolade,
  SeasonLuckAccolade,
  WorstManagerWeekAccolade,
  AccoladeLeaderboardEntry,
  AvatarVanishLeaderboardEntry,
  TradeDetail,
} from '@/types/api';
import type {
  DrawerLeaderboardItem,
  PlayerLogDrawerPayload,
} from '@/components/hall_of_fame/PlayerGameLogDrawer.vue';
import BountyMvpCard from '@/components/hall_of_fame/BountyMvpCard.vue';
import ScoringChampCard from '@/components/hall_of_fame/ScoringChampCard.vue';
import BiggestUpsetCard from '@/components/hall_of_fame/BiggestUpsetCard.vue';
import AvatarVanishCard from '@/components/hall_of_fame/AvatarVanishCard.vue';
import PositionalMvpsGrid from '@/components/hall_of_fame/PositionalMvpsGrid.vue';
import WaiverBenchPairGrid from '@/components/hall_of_fame/WaiverBenchPairGrid.vue';
import FrontOfficeAwardsGrid from '@/components/hall_of_fame/FrontOfficeAwardsGrid.vue';
import SeasonLuckPairGrid from '@/components/hall_of_fame/SeasonLuckPairGrid.vue';
import WorstManagerWeekCard from '@/components/hall_of_fame/WorstManagerWeekCard.vue';

const props = defineProps<{
  accolades: SeasonAccolades;
}>();

const emit = defineEmits<{
  (e: 'open-bounties', bounties: MostBountiesAccolade): void;
  (e: 'open-points', pointsFor: MostPointsForAccolade): void;
  (e: 'open-activity', leastActive: LeastActiveManagerAccolade): void;
  (e: 'open-taco', taco: TacoAwardAccolade): void;
  (e: 'open-best-loser', loser: BestLoserAccolade): void;
  (e: 'open-luck', accolade: SeasonLuckAccolade, mode: 'luckiest' | 'unluckiest'): void;
  (e: 'open-worst-week', fumble: WorstManagerWeekAccolade): void;
  (e: 'open-upset', upset: BiggestUpsetAccolade): void;
  (e: 'open-player', payload: PlayerLogDrawerPayload): void;
  (e: 'open-trade', trade: TradeDetail): void;
}>();

const hasHonors = computed(() =>
  Boolean(
    props.accolades.most_points_for ||
      props.accolades.most_bounties ||
      props.accolades.biggest_upset ||
      props.accolades.avatar_last_airbender
  )
);

const hasWaiverOrBench = computed(() =>
  Boolean(
    props.accolades.best_waiver_pickup ||
      props.accolades.best_non_qb_waiver_pickup ||
      props.accolades.best_bench_warmer ||
      props.accolades.best_non_qb_bench_warmer
  )
);

const hasFrontOffice = computed(() =>
  Boolean(
    props.accolades.best_keeper ||
      props.accolades.biggest_fleece ||
      props.accolades.least_active_manager ||
      props.accolades.taco_award ||
      props.accolades.best_loser
  )
);

const hasLuck = computed(() =>
  Boolean(props.accolades.luckiest_team || props.accolades.unluckiest_team)
);

const hasUnifiedAccolades = computed(
  () =>
    hasHonors.value ||
    hasLuck.value ||
    hasWaiverOrBench.value ||
    hasFrontOffice.value ||
    Boolean(props.accolades.worst_manager_week)
);

const hasAnyAccolades = computed(
  () => hasUnifiedAccolades.value || props.accolades.positional_mvps.length > 0
);

function mapLeaderboardEntry(e: AccoladeLeaderboardEntry): DrawerLeaderboardItem {
  return {
    rank: e.rank,
    playerId: e.player_id,
    playerName: e.full_name,
    position: e.default_position,
    proTeam: e.pro_team,
    headshotUrl: e.headshot_url,
    teamName: e.team_name,
    managerName: e.manager_name,
    teamLogoUrl: e.logo_url,
    primaryLabel: e.primary_label,
    secondaryLabel: e.secondary_label,
    contextTag: e.acquisition_label ?? undefined,
    starterPoints: e.starter_points,
    benchPoints: e.bench_points,
    totalPoints: e.total_points,
    playoffPoints: e.playoff_points,
    weeksStarted: e.weeks_started,
    benchWeeks: e.bench_weeks,
    highWeek: e.high_week,
    highWeekPoints: e.high_week_points,
    weeklyLog: e.weekly_log ?? [],
  };
}

function mapAvatarEntry(e: AvatarVanishLeaderboardEntry): DrawerLeaderboardItem {
  const starterPts = (e.weekly_log ?? [])
    .filter((w) => w.status === 'START')
    .reduce((acc, w) => acc + w.actual_points, 0);
  const benchPts = (e.weekly_log ?? [])
    .filter((w) => w.status === 'BENCH')
    .reduce((acc, w) => acc + w.actual_points, 0);
  const totalPts = starterPts + benchPts;
  const playoffPts = (e.weekly_log ?? [])
    .filter((w) => w.is_playoff)
    .reduce((acc, w) => acc + w.actual_points, 0);
  const starts = (e.weekly_log ?? []).filter((w) => w.status === 'START').length;
  const benchWks = (e.weekly_log ?? []).filter((w) => w.status === 'BENCH').length;
  let highWk = 0;
  let highPts = 0;
  for (const w of e.weekly_log ?? []) {
    if (w.actual_points > highPts) {
      highPts = w.actual_points;
      highWk = w.week;
    }
  }
  return {
    rank: e.rank,
    playerId: e.player_id,
    playerName: e.full_name,
    position: e.default_position,
    proTeam: e.pro_team,
    headshotUrl: e.headshot_url,
    teamName: e.team_name,
    managerName: e.manager_name,
    teamLogoUrl: e.logo_url,
    primaryLabel: `\u2212${e.points_shortfall.toFixed(1)}`,
    secondaryLabel: `${e.playoff_round_label} Wk ${e.week} · Proj ${e.projected_points.toFixed(1)} → ${e.actual_points.toFixed(1)}`,
    contextTag: `Lost by ${e.loss_margin.toFixed(1)} vs ${e.opponent_team_name}`,
    starterPoints: starterPts,
    benchPoints: benchPts,
    totalPoints: totalPts,
    playoffPoints: playoffPts,
    weeksStarted: starts,
    benchWeeks: benchWks,
    highWeek: highWk,
    highWeekPoints: highPts,
    highlightWeek: e.week,
    highlightWeekLabel: 'VANISHED',
    weeklyLog: e.weekly_log ?? [],
  };
}

function handleSelectPositionalMvp(mvp: PositionalMvpAccolade) {
  const lb = (mvp.leaderboard ?? []).map(mapLeaderboardEntry);
  const winner: DrawerLeaderboardItem = lb[0] ?? {
    rank: 1,
    playerId: mvp.player_id,
    playerName: mvp.full_name,
    position: mvp.position,
    proTeam: mvp.pro_team,
    headshotUrl: mvp.headshot_url,
    teamName: mvp.primary_team_name,
    managerName: mvp.primary_manager_name,
    teamLogoUrl: mvp.primary_team_logo_url,
    primaryLabel: `${mvp.total_points.toFixed(1)} pts`,
    secondaryLabel: `${(mvp.playoff_points ?? mvp.playoff_starter_points).toFixed(1)} PO pts · ${mvp.games_played} gms`,
    contextTag: `${mvp.ppg.toFixed(1)} PPG`,
    starterPoints: mvp.starter_points,
    benchPoints: mvp.bench_points,
    totalPoints: mvp.total_points,
    playoffPoints: mvp.playoff_points ?? mvp.playoff_starter_points,
    weeksStarted: mvp.weeks_started,
    benchWeeks: mvp.bench_weeks,
    highWeek: mvp.high_week,
    highWeekPoints: mvp.high_week_points,
    weeklyLog: mvp.weekly_log ?? [],
  };

  emit('open-player', {
    awardEyebrow: `ALL-LEAGUE FIRST TEAM · ${mvp.position}`,
    awardTitle: `Top ${mvp.position} Leaders`,
    defaultFilter: 'all',
    winner,
    leaderboard: lb,
  });
}

function handleSelectWaiver(w: BestWaiverPickupAccolade, isNonQb: boolean) {
  const method =
    w.acquisition_type === 'WAIVER'
      ? w.faab_spent > 0
        ? `$${w.faab_spent} FAAB`
        : 'Waiver'
      : 'Free Agent';
  const lb = (w.leaderboard ?? []).map(mapLeaderboardEntry);
  const winner: DrawerLeaderboardItem = lb[0] ?? {
    rank: 1,
    playerId: w.player_id,
    playerName: w.full_name,
    position: w.default_position,
    proTeam: w.pro_team,
    headshotUrl: w.headshot_url,
    teamName: w.team_name,
    managerName: w.manager_name,
    teamLogoUrl: w.team_logo_url,
    primaryLabel: `${w.starter_points.toFixed(1)} st`,
    secondaryLabel: `Wk ${w.acquisition_week} ${method}`,
    contextTag: `Added Wk ${w.acquisition_week} · ${method}`,
    starterPoints: w.starter_points,
    benchPoints: w.bench_points,
    totalPoints: w.starter_points + w.bench_points,
    playoffPoints: w.playoff_starter_points,
    weeksStarted: w.weeks_started,
    benchWeeks: w.bench_weeks,
    highWeek: w.high_week,
    highWeekPoints: w.high_week_points,
    weeklyLog: w.weekly_log ?? [],
  };

  emit('open-player', {
    awardEyebrow: isNonQb ? 'BEST WAIVER · NON-QB' : 'BEST WAIVER PICKUP',
    awardTitle: isNonQb ? 'Top Non-QB Waiver Pickups' : 'Top Waiver Wire Pickups',
    defaultFilter: 'all',
    winner,
    leaderboard: lb,
  });
}

function handleSelectBench(b: BestBenchWarmerAccolade, isNonQb: boolean) {
  const lb = (b.leaderboard ?? []).map(mapLeaderboardEntry);
  const winner: DrawerLeaderboardItem = lb[0] ?? {
    rank: 1,
    playerId: b.player_id,
    playerName: b.full_name,
    position: b.default_position,
    proTeam: b.pro_team,
    headshotUrl: b.headshot_url,
    teamName: b.primary_team_name,
    managerName: b.primary_manager_name,
    teamLogoUrl: b.primary_team_logo_url,
    primaryLabel: `${b.bench_points.toFixed(1)} bench`,
    secondaryLabel: `${b.bench_weeks} bench wks`,
    contextTag: `Peak Bench: Wk ${b.best_bench_week} (${b.best_bench_week_points.toFixed(1)} pts)`,
    starterPoints: b.starter_points,
    benchPoints: b.bench_points,
    totalPoints: b.starter_points + b.bench_points,
    playoffPoints: 0,
    weeksStarted: b.weeks_started,
    benchWeeks: b.bench_weeks,
    highWeek: b.high_week,
    highWeekPoints: b.high_week_points,
    weeklyLog: b.weekly_log ?? [],
  };

  emit('open-player', {
    awardEyebrow: isNonQb ? 'BEST BENCH WARMER · NON-QB' : 'BEST BENCH WARMER',
    awardTitle: isNonQb ? 'Top Non-QB Bench Warmers' : 'Top Bench Warmers',
    defaultFilter: 'all',
    winner,
    leaderboard: lb,
  });
}

function handleSelectKeeper(k: BestKeeperAccolade) {
  const lb = (k.leaderboard ?? []).map(mapLeaderboardEntry);
  const winner: DrawerLeaderboardItem = lb[0] ?? {
    rank: 1,
    playerId: k.player_id,
    playerName: k.full_name,
    position: k.default_position,
    proTeam: k.pro_team,
    headshotUrl: k.headshot_url,
    teamName: k.team_name,
    managerName: k.manager_name,
    teamLogoUrl: k.team_logo_url,
    primaryLabel: `${k.starter_points.toFixed(1)} st`,
    secondaryLabel: `Kept Rd ${k.kept_round} (#${k.kept_overall_pick})`,
    contextTag: `Kept Rd ${k.kept_round} (#${k.kept_overall_pick})`,
    starterPoints: k.starter_points,
    benchPoints: k.bench_points,
    totalPoints: k.total_points,
    playoffPoints: k.playoff_starter_points,
    weeksStarted: k.weeks_started,
    benchWeeks: k.bench_weeks,
    highWeek: k.high_week,
    highWeekPoints: k.high_week_points,
    weeklyLog: k.weekly_log ?? [],
  };

  emit('open-player', {
    awardEyebrow: `BEST KEEPER · RD ${k.kept_round}`,
    awardTitle: 'Top Keepers',
    defaultFilter: 'all',
    winner,
    leaderboard: lb,
  });
}

function handleSelectAvatar(v: AvatarVanishAccolade) {
  const lb = (v.leaderboard ?? []).map(mapAvatarEntry);
  const winner = lb[0] ?? mapAvatarEntry({ rank: 1, ...v });

  emit('open-player', {
    awardEyebrow: 'AVATAR · PLAYOFFS',
    awardTitle: 'Top Playoff Disappearances',
    isAvatarVanish: true,
    defaultFilter: 'all',
    winner,
    leaderboard: lb,
  });
}

function handleSelectFleece(fleece: BiggestFleeceAccolade) {
  if (fleece.trade_detail) {
    emit('open-trade', fleece.trade_detail);
  }
}
</script>

<template>
  <section v-if="hasAnyAccolades" id="trophy-accolades" class="space-y-8 scroll-mt-20">
    <!-- Unified Seasonal Accolades Section -->
    <div v-if="hasUnifiedAccolades" class="space-y-3.5">
      <div class="pb-3 border-b border-slate-800/80">
        <span class="text-[10px] font-mono font-bold uppercase tracking-[0.18em] text-amber-400 block">
          SEASON ALMANAC
        </span>
        <h2 class="text-lg sm:text-xl font-black text-white tracking-tight mt-0.5">
          {{ accolades.season_year }} League Accolades
        </h2>
      </div>

      <!-- Lamar Jackson Award (Most PF) + Most Bounties -->
      <div
        v-if="accolades.most_points_for || accolades.most_bounties"
        class="grid grid-cols-1 lg:grid-cols-2 gap-3.5"
      >
        <ScoringChampCard
          v-if="accolades.most_points_for"
          :points-for="accolades.most_points_for"
          :season-year="accolades.season_year"
          @select="emit('open-points', accolades.most_points_for!)"
        />
        <BountyMvpCard
          v-if="accolades.most_bounties"
          :bounties="accolades.most_bounties"
          :season-year="accolades.season_year"
          @select="emit('open-bounties', accolades.most_bounties!)"
        />
      </div>

      <!-- Biggest Upset + Avatar: The Last Airbender -->
      <div
        v-if="accolades.biggest_upset || accolades.avatar_last_airbender"
        class="grid grid-cols-1 gap-3.5"
        :class="accolades.biggest_upset && accolades.avatar_last_airbender ? 'lg:grid-cols-2' : ''"
      >
        <BiggestUpsetCard
          v-if="accolades.biggest_upset"
          :upset="accolades.biggest_upset"
          @select="emit('open-upset', accolades.biggest_upset!)"
        />
        <AvatarVanishCard
          v-if="accolades.avatar_last_airbender"
          :vanish="accolades.avatar_last_airbender"
          @select="handleSelectAvatar(accolades.avatar_last_airbender!)"
        />
      </div>

      <!-- Luckiest & Unluckiest Teams (Regular Season vs Median) -->
      <SeasonLuckPairGrid
        v-if="hasLuck"
        :luckiest="accolades.luckiest_team"
        :unluckiest="accolades.unluckiest_team"
        @select="(acc, mode) => emit('open-luck', acc, mode)"
      />

      <!-- Waiver Wire & Bench Warmers -->
      <WaiverBenchPairGrid
        v-if="hasWaiverOrBench"
        :best-waiver="accolades.best_waiver_pickup"
        :best-non-qb-waiver="accolades.best_non_qb_waiver_pickup"
        :best-bench-warmer="accolades.best_bench_warmer"
        :best-non-qb-bench-warmer="accolades.best_non_qb_bench_warmer"
        @select-waiver="handleSelectWaiver"
        @select-bench="handleSelectBench"
      />

      <!-- Keepers, Trades, Least Active, The Taco Award & Best Loser -->
      <FrontOfficeAwardsGrid
        v-if="hasFrontOffice"
        :best-keeper="accolades.best_keeper"
        :biggest-fleece="accolades.biggest_fleece"
        :least-active="accolades.least_active_manager"
        :taco-award="accolades.taco_award"
        :best-loser="accolades.best_loser"
        @select-keeper="handleSelectKeeper"
        @select-fleece="handleSelectFleece"
        @select-activity="emit('open-activity', $event)"
        @select-taco="emit('open-taco', $event)"
        @select-best-loser="emit('open-best-loser', $event)"
      />

      <!-- Worst Manager Week -->
      <WorstManagerWeekCard
        v-if="accolades.worst_manager_week"
        :fumble="accolades.worst_manager_week"
        @select="emit('open-worst-week', accolades.worst_manager_week!)"
      />
    </div>

    <!-- All-League First Team (Positional MVPs — Dedicated Section at Bottom) -->
    <div
      v-if="accolades.positional_mvps.length > 0"
      id="all-league"
      class="scroll-mt-20"
      :class="hasUnifiedAccolades ? 'pt-6 border-t border-slate-800/80' : ''"
    >
      <PositionalMvpsGrid
        :mvps="accolades.positional_mvps"
        :season-year="accolades.season_year"
        @select-player="handleSelectPositionalMvp"
      />
    </div>
  </section>
</template>
