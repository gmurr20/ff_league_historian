// ==========================================
// 1. Health & Meta
// ==========================================

export interface HealthResponse {
  status: "ok" | "degraded" | "error";
  database: "connected" | "disconnected";
  timestamp: string; // ISO 8601
}

export interface SeasonMeta {
  season_year: number;
  is_active: boolean;
  is_completed: boolean;
  regular_season_weeks: number;
  current_week: number;
  has_transaction_data: boolean;
  has_boxscore_data: boolean;
}

export interface ManagerMeta {
  id: number;
  espn_member_id: string;
  display_name: string;
  avatar_url: string | null;
  is_active: boolean;
}

export interface SyncStatus {
  last_backfill_at: string | null;
  last_weekly_sync_at: string | null;
  last_sync_status: string | null;
  last_live_sync_at?: string | null;
}

export type SyncStatusMeta = SyncStatus;
export type LastSyncSummary = SyncStatus;

export interface MetaResponse {
  league_name: string;
  current_season: number | null;
  available_seasons: SeasonMeta[];
  managers: ManagerMeta[];
  last_sync: SyncStatus;
}

// ==========================================
// 2. Earnings Leaderboard
// ==========================================

export type TrophyType = "CHAMPION" | "RUNNER_UP" | "THIRD_PLACE" | null;

export interface ManagerBountyReceipt {
  week: number;
  entry_type: string;
  amount: number;
  points: number;
  description: string;
}

export interface ManagerSideBetReceipt {
  bet_id: number;
  season_year: number;
  week: number;
  title: string;
  opponent_label: string;
  spread_applied: number;
  team_side_points: number;
  opponent_side_points: number;
  result: "WIN" | "LOSS" | "PUSH";
  amount: number; // +stake_amount on WIN, -stake_amount on LOSS, 0 on PUSH
}

export interface ManagerSeasonBreakdown {
  season_year: number;
  team_name: string;
  logo_url: string | null;
  weekly_earnings: number;
  podium_earnings: number;
  points_title_cash: number;
  total_earnings: number;
  weekly_wins: number;
  weekly_ties: number;
  weekly_wins_cash: number;
  weekly_bonus_cash: number;
  weekly_high_scores: number;
  weekly_high_score_losses: number;
  bounty_receipts: ManagerBountyReceipt[];
  side_bets_cash?: number;
  side_bets_wins?: number;
  side_bets_losses?: number;
  side_bets_pushes?: number;
  side_bet_receipts?: ManagerSideBetReceipt[];
  final_standing: number | null;
  trophy: TrophyType;
}

export type SeasonEarningsBreakdown = ManagerSeasonBreakdown;

export interface EarningsLeaderboardEntry {
  rank: number;
  is_active: boolean;
  manager_id: number;
  display_name: string;
  team_name: string;
  avatar_url: string | null;
  total_earnings: number;
  weekly_earnings: number;
  podium_earnings: number;
  points_title_cash: number;
  weekly_wins_count: number;
  weekly_ties_count: number;
  weekly_wins_cash: number;
  weekly_bonus_cash: number;
  weekly_high_scores_count: number;
  weekly_high_score_losses_count: number;
  bounty_receipts: ManagerBountyReceipt[];
  side_bets_cash?: number;
  side_bets_wins_count?: number;
  side_bets_losses_count?: number;
  side_bets_pushes_count?: number;
  side_bet_receipts?: ManagerSideBetReceipt[];
  championships: number;
  championship_years: number[];
  is_defending_champion: boolean;
  runner_ups: number;
  third_places: number;
  seasons_played: number;
  season_breakdown: ManagerSeasonBreakdown[];
}

export type ManagerEarningsRow = EarningsLeaderboardEntry;

export interface WeeklyNuancedPayoutEntry {
  week: number;
  high_score_team_name: string;
  high_score_manager_name: string;
  high_score_avatar_url: string | null;
  high_score_points: number;
  high_score_amount: number;
  high_score_is_tie: boolean;
  high_loser_team_name: string;
  high_loser_manager_name: string;
  high_loser_avatar_url: string | null;
  high_loser_points: number;
  high_loser_amount: number;
  high_loser_is_tie: boolean;
}

export interface RegularSeasonPointsWinner {
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  avatar_url: string | null;
  points: number;
  amount: number;
  is_tie: boolean;
  description: string;
}

export interface EarningsLeaderboardResponse {
  season_filter: number | null;
  weekly_win_value: number;
  leaderboard: EarningsLeaderboardEntry[];
  weekly_nuanced_payouts: WeeklyNuancedPayoutEntry[];
  regular_season_points_winner: RegularSeasonPointsWinner | null;
}

// ==========================================
// 3. Standings & Performance
// ==========================================

export interface WeeklyStandingPoint {
  week: number;
  standings_rank: number;
  power_rank: number;
  wins: number;
  losses: number;
  ties: number;
  points_for: number;
  weekly_score: number;
  all_play_wins: number;
  all_play_losses: number;
  all_play_ties: number;
  all_play_win_pct: number;
  opponent_team_id: number | null;
  opponent_team_name: string | null;
  opponent_team_abbrev: string | null;
  opponent_logo_url: string | null;
  opponent_manager_name: string | null;
  opponent_score: number | null;
  result: "WIN" | "LOSS" | "TIE" | "BYE" | null;
  is_home: boolean | null;
}

