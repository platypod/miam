<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, type Food, type Person, type Reason, type Tonight, type TonightOption } from '../api'
import type { Meal } from '../changes'
import { cuisineName } from '../cuisines'
import { asCandidate, isListed, keepPlace, planned, shortlist, toggle } from '../deciding'
import { locate, position, showDistance } from '../position'
import { duration, foodName, loadFoods } from '../recipe'
import { active, here } from '../session'
import { read, write } from '../store'
import { eatAt, nextMeal } from '../tonight'
import { useAction } from '../useAction'
import VerdictList from '../VerdictList.vue'
import { asDate, change, today, week } from '../week'

const { t, d, n, locale } = useI18n()
const route = useRoute()
const router = useRouter()
const { busy, error, run } = useAction()
const meal = ref<Meal>(nextMeal(route.query.day, route.query.meal).meal)
const when = computed(() => nextMeal(route.query.day, meal.value))
const KEY = `tonight:${active.value!.id}`
const filters = reactive({ where: 'any', max_minutes: 0, max_distance: 3000, budget: 0, away: [] as string[], guests: [] as string[], ...read<object>(KEY) })
const people = ref<Person[]>([])
const foods = ref(new Map<string, Food>())
const found = ref<Tonight | null>(null)
const seen = ref<string[]>([])
const rules = ref<Record<string, number>>({})

// Members eat unless said otherwise, guests only when said so.
const eats = (p: Person) => (p.guest ? filters.guests.includes(p.id) : !filters.away.includes(p.id))
const eating = computed(() => people.value.filter(eats))
const unfilled = computed(() => eating.value.filter((p) => !p.filled).map((p) => p.name))
function flip(p: Person) {
  const list = p.guest ? 'guests' : 'away'
  filters[list] = filters[list].includes(p.id) ? filters[list].filter((x) => x !== p.id) : [...filters[list], p.id]
}

let asked = 0
async function load() {
  const mine = ++asked
  const at = position.at
  const answer = await api<Tonight>('POST', here('/tonight'), {
    people: eating.value.map((p) => p.id), at: eatAt(when.value), where: filters.where, max_distance: filters.max_distance, seen: seen.value,
    ...(filters.max_minutes ? { max_minutes: filters.max_minutes } : {}), ...(filters.budget ? { budget: filters.budget } : {}), ...(at ? { lat: at.lat, lon: at.lon } : {}),
  }, 20_000)
  if (mine === asked) found.value = answer // two quick changes: only the last one counts
}
const again = async () => { error.value = ''; busy.value = false; await run(load) }
onMounted(async () => {
  if (!await run(async () => {
    people.value = await api<Person[]>('GET', here('/people'), undefined, 20_000)
    foods.value = await loadFoods()
  })) return
  await again()
  watch([filters, meal], () => { write(KEY, filters); seen.value = []; void again() })
})
const others = () => { seen.value = [...seen.value, ...found.value!.options.map((o) => o.key)]; void again().then(() => scrollTo({ top: 0 })) }
const restart = () => { seen.value = []; void again() }
const aroundMe = async () => { try { await locate() } catch (e) { error.value = t(`errors.${e}`); return } seen.value = []; await again() }
const showRules = () => run(async () => { rules.value = await api('GET', here('/tonight/rules')) })

const already = computed(() => week.value?.entries.filter((e) => e.day === when.value.day && e.meal === meal.value) ?? [])
const names = (ids: string[]) => ids.map((f) => foodName(foods.value.get(f)) || f).join(', ')
function reason(r: Reason): string {
  return t(`tonight.why.${r.code}`, {
    n: r.code === 'minutes' ? duration(r.n!) : r.code === 'price' ? n(r.n!, 'money') : r.code === 'rating' ? r.n!.toLocaleString(locale.value) : r.n ?? '',
    foods: names(r.foods ?? []), people: (r.people ?? []).join(', '), date: r.date ? d(asDate(r.date), 'short') : '',
    distance: r.metres === undefined ? '' : showDistance(r.metres), place: r.place ?? '', cuisines: (r.cuisines ?? []).map(cuisineName).join(', '),
  }, r.code === 'missing' ? r.n! : 1)
}
const kind = (o: TonightOption) => (o.kind === 'leftover' ? t('week.kind.leftover') : o.home ? t('tonight.home') : [t('tonight.out'), ...(o.cuisine ?? []).slice(0, 2).map(cuisineName)].join(' · '))
const target = (o: TonightOption) => (o.recipe_id ? { path: `/recipes/${o.recipe_id}`, query: o.servings && eating.value.length ? { for: eating.value.length } : {} } : o.place_id ? `/places/${o.place_id}` : null)
const eat = (o: TonightOption) => run(async () => {
  const chosen = { ...asCandidate(o) }
  if (o.found) Object.assign(chosen, { kind: 'place', place_id: await keepPlace(o.found) })
  change(planned(chosen, when.value.day, meal.value, o.servings ? eating.value.length : 0))
  router.push({ path: '/week', query: { from: when.value.day } })
})
const removed = computed(() => Object.entries(found.value?.removed ?? {}).map(([k, count]) => t(`tonight.removed.${k}`, { n: count }, count)).join(' · '))
</script>

