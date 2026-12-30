<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import type { Food, Verdict, Warning } from './api'
import { foodName } from './recipe'

/** What the ingredients say about each person. Never "safe". */
const props = defineProps<{ list: Warning[]; foods: Map<string, Food> }>()
const { t } = useI18n()
const what = (w: Verdict['contains'][number]) => (w.kind === 'food' ? foodName(props.foods.get(w.what)) || w.what : t(`${w.kind === 'diet' ? 'diets' : 'allergens'}.${w.what}`))
const detail = (list: Verdict['contains']) => list.map((w) => `${what(w)} (${w.because.join(', ')})`).join(' ; ')
</script>

<template>
  <ul class="verdicts">
    <li v-for="w in list" :key="w.person" :class="`is-${w.status}`">
      <template v-if="w.status === 'ask'">{{ $t('verdict.ask', { name: w.person }) }}</template>
      <template v-else>
        <strong>{{ w.person || $t('tonight.chosenDiet') }}</strong> :
        <template v-if="w.contains.length">{{ $t('verdict.contains', { what: detail(w.contains) }) }}</template>
        <template v-else-if="w.status === 'not_found'">{{ $t('verdict.not_found') }}</template>
        <template v-if="w.check.length"> {{ $t('verdict.check', { what: detail(w.check) }) }}</template>
        <template v-if="w.status !== 'contains' && w.empty"> {{ $t('verdict.empty') }}</template>
        <template v-if="w.unread.length"> {{ $t('verdict.unread', { lines: w.unread.join(', ') }) }}</template>
      </template>
    </li>
  </ul>
</template>