export interface StandingEntry {
  rank: number;
  power_rank: number;
  team_id: number;
  team_name: string;
  team_abbrev: string | null;
  logo_url: string | null;
  manager_id: number;
  manager_name: string;
  co_manager_name: string | null;
  is_active: boolean;
  wins: number;
  losses: number;
  ties: number;
  points_for: number;
  points_against: number;
  streak_type: string | null;
  streak_length: number;
  playoff_seed: number | null;
  final_standing: number | null;
  all_play_wins: number;
  all_play_losses: number;
  all_play_ties: number;
  all_play_win_pct: number;
  median_wins: number;
  median_losses: number;
  median_ties: number;
  luck_index: number;
  optimal_points_for: number;
  bench_points: number;
  lineup_efficiency: number;
  weekly_earnings: number;
  podium_earnings: number;
  total_earnings: number;
  faab_remaining: number;
  championships: number;
  championship_years: number[];
  runner_ups: number;
  runner_up_years: number[];
  third_places: number;
  third_place_years: number[];
  scoring_champs: number;
  scoring_champ_years: number[];
  is_defending_champion: boolean;
  weekly_history: WeeklyStandingPoint[];
}

export type StandingRow = StandingEntry;

export interface BracketTeamRef {
  team_id: number;
  team_name: string;
  team_abbrev: string | null;
  logo_url: string | null;
  manager_id: number;
  manager_name: string;
  playoff_seed: number | null;
  final_standing: number | null;
}

export interface PlayoffMatchupItem {
  id: number;
  week: number;
  matchup_type: string;
  round_label: string;
  home_team: BracketTeamRef;
  away_team: BracketTeamRef | null;
  home_score: number;
  away_score: number;
  winner_team_id: number | null;
  is_completed: boolean;
  is_bye: boolean;
}

export interface PlayoffRound {
  week: number;
  round_label: string;
  winners_bracket: PlayoffMatchupItem[];
  consolation: PlayoffMatchupItem[];
}

export interface PlayoffBracket {
  season_year: number;
  is_available: boolean;
  championship_round_week: number;
  rounds: PlayoffRound[];
  champion: BracketTeamRef | null;
  runner_up: BracketTeamRef | null;
  third_place: BracketTeamRef | null;
}

export interface StandingsResponse {
  season_year: number | null;
  is_active: boolean;
  is_completed: boolean;
  current_week: number;
  regular_season_weeks: number;
  playoff_team_count: number;
  defending_champion_manager_id: number | null;
  defending_champion_team_id: number | null;
  playoff_bracket: PlayoffBracket | null;
  standings: StandingEntry[];
}

// ==========================================
// 4. Hall of Fame & Legends
// ==========================================

export interface HallOfFameBanner {
  season_year: number;
  team_id: number;
  team_name: string;
  team_abbrev: string;
  logo_url: string | null;
  manager_id: number;
  manager_name: string;
  avatar_url: string | null;
  co_manager_id: number | null;
  co_manager_name: string | null;
  wins: number;
  losses: number;
  ties: number;
  points_for: number;
  points_against: number;
  regular_season_finish: string;
  championship_score: number;
  runner_up_team_id: number | null;
  runner_up_team_name: string;
  runner_up_manager_name: string | null;
  runner_up_score: number;
  margin_of_victory: number;
  total_earnings: number;
  payout_amount: number;
}

export interface ChampionshipMatchupDetail {
  week: number;
  weeks: number[];
  matchup_id: number | null;
  champion_team_id: number;
  champion_team_name: string;
  champion_manager_name: string;
  champion_logo_url: string | null;
  champion_score: number;
  champion_projected_score: number;
  champion_bench_points: number;
  champion_starters: TrophyLineupPlayer[];
  champion_bench: TrophyLineupPlayer[];
  winning_score: number;
  runner_up_team_id: number | null;
  runner_up_team_name: string;
  runner_up_manager_name: string | null;
  runner_up_logo_url: string | null;
  runner_up_score: number;
  runner_up_projected_score: number;
  runner_up_bench_points: number;
  runner_up_starters: TrophyLineupPlayer[];
  runner_up_bench: TrophyLineupPlayer[];
  margin: number;
  margin_of_victory: number;
}

export interface HallOfFameHeroPlayer {
  rank: number;
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
  slot_position: string;
  fantasy_points: number;
  projected_points: number;
  stats_summary: string;
  role_title: string;
  pct_of_team_points: number;
}

export interface FeaturedChampion {
  season_year: number;
  team_id: number;
  team_name: string;
  team_abbrev: string;
  logo_url: string | null;
  manager_id: number;
  manager_name: string;
  avatar_url: string | null;
  co_manager_id: number | null;
  co_manager_name: string | null;
  regular_season_finish: string;
  hall_of_fame_number: number;
  record: string;
  total_earnings: number;
  championship_matchup: ChampionshipMatchupDetail;
  top_players: HallOfFameHeroPlayer[];
}

