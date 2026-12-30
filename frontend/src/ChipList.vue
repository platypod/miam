<script setup lang="ts">
/** Several choices among a few. */
defineProps<{ options: { value: string; label: string }[]; label: string }>()
const chosen = defineModel<string[]>({ required: true })
const toggle = (v: string) => { chosen.value = chosen.value.includes(v) ? chosen.value.filter((x) => x !== v) : [...chosen.value, v] }
</script>

<template>
  <div class="chips" role="group" :aria-label="label" style="margin-top: 0">
    <button v-for="o in options" :key="o.value" type="button" class="small" :class="{ quiet: !chosen.includes(o.value) }" :aria-pressed="chosen.includes(o.value)" @click="toggle(o.value)">{{ o.label }}</button>
  </div>
</template>
