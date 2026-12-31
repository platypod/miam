<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { api, type Food, type Person, type PublicFound, type PublicSummary } from '../api'
import { onReturn } from '../browsing'
import { keepRecipe, keptRecipes } from '../deciding'
import { duration, foodName, loadFoods } from '../recipe'
import RecipeTabs from '../RecipeTabs.vue'
import { active, here } from '../session'
import { read, write } from '../store'
import { useAction } from '../useAction'
import TasteFilters, { askOver, countOver, NONE } from '../TasteFilters.vue'
import VerdictList from '../VerdictList.vue'

const { busy, error, run } = useAction()
const KEY = `discover:${active.value!.id}`
const filters = reactive({ kind: 'meal', in_season: false, max_minutes: 0, ...read<object>(KEY) })
const over = reactive(NONE())
const count = computed(() => countOver(over) + (filters.max_minutes ? 1 : 0))
const reset = () => { filters.max_minutes = 0; Object.assign(over, NONE()) }
const words = ref('')
const found = ref<PublicFound | null>(null)
const foods = ref(new Map<string, Food>())

let asked = 0
async function load(more = false) {
  const mine = ++asked
  const answer = await api<PublicFound>('POST', here('/public-recipes'), {
    words: words.value.trim().split(/\s+/).filter(Boolean).slice(0, 10).map((w) => w.slice(0, 60)), kind: filters.kind, in_season: filters.in_season, ...(filters.max_minutes ? { max_minutes: filters.max_minutes } : {}), ...askOver(over), skip: more ? found.value!.recipes.length : 0,
  }, 20_000)
  if (mine !== asked) return
  found.value = more ? { ...answer, recipes: [...found.value!.recipes, ...answer.recipes] } : answer
}
const again = (more = false) => { error.value = ''; busy.value = false; return run(() => load(more)) }
// As on the ideas page: the list stays as it was, unless someone's allergies or tastes changed.
const readPeople = () => api<Person[]>('GET', here('/people'), undefined, 20_000).then((p) => JSON.stringify(p)).catch(() => '')
let profiles = ''
onReturn(async () => {
  found.value?.recipes.forEach((r) => { r.kept ??= keptRecipes.get(r.id) ?? null })
  const now = await readPeople()
  if (now && now !== profiles) { profiles = now; void again() }
}, () => { void again(); void readPeople().then((p) => { profiles = p }) })
onMounted(async () => { void again(); void readPeople().then((p) => { profiles = p }); try { foods.value = await loadFoods() } catch { /* names come later */ } })
watch([filters, over], () => { write(KEY, filters); void again() })
let timer = 0
watch(words, () => { clearTimeout(timer); timer = window.setTimeout(() => void again(), 350) })

const keep = (r: PublicSummary) => run(async () => { r.kept = await keepRecipe(r.id) })
const names = (ids: string[] = []) => ids.map((f) => foodName(foods.value.get(f)) || f).join(', ')
const about = (r: PublicSummary) => { const m = (r.prep_minutes ?? 0) + (r.cook_minutes ?? 0); return m ? duration(m) : '' }
/** The reasons that help to choose, already worded for the ideas page. */
const WHY = ['uses_soon', 'all_home', 'likes', 'dislikes', 'in_season']
const why = (r: PublicSummary) => r.reasons.filter((x) => WHY.includes(x.code))
const elsewhere = computed(() => {
  const q = encodeURIComponent(words.value.trim())
  return [['Marmiton', `https://www.marmiton.org/recettes/recherche.aspx?aqt=${q}`], ['750g', `https://www.750g.com/recherche/?q=${q}`], ['Cuisine AZ', `https://www.cuisineaz.com/recettes/recherche_terme.aspx?recherche=${q}`], ['Ricardo', `https://www.ricardocuisine.com/recherche?searchValue=${q}`]] as const
})
</script>

