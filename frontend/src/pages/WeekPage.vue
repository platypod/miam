<script setup lang="ts">
import { computed, nextTick, watch } from 'vue'
import { useRoute } from 'vue-router'
import type { Entry } from '../changes'
import { active } from '../session'
import SyncState from '../SyncState.vue'
import { addDays, asDate, live, today, useLive, week } from '../week'

useLive()
const route = useRoute()
const monday = (day: string) => addDays(day, -((asDate(day).getDay() + 6) % 7))
const first = computed(() => monday(/^\d{4}-\d\d-\d\d$/.test(String(route.query.from)) && !isNaN(+asDate(String(route.query.from))) ? String(route.query.from) : today()))
const days = computed(() => Array.from({ length: 7 }, (_, n) => addDays(first.value, n)))
const at = (day: string, meal: string) => week.value?.entries.filter((e) => e.day === day && e.meal === meal) ?? []
// Opens on today, not on the days gone by.
const stop = watch(week, (ready) => {
  if (!ready) return
  void nextTick(() => { stop(); if (!route.query.from) document.querySelector('.day.past ~ .day.today')?.scrollIntoView() })
}, { immediate: true })
const target = (e: Entry) => (e.recipe_id ? { path: `/recipes/${e.recipe_id}`, query: e.kind === 'recipe' && e.scalable && e.servings ? { for: e.servings } : {} } : e.place_id ? `/places/${e.place_id}` : `/week/${e.id}`)
</script>

<template>
  <div class="head">
    <div><h1>{{ $t('week.title') }}</h1><span class="soft">{{ active?.name }}</span></div>
    <div class="stepper">
      <RouterLink class="button quiet small" :to="{ query: { from: addDays(first, -7) } }" replace :aria-label="$t('week.previous')">‹</RouterLink>
      <RouterLink class="button quiet small" :to="{ query: {} }" replace>{{ $d(asDate(first), 'short') }}</RouterLink>
      <RouterLink class="button quiet small" :to="{ query: { from: addDays(first, 7) } }" replace :aria-label="$t('week.next')">›</RouterLink>
    </div>
  </div>
  <SyncState />
  <p v-if="!week" class="soft">{{ $t(live.online ? 'common.loading' : 'errors.offline') }}</p>
  <template v-else>
    <section v-for="day in days" :key="day" class="card day" :class="{ today: day === today(), past: day < today() }">
      <h2>{{ $d(asDate(day), 'weekday') }}<span v-if="day === today()" class="soft"> · {{ $t('week.today') }}</span></h2>
      <div v-for="meal in ['lunch', 'dinner']" :key="meal" class="meal">
        <span class="soft">{{ $t(`week.${meal}`) }}</span>
        <div>
          <div v-for="e in at(day, meal)" :key="e.id" class="line">
            <RouterLink :to="target(e)">{{ e.kind === 'leftover' ? $t('week.leftoverOf', { title: e.title }) : e.title }}<span v-if="e.kind === 'recipe' && e.scalable" class="soft"> · {{ $t('week.for', { n: e.servings }) }}</span><span v-if="e.kind === 'place'" class="soft"> · {{ $t('week.out') }}</span></RouterLink>
            <RouterLink class="more" :to="`/week/${e.id}`" :aria-label="`${$t('recipes.edit')} ${e.title}`">⋯</RouterLink>
          </div>
        </div>
        <RouterLink class="more" :to="{ path: '/week/add', query: { day, meal } }" :aria-label="`${$t('recipes.add')} ${$t(`week.${meal}`)} ${$d(asDate(day), 'weekday')}`">+</RouterLink>
      </div>
    </section>
  </template>
</template>
