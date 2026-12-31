<script setup lang="ts">
import { computed, nextTick, watch } from 'vue'
import { useRoute } from 'vue-router'
import type { Action, Entry } from '../changes'
import { active } from '../session'
import { isLate, isSoon } from '../stock'
import SyncState from '../SyncState.vue'
import { addDays, asDate, change, live, today, useLive, week } from '../week'

useLive()
const route = useRoute()
const monday = (day: string) => addDays(day, -((asDate(day).getDay() + 6) % 7))
const first = computed(() => monday(/^\d{4}-\d\d-\d\d$/.test(String(route.query.from)) && !isNaN(+asDate(String(route.query.from))) ? String(route.query.from) : today()))
const days = computed(() => Array.from({ length: 7 }, (_, n) => addDays(first.value, n)))
const at = (day: string, meal: string) => week.value?.entries.filter((e) => e.day === day && e.meal === meal) ?? []
// Opens on today, not on the days gone by.
const stop = watch(week, (ready) => {
  if (!ready) return
  void nextTick(() => { 
    stop()
    scrollTo(0, 0)
    if (!route.query.from) document.querySelector('.day.past ~ .day.today')?.scrollIntoView()
  })
}, { immediate: true })
const urgent = computed(() => week.value?.stock.filter((s) => isSoon(s) || isLate(s)).length ?? 0)
const canFinish = (e: Entry) => !e.cooked && e.day <= today() && (e.kind === 'leftover' || e.kind === 'recipe')
function finish(e: Entry) {
  const actions: Action[] = [{ type: 'plan.cooked', entry: e.id, cooked: true }]
  if (e.stock_id) actions.push({ type: 'stock.remove', stock: e.stock_id })
  change(...actions)
}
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
    <RouterLink v-if="urgent" class="button quiet" style="width: 100%; margin-bottom: 12px" to="/stock">{{ $t('stock.urgent', { n: urgent }, urgent) }}</RouterLink>
    <section v-for="day in days" :key="day" class="card day" :class="{ today: day === today(), past: day < today() }">
      <h2>{{ $d(asDate(day), 'weekday') }}<span v-if="day === today()" class="soft"> · {{ $t('week.today') }}</span></h2>
      <div v-for="meal in ['lunch', 'dinner']" :key="meal" class="meal">
        <span class="soft">{{ $t(`week.${meal}`) }}</span>
        <div>
          <div v-for="e in at(day, meal)" :key="e.id" class="line">
            <RouterLink :to="target(e)"><span v-if="e.cooked" role="img" :aria-label="$t('cooked.done')">✓ </span>{{ e.kind === 'leftover' ? $t('week.leftoverOf', { title: e.title }) : e.title }}<span v-if="e.kind === 'recipe' && e.scalable" class="soft"> · {{ $t('week.for', { n: e.servings }) }}</span><span v-if="e.kind === 'place'" class="soft"> · {{ $t('week.out') }}</span><span v-if="e.closed && e.day >= today()" class="flag"> · {{ $t('week.closed') }}</span><span v-else-if="e.announced && e.day >= today()" class="flag"> · {{ $t('siteNotices.short') }}</span><span v-else-if="e.maybe_closed?.length && e.day >= today()" class="flag"> · {{ $t('closedDays.maybe') }}</span></RouterLink>
            <RouterLink v-if="canFinish(e) && e.kind === 'recipe' && e.recipe_id" class="button quiet small" :to="{ path: `/recipes/${e.recipe_id}/cooked`, query: { entry: e.id } }">{{ $t('cooked.ask') }}</RouterLink>
            <button v-else-if="canFinish(e)" class="quiet small" @click="finish(e)">{{ $t(e.kind === 'leftover' ? 'cooked.eaten' : 'cooked.ask') }}</button>
            <RouterLink class="more" :to="`/week/${e.id}`" :aria-label="`${$t('recipes.edit')} ${e.title}`">⋯</RouterLink>
          </div>
        </div>
        <RouterLink class="more" :to="{ path: '/week/add', query: { day, meal } }" :aria-label="`${$t('recipes.add')} ${$t(`week.${meal}`)} ${$d(asDate(day), 'weekday')}`">+</RouterLink>
      </div>
    </section>
  </template>
</template>
