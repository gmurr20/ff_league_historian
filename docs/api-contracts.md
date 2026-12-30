# Canonical REST API Contract Specification

> **Single Source of Truth:** This document defines the canonical TypeScript interfaces and JSON payload schemas for all `/api/v1/*` endpoints. Backend services (`backend/services/`, `backend/routes/`) and Frontend clients (`frontend/src/types/api.ts`, `frontend/src/api/client.ts`) MUST adhere to these exact structures.

---

## TypeScript Definitions (`frontend/src/types/api.ts`)

```typescript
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
  amount: number;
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

export interface ChampionshipMatchupDetail {
  week: number;
  weeks: number[]; // Supports 2-week championship finals (e.g., [16, 17]) or single-week ([17])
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
  winning_score: number; // Alias of champion_score for backward compatibility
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
  margin_of_victory: number; // Alias of margin for backward compatibility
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

// The Lamar Jackson Award — Regular-Season Scoring Champion (strictly Points For; separate from MostBountiesAccolade)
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

export interface AccoladeLeaderboardEntry {
  rank: number; // 1..12 (capped at 12)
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
  rank: number; // 1 = Least Active, N = Most Active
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
  leaderboard: ManagerActivityEntry[]; // Full season activity rankings (#1 Least Active to #N Most Active)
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

// Ranked purely by total_points (regular season + playoffs, regardless of start vs bench),
// tie-broken by playoff_points. weighted_score mirrors total_points (no synthetic score).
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
  weighted_score: number; // Mirrors total_points (no synthetic weighting)
  total_points: number;
  playoff_points: number;
  starter_points: number;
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
  rank: number; // 1..12 (largest playoff shortfall first)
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

// Strategic EMPTY_SLOT occurrences in matchups the team WON (e.g., sitting a late/MNF
// starter after clinching the win) are excluded from Taco Award counting.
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
  player_id: number | null; // null for EMPTY_SLOT
  player_name: string; // e.g. "Empty RB Slot" or "Puka Nacua"
  default_position: string; // e.g. "RB", "WR", "FLEX"
  headshot_url: string | null;
  slot_position: string;
  reason: TacoIncidentReason;
  reason_label: string; // e.g. "Empty Slot", "On IR", "Ruled Out", "Suspended", "On Bye", "0.0 Proj · DNP"
  projected_points: number;
  actual_points: number;
  opponent_team_name: string | null;
  team_score: number;
  opponent_score: number | null;
  result: "WIN" | "LOSS" | "TIE" | null;
}

export interface TacoLeaderboardEntry {
  rank: number; // 1 = Biggest Taco, N = Cleanest Lineups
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
  leaderboard: TacoLeaderboardEntry[]; // All teams in the season, ranked #1 (Biggest Taco) to #N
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
  rank: number; // 1 = Best Loser (most WEEKLY_HIGH_SCORE_LOSS), N = fewest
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
  is_lucky_win: boolean; // Won actual matchup while scoring < weekly median
  is_unlucky_loss: boolean; // Lost actual matchup while scoring > weekly median
}

export interface TeamLuckEntry {
  rank: number; // 1 = Luckiest, N = Unluckiest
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
  luck_wins_delta: number; // actual_equiv_wins - median_equiv_wins
  luck_pct_delta: number; // actual_win_pct - median_win_pct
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
  leaderboard: TeamLuckEntry[]; // All teams ranked #1 Luckiest -> #N Unluckiest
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
  selected_season: number | null; // null when ?season=all (All-Time Rafters)
  available_seasons: number[]; // Completed seasons + active season ONLY during championship week
  banners: HallOfFameBanner[];
  featured_champion: FeaturedChampion | null;
  championship_pending: ChampionshipPendingMatchup | null; // Live Championship Week finalists before banner is hung
  season_accolades: SeasonAccolades | null; // null on ?season=all or active mid-season year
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
  week: number; // Trade season scoring week (future-season resolved picks fold into cumulative_score)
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
  net_score_differential: number; // Unsigned magnitude (>= 0) in favor of net_winner_manager_id
  net_starter_points_differential: number; // Signed (manager_a - manager_b): >0 favors manager_a, <0 favors manager_b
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

export interface TransactionsSummaryResponse {
  season_year: number;
  has_transaction_data: boolean;
  manager_efficiency: ManagerEfficiency[];
  failure_reasons: FailureReasonCount[];
  bidding_wars: BiddingWar[];
  transactions: TransactionAuditItem[];
}

// ==========================================
// 7. Drafts & Draft Capital
// ==========================================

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
// 8. Side Bets (1v1 & Group Matchup Wagers)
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
  spread_applied: number;
  adjusted_points: number;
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
  margin_vs_spread: number;
  projected_margin_vs_spread: number;
  currently_covering: SideBetWinner;
  winning_side: SideBetWinner;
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
  side_a_team_ids: number[];
  side_b_team_ids: number[];
  spread_side_a: number;
  stake_amount?: number;
  stake_description?: string;
  scoring_mode?: SideBetScoringMode;
}

export type SideBetUpdatePayload = Partial<SideBetCreatePayload>;
```

