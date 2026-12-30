<script setup lang="ts">
withDefaults(
  defineProps<{
    size?: 'sm' | 'md' | 'lg';
  }>(),
  {
    size: 'md',
  }
);
</script>

<template>
  <span
    class="inline-flex items-center justify-center shrink-0 select-none"
    :class="size === 'sm' ? 'w-6 h-6' : size === 'lg' ? 'w-10 h-10' : 'w-9 h-9'"
    aria-label="Aang Airbender"
    role="img"
  >
    <svg viewBox="0 0 64 64" class="w-full h-full drop-shadow-sm" xmlns="http://www.w3.org/2000/svg">
      <!-- Subtle circular medallion backdrop -->
      <circle cx="32" cy="32" r="30" fill="#0f172a" stroke="#38bdf8" stroke-opacity="0.45" stroke-width="2" />
      <!-- Orange/amber Air Nomad monk collar at base -->
      <path d="M16 54 C20 46 44 46 48 54 C43 58 21 58 16 54 Z" fill="#ea580c" />
      <path d="M23 51 C27 48 37 48 41 51 L38 55 C35 53 29 53 26 55 Z" fill="#facc15" />
      <!-- Ears -->
      <ellipse cx="14.5" cy="33" rx="3.8" ry="5.5" fill="#f6c69f" stroke="#d99b6e" stroke-width="1" />
      <ellipse cx="49.5" cy="33" rx="3.8" ry="5.5" fill="#f6c69f" stroke="#d99b6e" stroke-width="1" />
      <!-- Bald monk head -->
      <ellipse cx="32" cy="31" rx="18" ry="19.5" fill="#fbd2af" stroke="#e2a679" stroke-width="1.2" />
      <!-- Iconic bright sky-blue Airbender downward forehead arrow -->
      <path
        d="M28.5 11.8 L35.5 11.8 L35.5 22 L39.2 22 L32 30.2 L24.8 22 L28.5 22 Z"
        fill="#38bdf8"
        stroke="#0284c7"
        stroke-width="1.1"
        stroke-linejoin="round"
      />
      <!-- Soft blush -->
      <ellipse cx="21" cy="37" rx="2.6" ry="1.4" fill="#f43f5e" fill-opacity="0.22" />
      <ellipse cx="43" cy="37" rx="2.6" ry="1.4" fill="#f43f5e" fill-opacity="0.22" />
      <!-- Friendly expressive monk eyes -->
      <circle cx="24.5" cy="33.5" r="2.5" fill="#1e293b" />
      <circle cx="39.5" cy="33.5" r="2.5" fill="#1e293b" />
      <circle cx="25.3" cy="32.7" r="0.85" fill="#ffffff" />
      <circle cx="40.3" cy="32.7" r="0.85" fill="#ffffff" />
      <!-- Subtle worried/vanishing eyebrow tilt & grin -->
      <path d="M21 29.8 Q24.5 28.4 27.5 30.2" fill="none" stroke="#92400e" stroke-width="1.3" stroke-linecap="round" />
      <path d="M36.5 30.2 Q39.5 28.4 43 29.8" fill="none" stroke="#92400e" stroke-width="1.3" stroke-linecap="round" />
      <path d="M27.5 41.2 Q32 43.8 36.5 41.2" fill="none" stroke="#7c2d12" stroke-width="1.8" stroke-linecap="round" />
      <!-- Subtle air-swirl wind lines -->
      <path d="M8 21 Q12 18 15 21" fill="none" stroke="#7dd3fc" stroke-width="1.4" stroke-linecap="round" stroke-opacity="0.8" />
      <path d="M49 21 Q52 18 56 21" fill="none" stroke="#7dd3fc" stroke-width="1.4" stroke-linecap="round" stroke-opacity="0.8" />
    </svg>
  </span>
</template>