export interface TrophyBountyReceipt {
  week: number;
  entry_type: string;
  points: number;
  amount: number;
  opponent_team_name: string | null;
  result: "WIN" | "LOSS" | "TIE" | null;
}

export interface MostBountiesAccolade {
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  total_bounties: number;
  high_score_bounties: number;
  high_score_loss_bounties: number;
  total_bounty_cash: number;
  points_for: number;
  bounty_receipts: TrophyBountyReceipt[];
}

export interface TeamWeeklyScoreEntry {
  week: number;
  points: number;
  league_rank: number;
  opponent_team_name: string | null;
  opponent_points: number | null;
  result: "WIN" | "LOSS" | "TIE" | "BYE" | null;
  is_playoff: boolean;
  was_weekly_high_score: boolean;
}

export interface MostPointsForAccolade {
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  points_for: number;
  ppg: number;
  weeks_played: number;
  wins: number;
  losses: number;
  ties: number;
  final_standing: number | null;
  high_week: number;
  high_week_points: number;
  low_week: number;
  low_week_points: number;
  payout_amount: number;
  weekly_scores: TeamWeeklyScoreEntry[];
}

export type PlayerWeeklyLogStatus = "START" | "BENCH" | "IR" | "BYE";

export interface PlayerWeeklyLogEntry {
  week: number;
  team_id: number;
  team_name: string;
  slot_position: string;
  status: PlayerWeeklyLogStatus;
  is_starter: boolean;
  is_playoff: boolean;
  actual_points: number;
  projected_points: number;
  is_acquisition_week: boolean;
}

export interface TrophyLineupPlayer {
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
  slot_position: string;
  is_starter: boolean;
  actual_points: number;
  projected_points: number;
  is_optimal?: boolean;
}

export interface AccoladeLeaderboardEntry {
  rank: number;
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
  manager_id: number | null;
  manager_name: string;
  team_id: number | null;
  team_name: string;
  logo_url: string | null;
  primary_value: number;
  primary_label: string;
  secondary_label: string;
  starter_points: number;
  bench_points: number;
  total_points: number;
  weeks_started: number;
  bench_weeks: number;
  playoff_points: number;
  high_week: number;
  high_week_points: number;
  acquisition_label: string | null;
  weekly_log: PlayerWeeklyLogEntry[];
}

export interface BestWaiverPickupAccolade {
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
  team_id: number;
  team_name: string;
  manager_id: number;
  manager_name: string;
  team_logo_url: string | null;
  acquisition_type: string;
  acquisition_week: number;
  faab_spent: number;
  starter_points: number;
  playoff_starter_points: number;
  playoff_bonus_points: number;
  bench_points: number;
  weighted_score: number;
  weeks_started: number;
  bench_weeks: number;
  high_week: number;
  high_week_points: number;
  ppg_started: number;
  weekly_log: PlayerWeeklyLogEntry[];
  leaderboard: AccoladeLeaderboardEntry[];
}

export interface ManagerActivityEntry {
  rank: number;
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  total_moves: number;
  waiver_claims: number;
  free_agent_adds: number;
  trades_completed: number;
  drops: number;
  faab_spent: number;
  faab_remaining: number;
  activity_score: number;
  wins: number;
  losses: number;
  ties: number;
  final_standing: number | null;
  points_for: number;
}

export interface LeastActiveManagerAccolade {
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  wins: number;
  losses: number;
  ties: number;
  final_standing: number | null;
  points_for: number;
  trades_count: number;
  waiver_pickups: number;
  free_agent_pickups: number;
  drops: number;
  total_moves: number;
  faab_budget: number;
  faab_spent: number;
  faab_remaining: number;
  activity_score: number;
  league_avg_activity_score: number;
  formula_note: string;
  leaderboard: ManagerActivityEntry[];
}

export interface FleeceAssetSummary {
  player_id: number;
  full_name: string;
  default_position: string;
  headshot_url: string | null;
  asset_type: string;
  starter_points: number;
  trade_score: number;
}

export interface BiggestFleeceAccolade {
  trade_id: number;
  week: number | null;
  winner_team_id: number;
  winner_team_name: string;
  winner_manager_id: number;
  winner_manager_name: string;
  winner_logo_url: string | null;
  winner_grade: string;
  winner_score: number;
  winner_starter_points: number;
  winner_assets: FleeceAssetSummary[];
  loser_team_id: number;
  loser_team_name: string;
  loser_manager_id: number;
  loser_manager_name: string;
  loser_logo_url: string | null;
  loser_grade: string;
  loser_score: number;
  loser_starter_points: number;
  loser_assets: FleeceAssetSummary[];
  score_differential: number;
  point_differential: number;
  total_points_involved: number;
  verdict_label: string;
  trade_detail: TradeDetail;
}

export interface PositionalMvpAccolade {
  position: string;
  player_id: number;
  full_name: string;
  pro_team: string;
  headshot_url: string | null;
  primary_team_id: number | null;
  primary_team_name: string;
  primary_manager_name: string;
  primary_team_logo_url: string | null;
  weighted_score: number;
  total_points: number;
  starter_points: number;
  playoff_points: number;
  playoff_starter_points: number;
  playoff_bonus_points: number;
  bench_points: number;
  games_played: number;
  weeks_started: number;
  bench_weeks: number;
  high_week: number;
  high_week_points: number;
  ppg: number;
  weekly_log: PlayerWeeklyLogEntry[];
  leaderboard: AccoladeLeaderboardEntry[];
}