---

## REST Endpoints Specification

### 1. `GET /api/v1/health`
Checks backend service availability and database connectivity.
- **Parameters:** None.
- **Response Schema:** `HealthResponse`
- **Example Response:**
  ```json
  {
    "status": "ok",
    "database": "connected",
    "timestamp": "2026-10-21T00:00:00Z"
  }
  ```

---

### 2. `GET /api/v1/meta`
Returns league metadata, all available seasons, active/historical managers, and sync timestamps.
- **Parameters:** None.
- **Response Schema:** `MetaResponse`
- **Example Response:**
  ```json
  {
    "league_name": "Apex Fantasy Football League",
    "current_season": 2026,
    "available_seasons": [
      {
        "season_year": 2026,
        "is_active": true,
        "is_completed": false,
        "regular_season_weeks": 14,
        "current_week": 7,
        "has_transaction_data": true,
        "has_boxscore_data": true
      },
      {
        "season_year": 2025,
        "is_active": false,
        "is_completed": true,
        "regular_season_weeks": 14,
        "current_week": 17,
        "has_transaction_data": true,
        "has_boxscore_data": true
      }
    ],
    "managers": [
      {
        "id": 1,
        "espn_member_id": "{ABC-123}",
        "display_name": "Greg Murray",
        "is_active": true
      }
    ],
    "last_sync": {
      "last_backfill_at": "2026-09-01T12:00:00Z",
      "last_weekly_sync_at": "2026-10-20T10:00:00Z",
      "last_sync_status": "SUCCESS"
    }
  }
  ```

---

### 3. `GET /api/v1/earnings/leaderboard`
Returns all-time financial earnings or filtered by season.
- **Query Parameters:**
  - `season` (optional, integer): e.g. `?season=2025`. If omitted, returns all-time totals.
- **Response Schema:** `EarningsLeaderboardResponse`
- **Example Response:**
  ```json
  {
    "season_filter": null,
    "weekly_win_value": 10.0,
    "leaderboard": [
      {
        "rank": 1,
        "is_active": true,
        "manager_id": 1,
        "display_name": "Greg Murray",
        "total_earnings": 420.0,
        "weekly_earnings": 120.0,
        "podium_earnings": 300.0,
        "weekly_wins_count": 12,
        "weekly_ties_count": 0,
        "championships": 1,
        "runner_ups": 1,
        "third_places": 0,
        "seasons_played": 3,
        "season_breakdown": [
          {
            "season_year": 2025,
            "team_name": "Show Me the Murray",
            "weekly_earnings": 80.0,
            "podium_earnings": 300.0,
            "total_earnings": 380.0,
            "weekly_wins": 8,
            "weekly_ties": 0,
            "final_standing": 1,
            "trophy": "CHAMPION"
          }
        ]
      }
    ]
  }
  ```

---

### 4. `GET /api/v1/standings/current`
Returns regular season standings, official records, All-Play records, Median records, Schedule Luck index, and Lineup Efficiency.
- **Query Parameters:**
  - `season` (optional, integer): Defaults to current active season or latest completed season.
- **Response Schema:** `StandingsResponse`
- **Example Response:**
  ```json
  {
    "season_year": 2026,
    "is_active": true,
    "is_completed": false,
    "current_week": 7,
    "regular_season_weeks": 14,
    "playoff_team_count": 6,
    "defending_champion_manager_id": 1,
    "defending_champion_team_id": 101,
    "playoff_bracket": null,
    "standings": [
      {
        "rank": 1,
        "power_rank": 1,
        "team_id": 101,
        "team_name": "Show Me the Murray",
        "team_abbrev": "MURR",
        "logo_url": null,
        "manager_id": 1,
        "manager_name": "Greg Murray",
        "co_manager_name": null,
        "wins": 6,
        "losses": 1,
        "ties": 0,
        "points_for": 892.4,
        "points_against": 745.2,
        "streak_type": "WIN",
        "streak_length": 4,
        "playoff_seed": 1,
        "final_standing": null,
        "all_play_wins": 55,
        "all_play_losses": 15,
        "all_play_ties": 0,
        "all_play_win_pct": 0.786,
        "median_wins": 6,
        "median_losses": 1,
        "median_ties": 0,
        "luck_index": 0.071,
        "optimal_points_for": 960.0,
        "bench_points": 240.5,
        "lineup_efficiency": 0.930,
        "weekly_earnings": 60.0,
        "podium_earnings": 0.0,
        "total_earnings": 60.0,
        "faab_remaining": 45,
        "championships": 2,
        "championship_years": [2024, 2025],
        "is_defending_champion": true,
        "weekly_history": []
      }
    ]
  }
  ```