<template>
  <div class="head"><div><h1>{{ $t('recipes.title') }}</h1><span class="soft">{{ active?.name }}</span></div><RouterLink class="button" to="/recipes/new">{{ $t('recipes.add') }}</RouterLink></div>
  <RecipeTabs />
  <input v-model="words" type="search" maxlength="200" enterkeyhint="search" :placeholder="$t('publicRecipes.search')" :aria-label="$t('publicRecipes.search')" />
  <div class="chips">
    <button v-for="k in ['meal', 'starter', 'dessert', 'any']" :key="k" class="small" :class="{ quiet: filters.kind !== k }" :aria-pressed="filters.kind === k" @click="filters.kind = k">{{ $t(`publicRecipes.kinds.${k}`) }}</button>
    <span class="gap" />
    <button class="small" :class="{ quiet: !filters.in_season }" :aria-pressed="filters.in_season" @click="filters.in_season = !filters.in_season">{{ $t('season.filter') }}</button>
  </div>
  <details style="margin-top: 12px">
    <summary>{{ $t('tonight.filters') }}<template v-if="count"> ({{ count }})</template></summary>
    <label>{{ $t('tonight.time') }}<select v-model.number="filters.max_minutes"><option :value="0">–</option><option v-for="m in [15, 30, 45, 60, 90]" :key="m" :value="m">{{ duration(m) }}</option></select></label>
    <p v-if="filters.max_minutes" class="soft">{{ $t('publicRecipes.timeHelp') }}</p>
    <TasteFilters :over="over" :foods="foods" :food-label="$t('publicRecipes.with')" />
    <button v-if="count" type="button" class="quiet small" @click="reset">{{ $t('tonight.reset') }}</button>
  </details>
  <p v-if="error" class="error" role="alert">{{ error }} <button class="quiet small" @click="again()">{{ $t('common.retry') }}</button></p>
  <p v-if="!found && !error" class="soft">{{ $t('common.loading') }}</p>
  <template v-if="found">
    <p v-if="found.empty">{{ $t('publicRecipes.empty') }}</p>
    <p v-else class="soft" role="status">{{ $t('publicRecipes.count', { n: found.count }, found.count) }} <template v-if="found.removed">{{ $t('publicRecipes.removed', { n: found.removed }, found.removed) }}</template></p>
    <article v-for="r in found.recipes" :key="r.id" class="card option">
      <p class="soft" style="margin: 0">{{ [about(r), $t(`publicRecipes.sources.${r.source}`)].filter(Boolean).join(' · ') }}</p>
      <h2><RouterLink :to="`/recipes/discover/${r.id}`">{{ r.title }}</RouterLink></h2>
      <ul v-if="why(r).length" class="reasons"><li v-for="x in why(r)" :key="x.code">{{ $t(`tonight.why.${x.code}`, { foods: names(x.foods), people: (x.people ?? []).join(', ') }) }}</li></ul>
      <VerdictList v-if="r.warnings.length" :list="r.warnings" :foods="foods" />
      <div class="actions">
        <RouterLink v-if="r.kept" class="button quiet small" :to="`/recipes/${r.kept}`">✓ {{ $t('publicRecipes.kept') }}</RouterLink>
        <button v-else class="small" :disabled="busy" :aria-label="`${$t('publicRecipes.keep')} : ${r.title}`" @click="keep(r)">{{ $t('publicRecipes.keep') }}</button>
      </div>
    </article>
    <div v-if="found.recipes.length < found.count" class="actions"><button class="quiet" :disabled="busy" @click="again(true)">{{ $t('publicRecipes.more') }}</button></div>
  </template>
  <template v-if="words.trim()">
    <h2>{{ $t('publicRecipes.elsewhere') }}</h2>
    <div class="chips"><a v-for="[name, url] in elsewhere" :key="name" class="button quiet small" :href="url" target="_blank" rel="noopener noreferrer">{{ name }} ↗</a></div>
    <p class="soft">{{ $t('publicRecipes.elsewhereHelp') }}</p>
  </template>
</template>