export type WorstWeekLineupPlayer = TrophyLineupPlayer;

export interface WorstManagerWeekAccolade {
  week: number;
  is_playoff: boolean;
  team_id: number;
  team_name: string;
  manager_id: number;
  manager_name: string;
  logo_url: string | null;
  actual_score: number;
  optimal_score: number;
  starter_pct: number;
  points_left_on_bench: number;
  opponent_team_name: string;
  opponent_score: number;
  did_lose: boolean;
  would_have_won: boolean;
  starters: TrophyLineupPlayer[];
  bench: TrophyLineupPlayer[];
}

export interface BestBenchWarmerAccolade {
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
  primary_team_id: number | null;
  primary_team_name: string;
  primary_manager_name: string;
  primary_team_logo_url: string | null;
  bench_points: number;
  starter_points: number;
  weeks_started: number;
  bench_weeks: number;
  best_bench_week: number;
  best_bench_week_points: number;
  high_week: number;
  high_week_points: number;
  weekly_log: PlayerWeeklyLogEntry[];
  leaderboard: AccoladeLeaderboardEntry[];
}

export interface BestKeeperAccolade {
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
  team_id: number;
  team_name: string;
  manager_id: number;
  manager_name: string;
  team_logo_url: string | null;
  kept_round: number;
  kept_overall_pick: number;
  total_points: number;
  starter_points: number;
  playoff_starter_points: number;
  playoff_bonus_points: number;
  bench_points: number;
  weighted_score: number;
  weeks_started: number;
  bench_weeks: number;
  high_week: number;
  high_week_points: number;
  ppg: number;
  weekly_log: PlayerWeeklyLogEntry[];
  leaderboard: AccoladeLeaderboardEntry[];
}

export interface AvatarVanishLeaderboardEntry {
  rank: number;
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
  slot_position: string;
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  week: number;
  playoff_round_label: string;
  projected_points: number;
  actual_points: number;
  points_shortfall: number;
  team_score: number;
  opponent_team_name: string;
  opponent_score: number;
  loss_margin: number;
  weekly_log: PlayerWeeklyLogEntry[];
}

export interface AvatarVanishAccolade {
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
  slot_position: string;
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  week: number;
  playoff_round_label: string;
  projected_points: number;
  actual_points: number;
  points_shortfall: number;
  team_score: number;
  opponent_team_name: string;
  opponent_score: number;
  loss_margin: number;
  weekly_log: PlayerWeeklyLogEntry[];
  leaderboard: AvatarVanishLeaderboardEntry[];
}

export interface BiggestUpsetAccolade {
  matchup_id: number;
  week: number;
  is_playoff: boolean;
  matchup_type: string;
  underdog_team_id: number;
  underdog_team_name: string;
  underdog_manager_id: number;
  underdog_manager_name: string;
  underdog_logo_url: string | null;
  underdog_projected: number;
  underdog_actual: number;
  underdog_bench_points: number;
  underdog_starters: TrophyLineupPlayer[];
  underdog_bench: TrophyLineupPlayer[];
  favorite_team_id: number;
  favorite_team_name: string;
  favorite_manager_id: number;
  favorite_manager_name: string;
  favorite_logo_url: string | null;
  favorite_projected: number;
  favorite_actual: number;
  favorite_bench_points: number;
  favorite_starters: TrophyLineupPlayer[];
  favorite_bench: TrophyLineupPlayer[];
  projection_deficit: number;
  actual_margin: number;
  total_swing: number;
  top_hero_name: string | null;
  top_hero_position: string | null;
  top_hero_points: number | null;
  top_hero_headshot_url: string | null;
}

export type TacoIncidentReason =
  | "EMPTY_SLOT"
  | "OUT"
  | "IR"
  | "SUSP"
  | "BYE"
  | "INACTIVE";

export interface TacoIncident {
  week: number;
  is_playoff: boolean;
  player_id: number | null;
  player_name: string;
  default_position: string;
  headshot_url: string | null;
  slot_position: string;
  reason: TacoIncidentReason;
  reason_label: string;
  projected_points: number;
  actual_points: number;
  opponent_team_name: string | null;
  team_score: number;
  opponent_score: number | null;
  result: "WIN" | "LOSS" | "TIE" | null;
}

export interface TacoLeaderboardEntry {
  rank: number;
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  total_incidents: number;
  weeks_affected: number;
  empty_slots: number;
  out_ir_starts: number;
  bye_inactive_starts: number;
  losses_with_taco: number;
  wins: number;
  losses: number;
  ties: number;
  final_standing: number | null;
  incidents: TacoIncident[];
}

export interface TacoAwardAccolade {
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  total_incidents: number;
  weeks_affected: number;
  empty_slots: number;
  out_ir_starts: number;
  bye_inactive_starts: number;
  losses_with_taco: number;
  wins: number;
  losses: number;
  ties: number;
  final_standing: number | null;
  incidents: TacoIncident[];
  leaderboard: TacoLeaderboardEntry[];
}