---

### 4. `GET /api/v1/hall-of-fame`
Returns all-time championship banners and the featured champion's Pokémon-inspired Elite Four Hall of Fame spotlight, with top 4 championship heroes, player photos, and margin of victory.
- **Query Parameters:**
  - `season` (optional, integer): Filter featured champion to a specific championship year, defaulting to the latest reigning champion.
- **Aliases:** `GET /api/v1/history/hall-of-fame`
- **Response Schema:** `HallOfFameResponse`
- **Example Response:**
  ```json
  {
    "reigning_champion_year": 2023,
    "selected_season": 2023,
    "available_seasons": [2023, 2022],
    "banners": [
      {
        "season_year": 2023,
        "team_id": 9,
        "team_name": "Archer Assassins",
        "team_abbrev": "ARC",
        "logo_url": "https://fantasy.espn.com/logos/arc.png",
        "manager_id": 1,
        "manager_name": "Alice Archer",
        "avatar_url": null,
        "co_manager_id": null,
        "co_manager_name": null,
        "wins": 9,
        "losses": 5,
        "ties": 0,
        "points_for": 1670.5,
        "points_against": 1565.25,
        "regular_season_finish": "Seed #1",
        "championship_score": 145.5,
        "runner_up_team_id": 10,
        "runner_up_team_name": "Baker's Dozen",
        "runner_up_manager_name": "Bob Baker",
        "runner_up_score": 138.2,
        "margin_of_victory": 7.3,
        "total_earnings": 580.0,
        "payout_amount": 600.0
      }
    ],
    "featured_champion": {
      "season_year": 2023,
      "team_id": 9,
      "team_name": "Archer Assassins",
      "team_abbrev": "ARC",
      "logo_url": "https://fantasy.espn.com/logos/arc.png",
      "manager_id": 1,
      "manager_name": "Alice Archer",
      "avatar_url": null,
      "co_manager_id": null,
      "co_manager_name": null,
      "regular_season_finish": "Seed #1",
      "hall_of_fame_number": 2,
      "record": "9-5",
      "total_earnings": 580.0,
      "championship_matchup": {
        "week": 17,
        "matchup_id": 157,
        "winning_score": 145.5,
        "runner_up_team_id": 10,
        "runner_up_team_name": "Baker's Dozen",
        "runner_up_manager_name": "Bob Baker",
        "runner_up_logo_url": "https://fantasy.espn.com/logos/bak.png",
        "runner_up_score": 138.2,
        "margin_of_victory": 7.3
      },
      "top_players": [
        {
          "rank": 1,
          "player_id": 103,
          "full_name": "Josh Allen",
          "default_position": "QB",
          "pro_team": "BUF",
          "headshot_url": "https://a.espncdn.com/i/headshots/nfl/players/full/103.png",
          "slot_position": "WR",
          "fantasy_points": 36.0,
          "projected_points": 20.0,
          "stats_summary": "2 TDs • 250 Pass Yds",
          "role_title": "CHAMPION MVP",
          "pct_of_team_points": 24.7
        }
      ]
    }
  }
  ```

---

### 6. `GET /api/v1/trades/trends`
Returns trade partner networks, trade volumes, realized post-trade starter points, and trade autopsies.
- **Query Parameters:**
  - `season` (optional, integer): Filter to a specific season or null for all-time.