<template>
  <div class="head"><div><h1>{{ $t('tonight.title') }}</h1><span class="soft">{{ $d(asDate(when.day), 'weekday') }}<template v-if="when.day === today()"> · {{ $t('week.today') }}</template></span></div>
    <RouterLink class="button quiet small" :to="{ path: '/decide', query: when }">{{ $t('decide.title') }}<template v-if="shortlist.list.length"> ({{ shortlist.list.length }})</template></RouterLink>
  </div>
  <div class="chips" style="margin-top: 0">
    <button v-for="m in (['lunch', 'dinner'] as const)" :key="m" class="small" :class="{ quiet: meal !== m }" :aria-pressed="meal === m" @click="meal = m">{{ $t(`week.${m}`) }}</button>
    <span class="gap" />
    <button v-for="w in ['any', 'home', 'out']" :key="w" class="small" :class="{ quiet: filters.where !== w }" :aria-pressed="filters.where === w" @click="filters.where = w">{{ $t(`tonight.where.${w}`) }}</button>
  </div>
  <div v-if="people.length" class="chips" role="group" :aria-label="$t('tonight.who')">
    <button v-for="p in people" :key="p.id" class="small" :class="{ quiet: !eats(p) }" :aria-pressed="eats(p)" @click="flip(p)">{{ p.name }}</button>
    <RouterLink class="button quiet small" to="/people">{{ $t('people.title') }} ›</RouterLink>
  </div>
  <p v-if="unfilled.length" class="notice">{{ $t('tonight.unfilled', { names: unfilled.join(', ') }) }}</p>
  <details style="margin-top: 12px">
    <summary>{{ $t('tonight.limits') }}</summary>
    <div class="three">
      <label>{{ $t('tonight.time') }}<select v-model.number="filters.max_minutes"><option :value="0">–</option><option v-for="m in [15, 30, 45, 60, 90]" :key="m" :value="m">{{ duration(m) }}</option></select></label>
      <label>{{ $t('discover.radius') }}<select v-model.number="filters.max_distance"><option v-for="r in [500, 1000, 3000, 10000, 30000]" :key="r" :value="r">{{ showDistance(r) }}</option></select></label>
      <label>{{ $t('tonight.budget') }}<select v-model.number="filters.budget"><option :value="0">–</option><option v-for="b in [15, 25, 40, 60, 100]" :key="b" :value="b">{{ b }} €</option></select></label>
    </div>
  </details>
  <p v-if="filters.where !== 'home'" class="soft">
    <template v-if="position.at">{{ position.label ? $t('discover.around', { where: position.label }) : $t('discover.aroundYou') }}</template>
    <button v-else class="quiet small" @click="aroundMe">{{ $t('tonight.locate') }}</button>
  </p>
  <p v-if="already.length" class="notice">{{ $t('tonight.already', { titles: already.map((e) => e.title).join(', ') }) }}</p>
  <p v-if="error" class="error" role="alert">{{ error }} <button class="quiet small" @click="again">{{ $t('common.retry') }}</button></p>
  <p v-if="!found && !error" class="soft">{{ $t('common.loading') }}</p>

  <template v-if="found">
    <article v-for="o in found.options" :key="o.key" class="card option">
      <p class="soft" style="margin: 0">{{ kind(o) }}</p>
      <h2><RouterLink v-if="target(o)" :to="target(o)!">{{ o.title }}</RouterLink><template v-else>{{ o.title }}</template></h2>
      <ul class="reasons"><li v-for="(r, i) in o.reasons" :key="i">{{ reason(r) }}</li></ul>
      <VerdictList v-if="o.warnings.length" :list="o.warnings" :foods="foods" />
      <div class="actions">
        <button :disabled="busy" :aria-label="`${$t('tonight.eat')} ${o.title}`" @click="eat(o)">{{ $t('tonight.eat') }}</button>
        <button class="quiet" :aria-pressed="isListed(o.key)" :aria-label="`${$t('tonight.compare')} ${o.title}`" @click="toggle(asCandidate(o))">{{ isListed(o.key) ? `✓ ${$t('tonight.listed')}` : $t('tonight.compare') }}</button>
      </div>
    </article>
    <p v-if="!found.options.length">{{ $t(seen.length ? 'tonight.noMore' : 'tonight.nothing') }}</p>
    <div class="actions">
      <button v-if="found.more" class="quiet" :disabled="busy" @click="others">{{ $t('tonight.others') }}</button>
      <button v-if="seen.length" class="quiet" :disabled="busy" @click="restart">{{ $t('tonight.restart') }}</button>
      <RouterLink v-if="shortlist.list.length > 1" class="button" :to="{ path: '/decide', query: when }">{{ $t('tonight.decide', { n: shortlist.list.length }) }}</RouterLink>
    </div>
    <p v-if="removed" class="soft">{{ $t('tonight.removedTitle') }} {{ removed }}.</p>
    <details @toggle.once="showRules"><summary>{{ $t('tonight.rules') }}</summary>
      <p class="soft">{{ $t('tonight.rulesHelp') }}</p>
      <ul class="plain soft"><li v-for="(points, code) in rules" v-show="points" :key="code">{{ $t(`tonight.rule.${code}`) }} : {{ points > 0 ? '+' : '−' }}{{ Math.abs(points).toLocaleString(locale) }}</li></ul>
    </details>
  </template>
</template>