export interface BestLoserReceipt {
  week: number;
  points: number;
  opponent_team_name: string | null;
  opponent_points: number | null;
  loss_margin: number | null;
  amount: number;
}

export interface BestLoserLeaderboardEntry {
  rank: number;
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  high_loss_count: number;
  total_cash_won: number;
  avg_loss_points: number;
  highest_loss_week: number;
  highest_loss_points: number;
  wins: number;
  losses: number;
  ties: number;
  final_standing: number | null;
  receipts: BestLoserReceipt[];
}

export interface BestLoserAccolade {
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  high_loss_count: number;
  total_cash_won: number;
  avg_loss_points: number;
  highest_loss_week: number;
  highest_loss_points: number;
  wins: number;
  losses: number;
  ties: number;
  final_standing: number | null;
  receipts: BestLoserReceipt[];
  leaderboard: BestLoserLeaderboardEntry[];
}

export interface TeamLuckWeekEntry {
  week: number;
  score: number;
  median_score: number;
  opponent_team_name: string | null;
  opponent_score: number | null;
  actual_result: "WIN" | "LOSS" | "TIE";
  median_result: "WIN" | "LOSS" | "TIE";
  is_lucky_win: boolean;
  is_unlucky_loss: boolean;
}

export interface TeamLuckEntry {
  rank: number;
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  actual_wins: number;
  actual_losses: number;
  actual_ties: number;
  median_wins: number;
  median_losses: number;
  median_ties: number;
  actual_win_pct: number;
  median_win_pct: number;
  luck_wins_delta: number;
  luck_pct_delta: number;
  lucky_wins: number;
  unlucky_losses: number;
  points_for: number;
  final_standing: number | null;
  weekly_breakdown: TeamLuckWeekEntry[];
}

export interface SeasonLuckAccolade {
  manager_id: number;
  manager_name: string;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  actual_wins: number;
  actual_losses: number;
  actual_ties: number;
  median_wins: number;
  median_losses: number;
  median_ties: number;
  actual_win_pct: number;
  median_win_pct: number;
  luck_wins_delta: number;
  luck_pct_delta: number;
  lucky_wins: number;
  unlucky_losses: number;
  points_for: number;
  final_standing: number | null;
  weekly_breakdown: TeamLuckWeekEntry[];
  leaderboard: TeamLuckEntry[];
}

export interface SeasonAccolades {
  season_year: number;
  is_in_progress: boolean;
  most_bounties: MostBountiesAccolade | null;
  most_points_for: MostPointsForAccolade | null;
  best_waiver_pickup: BestWaiverPickupAccolade | null;
  best_non_qb_waiver_pickup: BestWaiverPickupAccolade | null;
  least_active_manager: LeastActiveManagerAccolade | null;
  biggest_fleece: BiggestFleeceAccolade | null;
  positional_mvps: PositionalMvpAccolade[];
  worst_manager_week: WorstManagerWeekAccolade | null;
  best_bench_warmer: BestBenchWarmerAccolade | null;
  best_non_qb_bench_warmer: BestBenchWarmerAccolade | null;
  best_keeper: BestKeeperAccolade | null;
  biggest_upset: BiggestUpsetAccolade | null;
  avatar_last_airbender: AvatarVanishAccolade | null;
  taco_award: TacoAwardAccolade | null;
  best_loser: BestLoserAccolade | null;
  luckiest_team: SeasonLuckAccolade | null;
  unluckiest_team: SeasonLuckAccolade | null;
}

export interface ChampionshipPendingTeam {
  team_id: number;
  team_name: string;
  team_abbrev: string;
  manager_id: number;
  manager_name: string;
  logo_url: string | null;
  playoff_seed: number | null;
  wins: number;
  losses: number;
  ties: number;
  score: number;
  projected_score: number;
}

export interface ChampionshipPendingMatchup {
  season_year: number;
  week: number;
  weeks: number[];
  matchup_id: number | null;
  team_a: ChampionshipPendingTeam;
  team_b: ChampionshipPendingTeam;
}

export interface HallOfFameResponse {
  reigning_champion_year: number;
  selected_season: number | null;
  available_seasons: number[];
  banners: HallOfFameBanner[];
  featured_champion: FeaturedChampion | null;
  championship_pending: ChampionshipPendingMatchup | null;
  season_accolades: SeasonAccolades | null;
}

// ==========================================
// 5. Trades & Realized Value (3-Pillar Model)
// ==========================================

export type TradeGrade =
  | "A+"
  | "A"
  | "A-"
  | "B+"
  | "B"
  | "B-"
  | "C+"
  | "C"
  | "D"
  | "F"
  | "INC";

export type TradePickState = "PRE_DRAFT" | "DRAFTED_PENDING" | "RESOLVED";

export interface TradeTimelineEvent {
  week: number;
  player_id: number;
  player_name: string;
  team_id: number;
  team_name: string;
  event_type: "INJURY_IR" | "INJURY_OUT" | "BIG_GAME" | "BENCH_BOOM" | "FLIPPED" | "TRADE_EXECUTED";
  severity: "info" | "warning" | "danger" | "success";
  title: string;
  description: string;
}