- **Response Schema:** `TradesTrendsResponse`
- **Example Response:**
  ```json
  {
    "season_filter": 2025,
    "has_transaction_data": true,
    "top_partners": [
      {
        "manager_a_id": 1,
        "manager_a_name": "Greg Murray",
        "manager_b_id": 2,
        "manager_b_name": "John Doe",
        "trade_count": 3
      }
    ],
    "active_traders": [
      {
        "manager_id": 1,
        "display_name": "Greg Murray",
        "total_trades": 4,
        "players_acquired": 6,
        "players_traded_away": 5,
        "net_starter_points_gained": 74.5
      }
    ],
    "trades": [
      {
        "trade_id": 401,
        "season_year": 2025,
        "week": 8,
        "executed_at": "2025-10-29T14:30:00Z",
        "espn_transaction_id": "trade-9912",
        "sides": [
          {
            "team_id": 101,
            "team_name": "Show Me the Murray",
            "manager_id": 1,
            "manager_name": "Greg Murray",
            "assets_received": [
              {
                "player_id": 3117251,
                "full_name": "Christian McCaffrey",
                "default_position": "RB",
                "pro_team": "SF",
                "headshot_url": "https://a.espncdn.com/i/headshots/nfl/players/full/3117251.png",
                "post_trade_starter_points": 142.6,
                "post_trade_weeks_started": 7
              }
            ],
            "faab_received": 0,
            "total_starter_points_gained": 142.6
          },
          {
            "team_id": 102,
            "team_name": "Doe A Deer",
            "manager_id": 2,
            "manager_name": "John Doe",
            "assets_received": [
              {
                "player_id": 4241457,
                "full_name": "Garrett Wilson",
                "default_position": "WR",
                "pro_team": "NYJ",
                "headshot_url": "https://a.espncdn.com/i/headshots/nfl/players/full/4241457.png",
                "post_trade_starter_points": 88.2,
                "post_trade_weeks_started": 7
              }
            ],
            "faab_received": 15,
            "total_starter_points_gained": 88.2
          }
        ],
        "winner_manager_id": 1,
        "point_differential": 54.4
      }
    ]
  }
  ```

---

### 7. `GET /api/v1/transactions/summary`
Returns manager FAAB efficiency, waiver success rates, breakdown of failure reasons, bidding war receipts (losing bids linked to winning claims), and the raw transaction audit log.
- **Query Parameters:**
  - `season` (optional, integer): Defaults to current active or latest season.
- **Response Schema:** `TransactionsSummaryResponse`
- **Example Response:**
  ```json
  {
    "season_year": 2026,
    "has_transaction_data": true,
    "manager_efficiency": [
      {
        "manager_id": 1,
        "display_name": "Greg Murray",
        "team_name": "Show Me the Murray",
        "faab_budget": 100,
        "faab_spent": 55,
        "faab_remaining": 45,
        "executed_waivers": 6,
        "failed_waivers": 2,
        "waiver_success_rate": 0.75,
        "free_agent_adds": 8,
        "drops": 14,
        "total_starter_points_from_waivers": 112.4,
        "points_per_faab_dollar": 2.04
      }
    ],
    "failure_reasons": [
      { "reason": "OUTBID", "count": 14 },
      { "reason": "ROSTER_LIMIT_EXCEEDED", "count": 2 }
    ],
    "bidding_wars": [
      {
        "winning_transaction_id": 701,
        "espn_transaction_id": "tx-88210",
        "season_year": 2026,
        "week": 4,
        "executed_at": "2026-10-01T08:02:14Z",
        "player": {
          "player_id": 4361579,
          "full_name": "Puka Nacua",
          "default_position": "WR",
          "pro_team": "LAR",
          "headshot_url": "https://a.espncdn.com/i/headshots/nfl/players/full/4361579.png"
        },
        "winner": {
          "team_id": 101,
          "team_name": "Show Me the Murray",
          "manager_id": 1,
          "manager_name": "Greg Murray",
          "bid_amount": 34,
          "post_claim_starter_points": 98.4
        },
        "losing_bids": [
          {
            "transaction_id": 702,
            "team_id": 102,
            "team_name": "Doe A Deer",
            "manager_id": 2,
            "manager_name": "John Doe",
            "bid_amount": 27,
            "failure_reason": "OUTBID",
            "waiver_priority": 3
          }
        ]
      }
    ],
    "transactions": [
      {
        "transaction_id": 701,
        "espn_transaction_id": "tx-88210",
        "season_year": 2026,
        "week": 4,
        "transaction_type": "WAIVER",
        "status": "EXECUTED",
        "team_id": 101,
        "team_name": "Show Me the Murray",
        "manager_id": 1,
        "manager_name": "Greg Murray",
        "bid_amount": 34,
        "waiver_priority": null,
        "failure_reason": null,
        "executed_at": "2026-10-01T08:02:14Z",
        "related_espn_transaction_id": null,
        "items": [
          {
            "player_id": 4361579,
            "full_name": "Puka Nacua",
            "default_position": "WR",
            "pro_team": "LAR",
            "headshot_url": "https://a.espncdn.com/i/headshots/nfl/players/full/4361579.png",
            "item_type": "ADD"
          }
        ]
      }
    ]
  }
  ```

