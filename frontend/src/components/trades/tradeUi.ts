/**
 * Shared presentation helpers for the Trades page (trades, alliances, ROI, waivers).
 *
 * Single source of truth for position styling, letter-grade badges, signed numbers,
 * ROS positional rank pills, and compact date/name formatting.
 */

/** Text-only position color (no pill backgrounds). */
export function positionTextClass(pos: string | null | undefined): string {
  switch ((pos || '').toUpperCase()) {
    case 'QB':
      return 'text-rose-300';
    case 'RB':
      return 'text-emerald-300';
    case 'WR':
      return 'text-sky-300';
    case 'TE':
      return 'text-amber-300';
    case 'K':
      return 'text-purple-300';
    case 'PICK':
      return 'text-violet-300';
    default:
      return 'text-slate-400';
  }
}

/** Pill badge styling for a fantasy position. */
export function positionBadgeClass(pos: string | null | undefined): string {
  switch ((pos || '').toUpperCase()) {
    case 'QB':
      return 'bg-rose-500/15 text-rose-300 border-rose-500/35';
    case 'RB':
      return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35';
    case 'WR':
      return 'bg-sky-500/15 text-sky-300 border-sky-500/35';
    case 'TE':
      return 'bg-amber-500/15 text-amber-300 border-amber-500/35';
    case 'K':
      return 'bg-purple-500/15 text-purple-300 border-purple-500/35';
    case 'PICK':
      return 'bg-violet-500/15 text-violet-300 border-violet-500/35';
    default:
      return 'bg-slate-700/60 text-slate-300 border-slate-600/60';
  }
}

/** Letter-grade tile colors (text + subtle tinted background). */
export function gradeTileClass(grade: string | null | undefined): string {
  const g = (grade || '').toUpperCase().trim();
  if (!g || g === 'INC') return 'text-slate-400 bg-slate-800/80';
  if (g.startsWith('A')) return 'text-emerald-300 bg-emerald-500/15';
  if (g.startsWith('B')) return 'text-sky-300 bg-sky-500/15';
  if (g.startsWith('C')) return 'text-amber-300 bg-amber-500/15';
  return 'text-rose-300 bg-rose-500/15';
}

/** Bordered letter-grade badge colors for drawers and hero headers. */
export function gradeBadgeClass(grade: string | null | undefined): string {
  const g = (grade || '').toUpperCase().trim();
  if (!g || g === 'INC') return 'bg-slate-800/80 text-slate-300 border-slate-700';
  if (g.startsWith('A')) return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40';
  if (g.startsWith('B')) return 'bg-sky-500/15 text-sky-300 border-sky-500/40';
  if (g.startsWith('C')) return 'bg-amber-500/15 text-amber-300 border-amber-500/40';
  return 'bg-rose-500/15 text-rose-300 border-rose-500/40';
}

const GRADE_RANK_MAP: Record<string, number> = {
  'A+': 13,
  A: 12,
  'A-': 11,
  'B+': 10,
  B: 9,
  'B-': 8,
  'C+': 7,
  C: 6,
  'C-': 5,
  'D+': 4,
  D: 3,
  'D-': 2,
  F: 1,
  INC: 0,
};

/** Numeric sort rank for letter grades (A+ = 13 down to F = 1, INC/empty = 0). */
export function gradeRank(grade: string | null | undefined): number {
  if (!grade) return 0;
  return GRADE_RANK_MAP[grade.toUpperCase().trim()] ?? 0;
}

/** Color styling for a post-trade ROS positional rank pill (e.g. WR8 ROS, RB46 ROS). */
export function rosRankPillClass(
  rank: number | null | undefined,
  position: string | null | undefined,
  isInjured = false
): string {
  if (isInjured) {
    return 'bg-rose-500/15 text-rose-300 border-rose-500/35';
  }
  if (rank == null || rank <= 0) {
    return 'bg-slate-800/80 text-slate-400 border-slate-700/60';
  }
  const pos = (position || '').toUpperCase();
  const isDeepPos = pos === 'RB' || pos === 'WR';
  const eliteCutoff = isDeepPos ? 12 : 6;
  const starterCutoff = isDeepPos ? 24 : 12;

  if (rank <= eliteCutoff) return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35';
  if (rank <= starterCutoff) return 'bg-sky-500/15 text-sky-300 border-sky-500/30';
  return 'bg-slate-800/80 text-slate-400 border-slate-700/60';
}

/** Text-only color matching rosRankPillClass tier thresholds. */
export function rosRankTextClass(
  rank: number | null | undefined,
  position: string | null | undefined,
  isInjured = false
): string {
  if (isInjured) return 'text-rose-300';
  if (rank == null || rank <= 0) return 'text-slate-400';
  const pos = (position || '').toUpperCase();
  const isDeepPos = pos === 'RB' || pos === 'WR';
  const eliteCutoff = isDeepPos ? 12 : 6;
  const starterCutoff = isDeepPos ? 24 : 12;

  if (rank <= eliteCutoff) return 'text-emerald-300';
  if (rank <= starterCutoff) return 'text-sky-300';
  return 'text-slate-300';
}

/** Format a post-trade ROS positional rank label, e.g. "WR8 ROS". */
export function rosRankLabel(
  position: string | null | undefined,
  rank: number | null | undefined
): string {
  if (!rank || rank <= 0) return '';
  const pos = (position || '').toUpperCase();
  return `${pos}${rank} ROS`;
}

/** Signed number formatting with a real minus sign, e.g. +6.9 / −14.4. */
export function signed(value: number, digits = 1): string {
  if (!Number.isFinite(value)) return '0';
  const abs = Math.abs(value).toFixed(digits);
  if (value > 0.05) return `+${abs}`;
  if (value < -0.05) return `\u2212${abs}`;
  return (0).toFixed(digits);
}

/** Color for a signed value: positive = turf, negative = coral, zero = muted. */
export function signedClass(value: number): string {
  if (value > 0.05) return 'text-emerald-400';
  if (value < -0.05) return 'text-rose-400';
  return 'text-slate-400';
}

export function weekLabel(week: number | null | undefined, long = false): string {
  if (week == null) return '';
  if (week === 0) return long ? 'Preseason' : 'Pre';
  return long ? `Week ${week}` : `Wk ${week}`;
}

export function shortDate(dateStr: string | null | undefined): string {
  if (!dateStr) return '';
  const d = new Date(dateStr);
  if (Number.isNaN(d.getTime())) return '';
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}

/** Strip the "Tier N – " prefix so tier labels read as plain language. */
export function tierText(label: string | null | undefined): string {
  if (!label) return '';
  return label.replace(/^Tier\s*\d+\s*[–-]\s*/i, '');
}

/** Abbreviate long player names for tight spaces: "Amon-Ra St. Brown" -> "A. St. Brown". */
export function compactName(fullName: string, max = 16): string {
  if (!fullName) return '';
  if (fullName.length <= max) return fullName;
  const parts = fullName.trim().split(/\s+/);
  if (parts.length >= 2) return `${parts[0][0]}. ${parts.slice(1).join(' ')}`;
  return fullName;
}