export interface TradeWeeklyTrajectoryPoint {
  week: number;
  is_playoff_week: boolean;
  side_a_starter_points: number;
  side_a_bench_points: number;
  side_a_cumulative_starter_points: number;
  side_a_cumulative_total_points: number;
  side_a_cumulative_score: number;
  side_b_starter_points: number;
  side_b_bench_points: number;
  side_b_cumulative_starter_points: number;
  side_b_cumulative_total_points: number;
  side_b_cumulative_score: number;
  cumulative_score_differential: number;
  leading_team_id: number | null;
  events: TradeTimelineEvent[];
}

export interface TradeAssetWeeklyPoint {
  week: number;
  points: number;
  is_starter: boolean;
  is_playoff_game: boolean;
  playoff_bonus_points: number;
  slot_position: string;
  on_acquiring_team: boolean;
  team_name: string | null;
  injury_status: string | null;
  is_injured: boolean;
}

export interface TradePlayerAsset {
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
  asset_type: "PLAYER" | "PICK";
  post_trade_starter_points: number;
  post_trade_playoff_starter_points: number;
  post_trade_playoff_bonus_points: number;
  post_trade_weeks_started: number;
  post_trade_total_points: number;
  post_trade_bench_points: number;
  post_trade_weeks_played: number;
  base_points: number;
  ros_positional_rank: number | null;
  ros_rank_label: string | null;
  ros_rank_tier: string | null;
  ros_rank_multiplier: number;
  injured_post_trade: boolean;
  dropped_post_trade: boolean;
  flipped_chain_label: string | null;
  pick_season: number | null;
  pick_round: number | null;
  pick_number: number | null;
  pick_round_value: number;
  pick_state: TradePickState | null;
  original_team_id: number | null;
  original_team_name: string | null;
  original_manager_name: string | null;
  drafted_player_id: number | null;
  drafted_player_name: string | null;
  drafted_player_position: string | null;
  drafted_player_headshot_url: string | null;
  drafted_player_points: number;
  trade_score: number;
  weekly_breakdown: TradeAssetWeeklyPoint[];
}

export interface TradeSide {
  team_id: number;
  team_name: string;
  logo_url: string | null;
  manager_id: number;
  manager_name: string;
  assets_received: TradePlayerAsset[];
  faab_received: number;
  faab_value: number;
  total_starter_points_gained: number;
  total_playoff_bonus_points: number;
  total_ros_points_gained: number;
  total_bench_points_gained: number;
  waiver_slot_credit: number;
  total_pick_value_gained: number;
  total_trade_score: number;
  grade: TradeGrade;
}

export interface TradeDetail {
  trade_id: number;
  season_year: number;
  week: number | null;
  executed_at: string | null;
  espn_transaction_id: string;
  sides: TradeSide[];
  winner_manager_id: number | null;
  point_differential: number;
  score_differential: number;
  scored_weeks_count: number;
  verdict_label: string;
  grade_summary: string;
  is_projected: boolean;
  weekly_trajectory: TradeWeeklyTrajectoryPoint[];
  timeline_events: TradeTimelineEvent[];
}

export interface TopTradePartner {
  manager_a_id: number;
  manager_a_name: string;
  manager_a_team_name: string;
  manager_a_avatar_url: string | null;
  manager_b_id: number;
  manager_b_name: string;
  manager_b_team_name: string;
  manager_b_avatar_url: string | null;
  trade_count: number;
  total_assets_exchanged: number;
  total_trade_score_volume: number;
  net_winner_manager_id: number | null;
  net_score_differential: number;
  net_starter_points_differential: number;
}

export interface ActiveTrader {
  manager_id: number;
  display_name: string;
  team_name: string;
  avatar_url: string | null;
  is_active: boolean;
  total_trades: number;
  graded_trades: number;
  trades_won: number;
  trades_lost: number;
  trades_tied: number;
  win_rate: number;
  players_acquired: number;
  players_traded_away: number;
  picks_acquired: number;
  picks_traded_away: number;
  faab_net: number;
  net_starter_points_gained: number;
  net_ros_points_gained: number;
  net_trade_value: number;
  total_trade_volume: number;
  overall_grade: TradeGrade;
  best_trade_id: number | null;
  best_trade_margin: number | null;
  worst_trade_id: number | null;
  worst_trade_margin: number | null;
  executed_waivers: number;
  free_agent_adds: number;
}

export interface TradesTrendsResponse {
  season_filter: number | null;
  has_transaction_data: boolean;
  top_partners: TopTradePartner[];
  active_traders: ActiveTrader[];
  trades: TradeDetail[];
}

export interface TradeAdminDraftPickInput {
  season_year?: number;
  round: number;
  pick_number?: number | null;
  original_team_id?: number | null;
  original_espn_team_id?: number | null;
}

export interface TradeAdminSideInput {
  team_id: number;
  player_ids: number[];
  draft_picks: TradeAdminDraftPickInput[];
  faab_received: number;
}

export interface TradeAdminUpdatePayload {
  week: number | null;
  sides: TradeAdminSideInput[];
}

