<script setup lang="ts">
const value = defineModel<number | null>({ default: null })
defineProps<{ readonly?: boolean; label?: string }>()
// Tapping the current rating removes it.
const set = (n: number) => { value.value = value.value === n ? null : n }
const shown = (n: number) => ((value.value ?? 0) >= n ? '★' : (value.value ?? 0) >= n - 0.5 ? '⯪' : '☆')
</script>

<template>
  <span v-if="readonly" class="stars" role="img" :aria-label="`${value ?? 0}/5`">★ {{ value }}</span>
  <span v-else class="stars" role="group" :aria-label="label ?? $t('places.rating')">
    <button v-for="n in 5" :key="n" type="button" class="star" :aria-label="`${n}/5`" :aria-pressed="value === n" @click="set(n)">{{ shown(n) }}</button>
  </span>
</template>