---

### 8. `GET /api/v1/media/{asset_id}`
Streams locally archived custom team logo or manager avatar image bytes directly from the database to bypass ESPN's private client-side cookie requirements (`mystique-api.fantasy.espn.com`).
- **Path Parameters:**
  - `asset_id` (string, required): The deterministic asset ID (e.g. ESPN image UUID or SHA-256 hash).
- **Headers:**
  - `Content-Type`: `image/jpeg` or `image/png`
  - `Cache-Control`: `public, max-age=31536000, immutable`
  - `ETag`: `"{asset_id}"`
- **Response:** Binary image stream.
- **Error Responses:**
  - `404 Not Found`: If asset ID does not exist in `media_assets`.

---

### 9. `GET /api/v1/drafts`
Returns future draft pick order (provisional or official ESPN), traded draft pick asset tracking, and past season draft boards (192 picks with keepers and traded receipts).
- **Query Parameters:**
  - `season` (integer, optional): The target draft season year. Defaults to future draft season (e.g. `2027`).
- **Response Schema:** `DraftsResponse`
- **Example Response (Future Draft):**
  ```json
  {
    "selected_season": 2027,
    "available_seasons": [2027, 2026, 2025],
    "is_future_draft": true,
    "league_size": 12,
    "total_rounds": 16,
    "future_draft": {
      "season_year": 2027,
      "reference_season_year": 2026,
      "league_size": 12,
      "total_rounds": 16,
      "provisional_order_type": "REVERSE_STANDINGS",
      "provisional_order_note": "Provisional pick order projected from current 2026 regular season standings (reverse standings: lowest win pct picks #1). Closer to draft day, this board will automatically update to the official pick order once set in ESPN.",
      "rounds": [
        {
          "round": 1,
          "picks": [
            {
              "round": 1,
              "round_pick": 1,
              "projected_overall_pick": 1,
              "original_slot": 1,
              "original_team": {
                "team_id": 14,
                "espn_team_id": 2,
                "team_name": "Team 2",
                "manager_id": 2,
                "manager_name": "Manager Two",
                "logo_url": null
              },
              "current_team": {
                "team_id": 14,
                "espn_team_id": 2,
                "team_name": "Team 2",
                "manager_id": 2,
                "manager_name": "Manager Two",
                "logo_url": null
              },
              "is_traded": false,
              "trade_details": null,
              "movement_history": []
            }
          ]
        }
      ],
      "teams_summary": [
        {
          "team_id": 14,
          "espn_team_id": 2,
          "team_name": "Team 2",
          "manager_id": 2,
          "manager_name": "Manager Two",
          "logo_url": null,
          "provisional_slot": 1,
          "record": "2-6",
          "points_for": 842.1,
          "total_picks": 16,
          "net_picks": 0,
          "picks_held": [],
          "picks_traded_away": [],
          "picks_acquired": []
        }
      ],
      "traded_picks_log": []
    },
    "historical_draft": null
  }
  ```

---

### 10. `GET /api/v1/side-bets`
Returns evaluated 1v1 and $N \text{ vs. } M$ group side bets with point spreads, team-grouped starting player breakdowns, cover margins, and the Side Bet Net P&L leaderboard.
- **Query Parameters:**
  - `season` (integer or `"all"`, optional): Target season year. Defaults to active/latest season.
  - `week` (integer, optional): Target week number. When omitted, returns all weeks for the selected scope and sets `selected_week` to the active/latest week with bets.
- **Response Schema:** `SideBetsResponse`
- **Write Endpoints (Commissioner Protected via `X-Admin-Password`):**
  - `POST /api/v1/side-bets` — Creates a new side bet (`SideBetCreatePayload`) and syncs `db/side_bets.json`.
  - `PUT /api/v1/side-bets/{bet_id}` — Updates an existing side bet (`SideBetUpdatePayload`) and syncs `db/side_bets.json`.
  - `DELETE /api/v1/side-bets/{bet_id}` — Soft-deletes a side bet (`is_deleted = True`) and syncs `db/side_bets.json`.
  - `POST /api/v1/admin/sync-live` — Triggers a lightweight 10-minute live ESPN boxscore & matchup score sync for the active week.