export interface TradeAdminCreatePayload {
  season_year: number;
  week: number;
  sides: TradeAdminSideInput[];
}

export interface TradeAdminTeamOption {
  team_id: number;
  season_year: number;
  team_name: string;
  manager_id: number;
  manager_name: string;
  logo_url: string | null;
}

export interface TradeAdminPlayerOption {
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
}

export interface TradeAdminOptionsResponse {
  seasons: number[];
  teams: TradeAdminTeamOption[];
  players: TradeAdminPlayerOption[];
  deleted_trades: TradeDetail[];
}

// ==========================================
// 6. Transactions & FAAB Bidding Wars
// ==========================================

export interface ManagerEfficiency {
  manager_id: number;
  display_name: string;
  team_name: string;
  logo_url: string | null;
  faab_budget: number;
  faab_spent: number;
  faab_remaining: number;
  executed_waivers: number;
  failed_waivers: number;
  waiver_success_rate: number;
  free_agent_adds: number;
  drops: number;
  total_starter_points_from_waivers: number;
  points_per_faab_dollar: number | null;
}

export type ManagerWaiverEfficiency = ManagerEfficiency;

export interface FailureReasonCount {
  reason: string;
  count: number;
}

export interface TransactionPlayerRef {
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
}

export interface WinningBidder {
  team_id: number;
  team_name: string;
  logo_url: string | null;
  manager_id: number;
  manager_name: string;
  bid_amount: number;
  post_claim_starter_points: number;
}

export interface LosingBid {
  transaction_id: number;
  team_id: number;
  team_name: string;
  logo_url: string | null;
  manager_id: number;
  manager_name: string;
  bid_amount: number;
  failure_reason: string;
  waiver_priority: number | null;
}

export type BiddingWarLosingBid = LosingBid;

export interface BiddingWar {
  winning_transaction_id: number;
  espn_transaction_id: string;
  season_year: number;
  week: number | null;
  executed_at: string | null;
  player: TransactionPlayerRef;
  winner: WinningBidder;
  losing_bids: LosingBid[];
}

export type BiddingWarReceipt = BiddingWar;

export interface TransactionItem {
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
  item_type: "ADD" | "DROP" | "TRADE";
  from_team_id?: number | null;
  to_team_id?: number | null;
  from_team_name?: string | null;
  to_team_name?: string | null;
  from_manager_id?: number | null;
  to_manager_id?: number | null;
  from_manager_name?: string | null;
  to_manager_name?: string | null;
}

export type TransactionItemDetail = TransactionItem;

export interface TransactionAuditItem {
  transaction_id: number;
  espn_transaction_id: string;
  season_year: number;
  week: number | null;
  transaction_type: "FREE_AGENT" | "WAIVER" | "DROP" | "TRADE";
  status: "EXECUTED" | "FAILED" | "CANCELED" | "VETOED";
  team_id: number | null;
  team_name: string | null;
  logo_url: string | null;
  manager_id: number | null;
  manager_name: string | null;
  bid_amount: number | null;
  waiver_priority: number | null;
  failure_reason: string | null;
  executed_at: string | null;
  related_espn_transaction_id: string | null;
  items: TransactionItem[];
}

export type TransactionFeedRow = TransactionAuditItem;

export interface TransactionsSummaryResponse {
  season_year: number;
  has_transaction_data: boolean;
  manager_efficiency: ManagerEfficiency[];
  failure_reasons: FailureReasonCount[];
  bidding_wars: BiddingWar[];
  transactions: TransactionAuditItem[];
}

export interface DraftTeamRef {
  team_id: number;
  espn_team_id: number;
  team_name: string;
  manager_id: number;
  manager_name: string;
  logo_url: string | null;
}

export interface FutureDraftPickTradeInfo {
  transaction_id: number;
  espn_transaction_id: string;
  week: number | null;
  executed_at: string | null;
  from_team: DraftTeamRef | null;
  to_team: DraftTeamRef;
}

export interface FutureDraftPick {
  round: number;
  round_pick: number;
  projected_overall_pick: number;
  original_slot: number;
  original_team: DraftTeamRef;
  current_team: DraftTeamRef;
  is_traded: boolean;
  trade_details: FutureDraftPickTradeInfo | null;
  movement_history: DraftTeamRef[];
}

export interface FutureDraftRound {
  round: number;
  picks: FutureDraftPick[];
}

export interface FutureDraftRosterPlayer {
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string | null;
  headshot_url: string | null;
  slot_position: string;
  is_starter: boolean;
  ppg: number;
  total_points: number;
  positional_rank: number | null;
  tier: number;
  tier_label: string | null;
}

export interface FutureDraftTeamSummary {
  team_id: number;
  espn_team_id: number;
  team_name: string;
  manager_id: number;
  manager_name: string;
  logo_url: string | null;
  provisional_slot: number;
  record: string;
  points_for: number;
  total_picks: number;
  net_picks: number;
  picks_held: FutureDraftPick[];
  picks_traded_away: FutureDraftPick[];
  picks_acquired: FutureDraftPick[];
  roster_players?: FutureDraftRosterPlayer[];
}

