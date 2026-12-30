<script setup lang="ts">
export type AccoladeEmblemKind =
  | 'bounties'
  | 'upset'
  | 'waiver'
  | 'bench'
  | 'keeper'
  | 'fleece'
  | 'least_active'
  | 'worst_week'
  | 'taco'
  | 'best_loser'
  | 'luckiest'
  | 'unluckiest';

const props = withDefaults(
  defineProps<{
    kind: AccoladeEmblemKind;
    size?: 'sm' | 'md' | 'lg';
  }>(),
  {
    size: 'md',
  }
);

const LABELS: Record<AccoladeEmblemKind, string> = {
  bounties: 'Bounty Bag Emblem',
  upset: 'Giant Killer Slingshot Emblem',
  waiver: 'Golden Waiver Ticket Emblem',
  bench: 'Steaming Pine Bench Emblem',
  keeper: 'Franchise Vault Padlock Emblem',
  fleece: 'Fleeced Sheep Emblem',
  least_active: 'Cobwebbed Couch Emblem',
  worst_week: 'Paper Bag Mask Emblem',
  taco: 'Taco Award Emblem',
  best_loser: 'Cracked Silver Crown Emblem',
  luckiest: 'Four-Leaf Clover & Horseshoe Emblem',
  unluckiest: 'Storm Cloud & Cracked Horseshoe Emblem',
};
</script>

