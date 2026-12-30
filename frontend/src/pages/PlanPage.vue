<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { PlaceSummary, RecipeSummary } from '../api'
import type { Kind, Meal } from '../changes'
import { plain, searchWords } from '../recipe'
import { here } from '../session'
import { cached } from '../store'
import SyncState from '../SyncState.vue'
import { useAction } from '../useAction'
import { asDate, change, newId, today, week } from '../week'

const route = useRoute()
const router = useRouter()
const { error, run } = useAction()
const id = route.params.id as string | undefined
const query = (name: string) => String(route.query[name] ?? '')

const form = reactive({ day: query('day') || today(), meal: (query('meal') === 'lunch' ? 'lunch' : 'dinner') as Meal, servings: null as number | null, title: '' })
const kind = ref<Kind>('recipe')
const search = ref('')
const recipes = ref<RecipeSummary[]>([])
const places = ref<PlaceSummary[]>([])
interface Choice { id?: string; stock?: string; portions?: number | null; title: string; servings?: number | null }
const chosen = ref<Choice | null>(null)

const entry = computed(() => week.value?.entries.find((e) => e.id === id))
let filled = false
watch(entry, (e) => {
  if (!e || filled) return
  filled = true
  Object.assign(form, { day: e.day, meal: e.meal, servings: e.scalable ? e.servings : null, title: e.title })
}, { immediate: true })
const free = computed(() => entry.value && !entry.value.recipe_id && !entry.value.place_id)

onMounted(() => {
  if (!id) void run(async () => {
    recipes.value = await cached<RecipeSummary[]>(here('/recipes'))
    places.value = await cached<PlaceSummary[]>(here('/places'))
    // From a recipe or a place: only the day is left to choose.
    const recipe = recipes.value.find((r) => r.id === query('recipe'))
    const place = places.value.find((p) => p.id === query('place'))
    if (recipe) { chosen.value = recipe; form.servings = recipe.servings && (Number(query('for')) || recipe.servings) }
    if (place) { kind.value = 'place'; chosen.value = { id: place.id, title: place.name } }
  })
})

const found = computed<Choice[]>(() => {
  if (kind.value === 'text') return []
  const words = searchWords(search.value)
  const match = (...texts: string[]) => { const text = plain(texts.join(' ')); return words.every((w) => text.includes(w)) }
  return kind.value === 'place'
    ? places.value.filter((p) => match(p.name, p.address, ...p.tags)).map((p) => ({ id: p.id, title: p.name }))
    : [
        // What is really left comes first.
        ...(kind.value === 'leftover' ? (week.value?.stock ?? []).filter((s) => s.leftover && match(s.name)).map((s) => ({ stock: s.id, id: s.recipe_id ?? undefined, title: s.name, portions: s.portions })) : []),
        ...recipes.value.filter((r) => match(r.title, ...r.tags, ...r.foods)),
      ]
})
const canWrite = computed(() => (kind.value === 'text' || kind.value === 'leftover') && !!search.value.trim())

function add(c: Choice) {
  const servings = form.servings ?? c.servings
  change({
    type: 'plan.add', entry: newId(), day: form.day, meal: form.meal, kind: kind.value, title: c.title,
    ...(c.id ? (kind.value === 'place' ? { place_id: c.id } : { recipe_id: c.id }) : {}), ...(c.stock ? { stock: c.stock } : {}), ...(kind.value === 'recipe' && servings ? { servings } : {}),
  })
  leave()
}
const save = () => {
  if (chosen.value) return add(chosen.value)
  change({ type: 'plan.edit', entry: id!, day: form.day, meal: form.meal, ...(form.servings ? { servings: form.servings } : {}), ...(free.value ? { title: form.title } : {}) })
  leave()
}
const remove = () => { change({ type: 'plan.delete', entry: id! }); leave() }
const leave = () => router.replace({ path: '/week', query: { from: form.day } })
</script>

<template>
  <div class="head"><h1>{{ id ? entry?.title ?? '' : chosen?.title ?? $t('week.add') }}</h1></div>
  <SyncState />
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-if="id && week && !entry">{{ $t('errors.not_found') }}</p>
  <form v-else @submit.prevent="save">
    <div class="two">
      <label>{{ $t('visits.date') }}<input v-model="form.day" type="date" required /></label>
      <label>{{ $t('week.meal') }}<select v-model="form.meal"><option value="lunch">{{ $t('week.lunch') }}</option><option value="dinner">{{ $t('week.dinner') }}</option></select></label>
    </div>
    <label v-if="free">{{ $t('common.name') }}<input v-model="form.title" required maxlength="200" /></label>
    <div v-if="form.servings" class="line">
      <span>{{ $t('recipes.servings') }}</span>
      <div class="stepper" role="group" :aria-label="$t('recipes.servings')">
        <button type="button" class="quiet" :aria-label="$t('recipes.fewer')" :disabled="form.servings <= 1" @click="form.servings--">−</button>
        <output>{{ form.servings }}</output>
        <button type="button" class="quiet" :aria-label="$t('recipes.more')" :disabled="form.servings >= 1000" @click="form.servings++">+</button>
      </div>
    </div>
    <p v-if="entry?.listed" class="soft">{{ $t('week.listFollows') }}</p>
    <div v-if="id || chosen" class="actions">
      <button>{{ $t(id ? 'common.save' : 'week.add') }}</button>
      <button type="button" class="quiet" @click="router.back()">{{ $t('common.cancel') }}</button>
      <button v-if="id" type="button" class="danger" @click="remove">{{ $t('week.remove') }}</button>
    </div>
  </form>

  <template v-if="!id && !chosen">
    <div class="chips" role="group">
      <button v-for="k in (['recipe', 'place', 'leftover', 'text'] as const)" :key="k" class="small" :class="{ quiet: kind !== k }" :aria-pressed="kind === k" @click="kind = k">{{ $t(`week.kind.${k}`) }}</button>
    </div>
    <form style="margin-top: 12px" @submit.prevent="canWrite && add({ title: search.trim() })">
      <input v-model="search" :type="kind === 'text' ? 'text' : 'search'" maxlength="200" :placeholder="$t(`week.search.${kind}`)" :aria-label="$t(`week.search.${kind}`)" />
      <button v-if="canWrite" class="quiet">{{ $t('week.write', { title: search.trim() }) }}</button>
    </form>
    <ul v-if="found.length" class="list" style="margin-top: 12px">
      <li v-for="c in found" :key="c.stock ?? c.id" class="link"><button class="line" @click="add(c)"><span>{{ c.title }}</span><span v-if="c.servings && kind === 'recipe'" class="soft">{{ $t('week.for', { n: c.servings }) }}</span><span v-if="c.stock" class="soft">{{ [$t('stock.title'), c.portions ? $t('week.for', { n: c.portions }) : ''].filter(Boolean).join(' · ') }}</span></button></li>
    </ul>
    <p v-else-if="kind !== 'text'" class="soft">{{ $t(kind === 'place' ? 'places.noMatch' : 'recipes.noMatch') }}</p>
    <p><RouterLink :to="{ path: '/tonight', query: { day: form.day, meal: form.meal } }">{{ $t('tonight.idea') }} ›</RouterLink></p>
    <p class="soft">{{ $d(asDate(form.day), 'long') }} · {{ $t(`week.${form.meal}`) }}</p>
  </template>
</template>