export interface FutureDraftTradeLogEntry {
  round: number;
  projected_overall_pick: number;
  original_team: DraftTeamRef;
  from_team: DraftTeamRef | null;
  to_team: DraftTeamRef;
  week: number | null;
  executed_at: string | null;
  espn_transaction_id: string;
  trade_detail?: TradeDetail | null;
}

export interface FutureDraftData {
  season_year: number;
  reference_season_year: number;
  league_size: number;
  total_rounds: number;
  provisional_order_type: string;
  provisional_order_note: string;
  rounds: FutureDraftRound[];
  teams_summary: FutureDraftTeamSummary[];
  traded_picks_log: FutureDraftTradeLogEntry[];
  trades?: TradeDetail[];
}

export interface HistoricalDraftPlayerRef {
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
}

export interface HistoricalDraftPick {
  overall_pick: number;
  round: number;
  round_pick: number;
  bid_amount: number;
  is_keeper: boolean;
  was_traded: boolean;
  original_team: DraftTeamRef | null;
  drafting_team: DraftTeamRef;
  player: HistoricalDraftPlayerRef;
}

export interface HistoricalDraftRound {
  round: number;
  picks: HistoricalDraftPick[];
}

export interface HistoricalDraftTeamPicks {
  team_id: number;
  espn_team_id: number;
  team_name: string;
  manager_id: number;
  manager_name: string;
  logo_url: string | null;
  total_picks: number;
  keepers_count: number;
  picks: HistoricalDraftPick[];
}

export interface HistoricalDraftData {
  season_year: number;
  draft_type: string;
  draft_date: string | null;
  total_picks: number;
  total_rounds: number;
  league_size: number;
  keeper_count: number;
  picks: HistoricalDraftPick[];
  rounds: HistoricalDraftRound[];
  by_team: HistoricalDraftTeamPicks[];
}

export interface DraftsResponse {
  selected_season: number;
  available_seasons: number[];
  is_future_draft: boolean;
  league_size: number;
  total_rounds: number;
  future_draft: FutureDraftData | null;
  historical_draft: HistoricalDraftData | null;
}

// ==========================================
// 8. Side Bets & Spread Matchups
// ==========================================

export type SideBetScoringMode = "STARTERS" | "MAX_PF" | "BENCH";
export type SideBetWinner = "A" | "B" | "PUSH" | null;

export interface SideBetPlayerEntry {
  player_id: number;
  full_name: string;
  default_position: string;
  pro_team: string;
  headshot_url: string | null;
  slot_position: string;
  is_starter: boolean;
  actual_points: number;
  projected_points: number;
  injury_status: string | null;
  is_injured: boolean;
}

export interface SideBetTeamBreakdown {
  team_id: number;
  espn_team_id: number;
  team_name: string;
  team_abbrev: string | null;
  logo_url: string | null;
  manager_id: number;
  manager_name: string;
  starter_points: number;
  projected_points: number;
  bench_points: number;
  optimal_points: number;
  effective_points: number;
  starters: SideBetPlayerEntry[];
  bench: SideBetPlayerEntry[];
}

export interface SideBetSideSummary {
  side_label: "A" | "B";
  side_name: string;
  espn_team_ids: number[];
  teams: SideBetTeamBreakdown[];
  raw_points: number;
  projected_points: number;
  bench_points: number;
  spread_applied: number; // spread_side_a for Side A, -spread_side_a for Side B
  adjusted_points: number; // raw_points + spread_side_a for Side A; raw_points for Side B
  projected_adjusted_points: number;
}

export interface SideBetDetail {
  bet_id: number;
  bet_uuid: string;
  season_year: number;
  week: number;
  title: string;
  scoring_mode: SideBetScoringMode;
  spread_side_a: number;
  stake_amount: number;
  stake_description: string;
  is_completed: boolean;
  is_live: boolean;
  side_a: SideBetSideSummary;
  side_b: SideBetSideSummary;
  margin_vs_spread: number; // round(side_a.adjusted_points - side_b.raw_points, 2)
  projected_margin_vs_spread: number;
  currently_covering: SideBetWinner;
  winning_side: SideBetWinner; // Only finalized when is_completed === true, else null
}

export interface SideBetManagerStanding {
  manager_id: number;
  manager_name: string;
  team_name: string;
  avatar_url: string | null;
  bets_count: number;
  wins: number;
  losses: number;
  pushes: number;
  pending: number;
  net_earnings: number;
  total_staked: number;
}

export interface SideBetsResponse {
  season_filter: number | null;
  selected_week: number | null;
  current_week: number;
  available_weeks: number[];
  last_live_sync_at: string | null;
  bets: SideBetDetail[];
  leaderboard: SideBetManagerStanding[];
}

export interface SideBetCreatePayload {
  season_year: number;
  week: number;
  title?: string;
  side_a_name?: string;
  side_b_name?: string;
  side_a_team_ids: number[]; // Accepts internal team_id or espn_team_id
  side_b_team_ids: number[];
  spread_side_a: number;
  stake_amount?: number;
  stake_description?: string;
  scoring_mode?: SideBetScoringMode;
}

export type SideBetUpdatePayload = Partial<SideBetCreatePayload>;