<template>
  <span
    class="inline-flex items-center justify-center shrink-0 select-none"
    :class="props.size === 'sm' ? 'w-7 h-7' : props.size === 'lg' ? 'w-10 h-10' : 'w-9 h-9'"
    :aria-label="LABELS[props.kind]"
    role="img"
  >
    <!-- 1. BOUNTIES: Wanted Money Sack & Gold Coins -->
    <svg
      v-if="props.kind === 'bounties'"
      viewBox="0 0 64 64"
      class="w-full h-full drop-shadow-sm"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#10b981" stroke-opacity="0.5" stroke-width="2" />
      <!-- Subtle target crosshair arcs behind bag -->
      <circle cx="32" cy="32" r="23" fill="none" stroke="#10b981" stroke-opacity="0.18" stroke-width="1.5" stroke-dasharray="6 5" />
      <!-- Sack gathered top -->
      <path d="M23 14 L27 22 L37 22 L41 14 L36 16.5 L32 13 L28 16.5 Z" fill="#d97706" stroke="#92400e" stroke-width="1.2" stroke-linejoin="round" />
      <!-- Plump canvas sack body -->
      <path
        d="M25 22 C17 26 14 37 17 46 C19 51 25 53 32 53 C39 53 45 51 47 46 C50 37 47 26 39 22 Z"
        fill="#f59e0b"
        stroke="#92400e"
        stroke-width="1.4"
      />
      <!-- Highlight belly -->
      <ellipse cx="26" cy="37" rx="6" ry="9" fill="#fde68a" fill-opacity="0.28" />
      <!-- Tied green rope collar -->
      <rect x="24" y="20.5" width="16" height="4" rx="2" fill="#10b981" stroke="#065f46" stroke-width="1.1" />
      <!-- Crisp dollar emblem path -->
      <path
        d="M32 28.5 L32 46.5 M36 32.2 C35.5 30.2 33.8 29.6 31.8 29.8 C29.4 30 28.2 31.3 28.5 33 C28.8 34.9 31.5 35.4 33.8 36.2 C36 37 36.8 38.6 36.2 40.6 C35.6 42.6 33.6 43.4 31.4 43.2 C29.2 43 27.8 41.8 27.5 40.2"
        fill="none"
        stroke="#064e3b"
        stroke-width="2.6"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
      <!-- Stacked gold coins on bottom-right -->
      <ellipse cx="47" cy="49" rx="6.5" ry="2.6" fill="#fbbf24" stroke="#92400e" stroke-width="1.1" />
      <ellipse cx="47" cy="45.8" rx="6.5" ry="2.6" fill="#fde047" stroke="#92400e" stroke-width="1.1" />
    </svg>

    <!-- 2. BIGGEST UPSET: David's Slingshot Launching a Football -->
    <svg
      v-else-if="props.kind === 'upset'"
      viewBox="0 0 64 64"
      class="w-full h-full drop-shadow-sm"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#38bdf8" stroke-opacity="0.5" stroke-width="2" />
      <!-- Taut red elastic band pulled back -->
      <path d="M21 20 L43 32 L38 22" fill="none" stroke="#f43f5e" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" />
      <!-- Classic Y-fork wooden slingshot -->
      <path
        d="M21 19 L27 33 L27 51 M38 21 L31 33"
        fill="none"
        stroke="#d97706"
        stroke-width="5.2"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
      <path
        d="M21 19 L27 33 L27 51 M38 21 L31 33"
        fill="none"
        stroke="#fbbf24"
        stroke-opacity="0.45"
        stroke-width="1.6"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
      <!-- Handle grip tape -->
      <path d="M24.2 41 L29.8 41 M24.2 45 L29.8 45 M24.2 49 L29.8 49" stroke="#1e293b" stroke-width="1.8" stroke-linecap="round" />
      <!-- Mini football loaded in leather pouch -->
      <g transform="translate(44 32) rotate(-25)">
        <ellipse cx="0" cy="0" rx="8.5" ry="5.5" fill="#9a3412" stroke="#fed7aa" stroke-width="1.2" />
        <path d="M-3.5 0 L3.5 0 M-2 -2 L-2 2 M0 -2 L0 2 M2 -2 L2 2" stroke="#ffffff" stroke-width="1.2" stroke-linecap="round" />
      </g>
      <!-- Launch speed lines -->
      <path d="M12 24 L17 26 M11 30 L16 31" stroke="#7dd3fc" stroke-width="1.6" stroke-linecap="round" />
    </svg>

    <!-- 3. BEST WAIVER: Golden Ticket -->
    <svg
      v-else-if="props.kind === 'waiver'"
      viewBox="0 0 64 64"
      class="w-full h-full drop-shadow-sm"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#10b981" stroke-opacity="0.5" stroke-width="2" />
      <g transform="translate(32 32) rotate(-14)">
        <!-- Ticket silhouette with semicircular side notches -->
        <path
          d="M-21 -12 L21 -12 L21 -4 A4 4 0 0 0 21 4 L21 12 L-21 12 L-21 4 A4 4 0 0 0 -21 -4 Z"
          fill="#f59e0b"
          stroke="#fef08a"
          stroke-width="1.5"
          stroke-linejoin="round"
        />
        <!-- Inner foil trim -->
        <rect x="-16.5" y="-8.5" width="33" height="17" rx="2" fill="#fbbf24" stroke="#92400e" stroke-width="1.1" />
        <!-- Stub perforation line -->
        <line x1="9" y1="-8.5" x2="9" y2="8.5" stroke="#92400e" stroke-width="1.3" stroke-dasharray="2.2 2" />
        <!-- Bold W waiver mark -->
        <path
          d="M-11 -4 L-8.5 4.5 L-4.5 -2 L-0.5 4.5 L2 -4"
          fill="none"
          stroke="#064e3b"
          stroke-width="2.5"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
        <!-- Emerald claim dot on stub -->
        <circle cx="13" cy="0" r="2.2" fill="#10b981" stroke="#065f46" stroke-width="0.9" />
      </g>
    </svg>

    <!-- 4. BEST BENCH WARMER: Steaming Wooden Pine Bench -->
    <svg
      v-else-if="props.kind === 'bench'"
      viewBox="0 0 64 64"
      class="w-full h-full drop-shadow-sm"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#f59e0b" stroke-opacity="0.5" stroke-width="2" />
      <!-- Three rising heat / steam wisps -->
      <path d="M21 26 C18 21 24 18 21 13" fill="none" stroke="#fb923c" stroke-width="2.2" stroke-linecap="round" />
      <path d="M32 24 C29 19 35 16 32 11" fill="none" stroke="#fbbf24" stroke-width="2.4" stroke-linecap="round" />
      <path d="M43 26 C40 21 46 18 43 13" fill="none" stroke="#fb923c" stroke-width="2.2" stroke-linecap="round" />
      <!-- Iron bench legs -->
      <path d="M17 39 L15 51 M47 39 L49 51 M19 45 L45 45" stroke="#64748b" stroke-width="3.2" stroke-linecap="round" />
      <!-- Main wooden bench seat plank -->
      <rect x="11" y="32" width="42" height="8" rx="2.5" fill="#d97706" stroke="#78350f" stroke-width="1.4" />
      <!-- Wood grain highlight -->
      <line x1="15" y1="35.2" x2="49" y2="35.2" stroke="#fde68a" stroke-opacity="0.5" stroke-width="1.4" stroke-linecap="round" />
      <!-- Rivet bolts -->
      <circle cx="17" cy="36" r="1.4" fill="#cbd5e1" />
      <circle cx="47" cy="36" r="1.4" fill="#cbd5e1" />
    </svg>

    <!-- 5. BEST KEEPER: Franchise Vault Padlock -->
    <svg
      v-else-if="props.kind === 'keeper'"
      viewBox="0 0 64 64"
      class="w-full h-full drop-shadow-sm"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#f59e0b" stroke-opacity="0.5" stroke-width="2" />
      <!-- Steel shackle -->
      <path
        d="M22 30 L22 22 C22 15.5 26.5 12 32 12 C37.5 12 42 15.5 42 22 L42 30"
        fill="none"
        stroke="#cbd5e1"
        stroke-width="4.5"
        stroke-linecap="round"
      />
      <!-- Heavy gold vault lock body -->
      <rect x="16" y="28" width="32" height="24" rx="5" fill="#f59e0b" stroke="#92400e" stroke-width="1.6" />
      <!-- Top bevel highlight -->
      <rect x="19" y="30.5" width="26" height="4" rx="2" fill="#fef08a" fill-opacity="0.4" />
      <!-- Corner rivets -->
      <circle cx="20.5" cy="47.5" r="1.3" fill="#78350f" />
      <circle cx="43.5" cy="47.5" r="1.3" fill="#78350f" />
      <!-- Keyhole -->
      <circle cx="32" cy="38.5" r="3.4" fill="#0f172a" />
      <path d="M30.2 40 L29.4 47 L34.6 47 L33.8 40 Z" fill="#0f172a" />
    </svg>

    <!-- 6. BIGGEST FLEECE: Fluffy Sheep -->
    <svg
      v-else-if="props.kind === 'fleece'"
      viewBox="0 0 64 64"
      class="w-full h-full drop-shadow-sm"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#f43f5e" stroke-opacity="0.5" stroke-width="2" />
      <!-- Little dark legs -->
      <rect x="23" y="45" width="3.5" height="8" rx="1.5" fill="#334155" />
      <rect x="37.5" y="45" width="3.5" height="8" rx="1.5" fill="#334155" />
      <!-- Fluffy wool cloud body -->
      <g fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.2">
        <circle cx="22" cy="31" r="8.5" />
        <circle cx="32" cy="24" r="9.5" />
        <circle cx="42" cy="31" r="8.5" />
        <circle cx="24" cy="40" r="8.5" />
        <circle cx="32" cy="42" r="9" />
        <circle cx="40" cy="40" r="8.5" />
        <circle cx="32" cy="33" r="10.5" stroke="none" />
      </g>
      <!-- Floppy charcoal ears -->
      <ellipse cx="19" cy="31" rx="4.5" ry="2.4" transform="rotate(-22 19 31)" fill="#1e293b" />
      <ellipse cx="45" cy="31" rx="4.5" ry="2.4" transform="rotate(22 45 31)" fill="#1e293b" />
      <!-- Charcoal sheep face -->
      <ellipse cx="32" cy="34.5" rx="9.5" ry="9" fill="#1e293b" stroke="#0f172a" stroke-width="1.2" />
      <!-- Wool tuft on forehead -->
      <circle cx="29" cy="25.5" r="3.6" fill="#ffffff" />
      <circle cx="33.5" cy="25" r="4" fill="#ffffff" />
      <circle cx="36.5" cy="26.5" r="3" fill="#ffffff" />
      <!-- Goofy wide eyes -->
      <circle cx="28.3" cy="33" r="2.3" fill="#ffffff" />
      <circle cx="35.7" cy="33" r="2.3" fill="#ffffff" />
      <circle cx="28.8" cy="33.2" r="1.2" fill="#0f172a" />
      <circle cx="35.2" cy="33.2" r="1.2" fill="#0f172a" />
      <!-- Nose & cheeky smile -->
      <path d="M30.5 38 L32 39.5 L33.5 38" fill="none" stroke="#fda4af" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
    </svg>

    <!-- 7. LEAST ACTIVE MANAGER: Cobwebbed Couch + Zzz -->
    <svg
      v-else-if="props.kind === 'least_active'"
      viewBox="0 0 64 64"
      class="w-full h-full drop-shadow-sm"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#94a3b8" stroke-opacity="0.45" stroke-width="2" />
      <!-- Subtle corner cobweb -->
      <g stroke="#cbd5e1" stroke-opacity="0.45" stroke-width="1" fill="none">
        <path d="M12 18 L24 28 M12 18 L27 20 M12 18 L16 32" />
        <path d="M17 19 Q19 23 15 26 M22 20 Q23 24 20 28" />
      </g>
      <!-- Sleepy Z's floating above couch -->
      <path d="M38 19 L44 19 L38 24.5 L44 24.5" fill="none" stroke="#94a3b8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" />
      <path d="M46 13 L50.5 13 L46 17.2 L50.5 17.2" fill="none" stroke="#cbd5e1" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
      <!-- Couch backrest -->
      <rect x="16" y="29" width="32" height="14" rx="4" fill="#475569" stroke="#334155" stroke-width="1.3" />
      <!-- Couch armrests -->
      <rect x="12" y="34" width="7" height="14" rx="3" fill="#64748b" stroke="#334155" stroke-width="1.2" />
      <rect x="45" y="34" width="7" height="14" rx="3" fill="#64748b" stroke="#334155" stroke-width="1.2" />
      <!-- Seat cushion -->
      <rect x="18" y="39" width="28" height="9" rx="2.5" fill="#94a3b8" stroke="#334155" stroke-width="1.2" />
      <line x1="32" y1="39" x2="32" y2="48" stroke="#475569" stroke-width="1.2" />
      <!-- Wooden feet -->
      <rect x="15" y="48" width="3" height="3.5" rx="1" fill="#92400e" />
      <rect x="46" y="48" width="3" height="3.5" rx="1" fill="#92400e" />
    </svg>

    <!-- 8. WORST MANAGER WEEK: Classic Football Paper Bag Shame Mask -->
    <svg
      v-else-if="props.kind === 'worst_week'"
      viewBox="0 0 64 64"
      class="w-full h-full drop-shadow-sm"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#f43f5e" stroke-opacity="0.55" stroke-width="2" />
      <!-- Kraft paper bag silhouette with jagged bottom collar -->
      <path
        d="M17 15 L47 15 L49 49 L43 45.5 L38 50 L32 46 L26 50 L21 45.5 L15 49 Z"
        fill="#d6a56b"
        stroke="#78350f"
        stroke-width="1.5"
        stroke-linejoin="round"
      />
      <!-- Side paper crease shadow -->
      <path d="M41 15 L42.5 46 L49 49 L47 15 Z" fill="#b78349" fill-opacity="0.55" />
      <!-- Top bag fold crease -->
      <path d="M19 19 L45 19" stroke="#92400e" stroke-opacity="0.45" stroke-width="1.3" stroke-linecap="round" />
      <!-- Cutout eyeholes with peeking eyes -->
      <ellipse cx="25.5" cy="30" rx="4.2" ry="3.4" fill="#0f172a" />
      <ellipse cx="38.5" cy="30" rx="4.2" ry="3.4" fill="#0f172a" />
      <circle cx="26.2" cy="30.2" r="1.4" fill="#f8fafc" />
      <circle cx="37.8" cy="30.2" r="1.4" fill="#f8fafc" />
      <!-- Drawn sharpie worried brows -->
      <path d="M21 25.5 L28 23.8 M43 25.5 L36 23.8" stroke="#451a03" stroke-width="1.6" stroke-linecap="round" />
      <!-- Wavy sharpie frown -->
      <path d="M24 40.5 Q28 36.8 32 39.2 Q36 41.5 40 38.2" fill="none" stroke="#451a03" stroke-width="2" stroke-linecap="round" />
    </svg>

    <!-- 9. THE TACO AWARD: Crisp Illustrated Hard-Shell Taco -->
    <svg
      v-else-if="props.kind === 'taco'"
      viewBox="0 0 64 64"
      class="w-full h-full drop-shadow-sm"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#f59e0b" stroke-opacity="0.55" stroke-width="2" />
      <!-- Seasoned filling base -->
      <path d="M14 38 C16 25 48 25 50 38 Z" fill="#7c2d12" />
      <!-- Bright shredded lettuce peeking along top ridge -->
      <path
        d="M15 36 C16 28 22 23 26 26 C29 21 36 21 39 26 C43 23 48 28 49 36 Z"
        fill="#22c55e"
        stroke="#15803d"
        stroke-width="1.1"
        stroke-linejoin="round"
      />
      <!-- Diced ruby tomatoes & shredded cheddar -->
      <circle cx="24" cy="27.5" r="2.6" fill="#ef4444" />
      <circle cx="39" cy="27" r="2.6" fill="#ef4444" />
      <circle cx="32" cy="25" r="2.4" fill="#facc15" />
      <path d="M27 29 L31 26.5 M34 29.5 L37.5 27.5" stroke="#fde047" stroke-width="2" stroke-linecap="round" />
      <!-- Golden toasted corn shell front -->
      <path
        d="M11 43 C11 29.5 20.5 25 32 25 C43.5 25 53 29.5 53 43 C53 45.8 50.8 47.5 48 47.5 L16 47.5 C13.2 47.5 11 45.8 11 43 Z"
        fill="#f59e0b"
        stroke="#92400e"
        stroke-width="1.5"
      />
      <!-- Warm sunlit shell highlight -->
      <path d="M16 43 C17.5 33 24 29 32 29 C40 29 46.5 33 48 43" fill="none" stroke="#fde68a" stroke-opacity="0.45" stroke-width="2" stroke-linecap="round" />
      <!-- Toasted corn shell freckles -->
      <circle cx="22" cy="39" r="1.3" fill="#b45309" />
      <circle cx="31" cy="35" r="1.4" fill="#b45309" />
      <circle cx="37" cy="41.5" r="1.3" fill="#b45309" />
      <circle cx="44" cy="37.5" r="1.2" fill="#b45309" />
      <circle cx="27" cy="43" r="1.1" fill="#b45309" />
    </svg>

    <!-- 10. BEST LOSER: Cracked Silver Crown with Falling Teardrop -->
    <svg
      v-else-if="props.kind === 'best_loser'"
      viewBox="0 0 64 64"
      class="w-full h-full drop-shadow-sm"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#94a3b8" stroke-opacity="0.55" stroke-width="2" />
      <!-- Tilted silver crown body -->
      <g transform="rotate(-7 32 32)">
        <path
          d="M14 43 L12 22 L23 30 L32 17 L41 30 L52 22 L50 43 Z"
          fill="#cbd5e1"
          stroke="#475569"
          stroke-width="1.5"
          stroke-linejoin="round"
        />
        <!-- Crown highlight facet -->
        <path d="M16 41 L15 26 L23 32 L32 21 L32 41 Z" fill="#f8fafc" fill-opacity="0.35" />
        <!-- Crown bottom band -->
        <rect x="13.5" y="40.5" width="37" height="5" rx="2" fill="#94a3b8" stroke="#475569" stroke-width="1.2" />
        <!-- Silver jewels on tips -->
        <circle cx="12" cy="21" r="2.2" fill="#e2e8f0" stroke="#475569" stroke-width="1" />
        <circle cx="32" cy="16" r="2.5" fill="#e2e8f0" stroke="#475569" stroke-width="1" />
        <circle cx="52" cy="21" r="2.2" fill="#e2e8f0" stroke="#475569" stroke-width="1" />
        <!-- Jagged fracture crack down middle of crown -->
        <path
          d="M32 19 L29.5 26 L34.5 31 L30 37 L33.5 45"
          fill="none"
          stroke="#0f172a"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </g>
      <!-- Glossy sky-blue consolation teardrop -->
      <path
        d="M47.5 36 C47.5 36 53 42.5 53 46.2 C53 49.4 50.5 51.8 47.5 51.8 C44.5 51.8 42 49.4 42 46.2 C42 42.5 47.5 36 47.5 36 Z"
        fill="#38bdf8"
        stroke="#0369a1"
        stroke-width="1.2"
      />
      <ellipse cx="45.8" cy="45.5" rx="1.2" ry="2.2" transform="rotate(-12 45.8 45.5)" fill="#e0f2fe" fill-opacity="0.85" />
    </svg>

    <!-- 11. LUCKIEST TEAM: Golden Horseshoe & Four-Leaf Clover -->
    <svg
      v-else-if="props.kind === 'luckiest'"
      viewBox="0 0 64 64"
      class="w-full h-full drop-shadow-sm"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#10b981" stroke-opacity="0.55" stroke-width="2" />
      <!-- Lucky golden U-horseshoe (open up to hold luck) -->
      <path
        d="M17 16 L17 34 C17 44 23.5 50 32 50 C40.5 50 47 44 47 34 L47 16"
        fill="none"
        stroke="#f59e0b"
        stroke-width="6.5"
        stroke-linecap="round"
      />
      <path
        d="M17 16 L17 34 C17 44 23.5 50 32 50 C40.5 50 47 44 47 34 L47 16"
        fill="none"
        stroke="#fde68a"
        stroke-opacity="0.5"
        stroke-width="2"
        stroke-linecap="round"
      />
      <!-- Horseshoe nail holes -->
      <circle cx="17" cy="24" r="1.2" fill="#78350f" />
      <circle cx="17.5" cy="33" r="1.2" fill="#78350f" />
      <circle cx="47" cy="24" r="1.2" fill="#78350f" />
      <circle cx="46.5" cy="33" r="1.2" fill="#78350f" />
      <!-- Vibrant four-leaf clover nestled inside -->
      <g fill="#22c55e" stroke="#14532d" stroke-width="1.1">
        <circle cx="27.2" cy="24.5" r="5.5" />
        <circle cx="36.8" cy="24.5" r="5.5" />
        <circle cx="27.2" cy="33.5" r="5.5" />
        <circle cx="36.8" cy="33.5" r="5.5" />
      </g>
      <!-- Inner clover highlights -->
      <circle cx="26.5" cy="23.5" r="1.8" fill="#86efac" fill-opacity="0.55" />
      <circle cx="36.2" cy="23.5" r="1.8" fill="#86efac" fill-opacity="0.55" />
      <!-- Stem -->
      <path d="M32 34 Q32 41 28 45" fill="none" stroke="#16a34a" stroke-width="2.4" stroke-linecap="round" />
    </svg>

    <!-- 12. UNLUCKIEST TEAM: Dark Storm Cloud + Lightning & Cracked Horseshoe -->
    <svg
      v-else
      viewBox="0 0 64 64"
      class="w-full h-full drop-shadow-sm"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#f43f5e" stroke-opacity="0.55" stroke-width="2" />
      <!-- Brooding storm cloud -->
      <path
        d="M17 31 C13 31 11 27.5 12.5 24 C13.5 21.5 16 20.5 18.5 20.8 C20.2 16.5 25 14 29.8 15 C32.5 13 37.5 13.2 40 16.5 C43.5 15.8 47.5 18 48.5 21.5 C51.5 22.5 52.5 26.5 50.5 29 C49.5 30.5 47.8 31 46 31 Z"
        fill="#475569"
        stroke="#1e293b"
        stroke-width="1.4"
        stroke-linejoin="round"
      />
      <!-- Cloud inner shadow -->
      <path d="M18 28.5 L45 28.5" stroke="#334155" stroke-width="2" stroke-linecap="round" />
      <!-- Slanted rain streaks -->
      <path d="M18 35 L15.5 41 M46 35 L43.5 41" stroke="#64748b" stroke-width="1.8" stroke-linecap="round" />
      <!-- Cracked upside-down horseshoe losing its luck at bottom -->
      <path
        d="M21 51 L21 44 C21 40 24.5 37.5 28.5 37"
        fill="none"
        stroke="#94a3b8"
        stroke-width="3.6"
        stroke-linecap="round"
      />
      <path
        d="M43 51 L43 44 C43 40 39.5 37.5 35.5 37"
        fill="none"
        stroke="#94a3b8"
        stroke-width="3.6"
        stroke-linecap="round"
      />
      <!-- Sharp rose-amber lightning bolt splitting the horseshoe -->
      <path
        d="M34 26 L27.5 37 L32.5 37 L29 48.5 L38.5 34.5 L33.5 34.5 L37 26 Z"
        fill="#f43f5e"
        stroke="#fda4af"
        stroke-width="1"
        stroke-linejoin="round"
      />
    </svg>
  </span>
</template>
