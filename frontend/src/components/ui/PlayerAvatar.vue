<script setup lang="ts">
import { ref, computed, watch } from 'vue';
import { positionTextClass } from '@/components/trades/tradeUi';

const props = withDefaults(
  defineProps<{
    src?: string | null;
    name?: string | null;
    position?: string | null;
    size?: 'xs' | 'sm' | 'md' | 'lg';
  }>(),
  {
    src: null,
    name: '',
    position: '',
    size: 'sm',
  }
);

const imgFailed = ref(false);

watch(
  () => props.src,
  () => {
    imgFailed.value = false;
  }
);

const resolvedSrc = computed(() => {
  if (!props.src) return null;
  const baseUrl = import.meta.env.VITE_API_BASE_URL || '';
  if (props.src.startsWith('/api/') && baseUrl) {
    return `${baseUrl}${props.src}`;
  }
  return props.src;
});

const hasPhoto = computed(() => Boolean(resolvedSrc.value && !imgFailed.value));

const sizeClass = computed(() => {
  switch (props.size) {
    case 'xs':
      return 'w-6 h-6 text-[8px]';
    case 'md':
      return 'w-9 h-9 text-[10px]';
    case 'lg':
      return 'w-10 h-10 text-[11px]';
    case 'sm':
    default:
      return 'w-7 h-7 text-[9px]';
  }
});

const fallbackLabel = computed(() => {
  const pos = (props.position || '').trim().toUpperCase();
  if (pos) return pos.slice(0, 4);
  const parts = (props.name || '').trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  return (parts[0] || '?').slice(0, 2).toUpperCase();
});
</script>

<template>
  <div
    class="rounded-full bg-slate-800/90 border border-slate-700/70 overflow-hidden shrink-0 flex items-center justify-center select-none"
    :class="sizeClass"
  >
    <img
      v-if="hasPhoto"
      :src="resolvedSrc!"
      :alt="name || 'Player'"
      class="w-full h-full object-cover"
      loading="lazy"
      @error="imgFailed = true"
    />
    <span
      v-else
      class="font-bold font-mono leading-none"
      :class="positionTextClass(position)"
    >
      {{ fallbackLabel }}
    </span>
  </div>
</template>
