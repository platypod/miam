<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import type { Food, RecipeSummary } from '../api'
import type { Place, Stock } from '../changes'
import HomeTabs from '../HomeTabs.vue'
import { foodName, loadFoods } from '../recipe'
import { active, here } from '../session'
import { FREEZER_DAYS, isLate, isRisky, isSoon, stockAmount, stockName } from '../stock'
import { cached } from '../store'
import SyncState from '../SyncState.vue'
import { addDays, asDate, change, live, newId, today, useLive, week } from '../week'

useLive()
const UNITS = ['g', 'kg', 'cl', 'l', 'packet', 'jar', 'can', 'bottle', 'carton', 'slice', 'bunch']
const foods = ref(new Map<string, Food>())
const recipes = ref<RecipeSummary[]>([])
onMounted(async () => {
  try { foods.value = await loadFoods(); recipes.value = await cached<RecipeSummary[]>(here('/recipes')) } catch { /* names and ideas come later */ }
})
const name = (s: Stock) => stockName(s, foods.value)
const all = computed(() => week.value?.stock ?? [])
const groups = computed(() => {
  const rest = all.value.filter((s) => !isLate(s) && !isSoon(s))
  return [
    { key: 'check', list: all.value.filter(isLate) },
    { key: 'soon', list: all.value.filter(isSoon) },
    ...(['fridge', 'freezer', 'pantry'] as const).map((place) => ({ key: place, list: rest.filter((s) => s.place === place) })),
  ].filter((g) => g.list.length)
})
/** Recipes that use the most of what cannot wait. */
const ideas = computed(() => {
  const soon = new Set(all.value.filter(isSoon).map((s) => s.food).filter((f) => f !== null))
  return recipes.value.map((r) => ({ r, uses: r.foods.filter((f) => soon.has(f)) })).filter((i) => i.uses.length).sort((a, b) => b.uses.length - a.uses.length).slice(0, 3)
})

const added = ref('')
const add = () => {
  if (added.value.trim()) change({ type: 'stock.add', stock: newId(), name: added.value.trim() })
  added.value = ''
}
const gone = ref<Stock | null>(null)
const finish = (s: Stock) => { change({ type: 'stock.remove', stock: s.id }); gone.value = s; editing.value = '' }
const buyAgain = () => { change({ type: 'item.add', item: newId(), name: name(gone.value!) }); gone.value = null }
const undo = () => {
  const { id: _, food: _f, recipe_id, portions, ...s } = gone.value!
  change({ type: 'stock.add', stock: newId(), ...s, name: name(gone.value!), ...(recipe_id ? { recipe_id } : {}), ...(portions ? { portions } : {}) })
  gone.value = null
}
const stillGood = (s: Stock) => change({ type: 'stock.set', stock: s.id, expires_on: addDays(today(), 2), estimated: true })

const editing = ref('')
const form = reactive({ name: '', quantity: '' as number | '', unit: '', place: 'fridge' as Place, expires_on: '' })
const edit = (s: Stock) => { editing.value = s.id; Object.assign(form, { name: name(s), quantity: s.quantity ?? '', unit: s.unit ?? '', place: s.place, expires_on: s.expires_on ?? '' }) }
const units = computed(() => [...new Set([...UNITS, ...(form.unit ? [form.unit] : [])])])
/** Freezing or thawing changes how long it keeps. The date can still be corrected before saving. */
function moved(s: Stock) {
  if (form.place === s.place) form.expires_on = s.expires_on ?? ''
  else if (form.place === 'freezer') form.expires_on = addDays(today(), FREEZER_DAYS)
  else if (s.place === 'freezer') form.expires_on = addDays(today(), 1)
}
function save(s: Stock) {
  const quantity = form.quantity || null
  const unit = quantity ? form.unit || null : null
  const date = form.expires_on || null
  change({
    type: 'stock.set', stock: s.id,
    ...(form.name.trim() !== name(s) ? { name: form.name.trim() } : {}), ...(quantity !== s.quantity || unit !== s.unit ? { quantity, unit } : {}),
    ...(form.place !== s.place ? { place: form.place, ...(s.place === 'freezer' ? { thawed: true } : {}) } : {}),
    ...(date !== s.expires_on ? { expires_on: date, estimated: form.place !== s.place } : {}),
  })
  editing.value = ''
}
</script>

<template>
  <div class="head"><div><h1>{{ $t('stock.title') }}</h1><span class="soft">{{ active?.name }}</span></div></div>
  <HomeTabs />
  <SyncState />
  <form class="add" @submit.prevent="add">
    <input v-model="added" maxlength="500" list="foods" enterkeyhint="done" :placeholder="$t('shopping.hint')" :aria-label="$t('stock.add')" />
    <button>{{ $t('recipes.add') }}</button>
    <datalist id="foods"><option v-for="f in foods.values()" :key="f.id" :value="foodName(f)" /></datalist>
  </form>
  <div v-if="gone" class="notice" style="margin-top: 12px" role="status">
    {{ $t('stock.gone', { name: name(gone) }) }}
    <div class="actions" style="margin-top: 6px"><button v-if="!gone.leftover" class="small" @click="buyAgain">{{ $t('stock.buyAgain') }}</button><button class="quiet small" @click="undo">{{ $t('stock.undo') }}</button><button class="quiet small" @click="gone = null">OK</button></div>
  </div>
  <p v-if="!week" class="soft">{{ $t(live.online ? 'common.loading' : 'errors.offline') }}</p>
  <p v-else-if="!all.length">{{ $t('stock.empty') }}</p>
  <section v-for="g in groups" :key="g.key">
    <h2>{{ $t(`stock.${g.key}`) }}</h2>
    <p v-if="g.key === 'check'" class="soft">{{ $t('stock.checkHelp') }}</p>
    <ul class="list">
      <li v-for="s in g.list" :key="s.id" class="item">
        <form v-if="editing === s.id" class="fix" @submit.prevent="save(s)">
          <label>{{ $t('common.name') }}<input v-model="form.name" required maxlength="500" /></label>
          <div class="two">
            <label>{{ $t('fix.quantity') }}<input v-model.number="form.quantity" type="number" min="0.01" step="any" inputmode="decimal" /></label>
            <label>{{ $t('fix.unit') }}<select v-model="form.unit"><option value=""></option><option v-for="u in units" :key="u" :value="u">{{ $t(`units.${u}`) }}</option></select></label>
            <label>{{ $t('stock.place') }}<select v-model="form.place" @change="moved(s)"><option value="fridge">{{ $t('stock.fridge') }}</option><option value="freezer" :disabled="s.thawed || (isLate(s) && s.place !== 'freezer')">{{ $t('stock.freezer') }}</option><option value="pantry">{{ $t('stock.pantry') }}</option></select></label>
            <label>{{ $t('stock.until') }}<input v-model="form.expires_on" type="date" /></label>
          </div>
          <p v-if="s.thawed" class="soft">{{ $t('stock.thawed') }}</p>
          <div class="actions" style="margin: 0"><button>{{ $t('common.save') }}</button><button type="button" class="quiet" @click="editing = ''">{{ $t('common.cancel') }}</button></div>
        </form>
        <template v-else>
          <span class="grow">{{ s.leftover ? $t('week.leftoverOf', { title: name(s) }) : name(s) }} <strong>{{ stockAmount(s) }}</strong>
            <span v-if="s.expires_on || s.portions" class="soft block">{{ [s.portions ? $t('week.for', { n: s.portions }) : '', s.expires_on ? $t(isLate(s) && !s.estimated ? 'stock.passed' : s.estimated ? 'stock.about' : 'stock.before', { date: $d(asDate(s.expires_on), 'short') }) : ''].filter(Boolean).join(' · ') }}</span>
          </span>
          <button v-if="isLate(s) && s.estimated && !isRisky(s, foods)" class="quiet small" @click="stillGood(s)">{{ $t('stock.stillGood') }}</button>
          <button class="quiet small" :aria-label="`${$t('stock.finished')} ${name(s)}`" @click="finish(s)">{{ $t('stock.finished') }}</button>
          <button class="more" :aria-label="`${$t('recipes.edit')} ${name(s)}`" @click="edit(s)">⋯</button>
        </template>
      </li>
    </ul>
    <template v-if="g.key === 'soon' && ideas.length">
      <p class="soft" style="margin-top: 12px">{{ $t('stock.ideas') }}</p>
      <ul class="list"><li v-for="{ r, uses } in ideas" :key="r.id" class="link"><RouterLink :to="`/recipes/${r.id}`">{{ r.title }}<span class="soft block">{{ $t('stock.uses', { foods: uses.map((f) => foodName(foods.get(f))).join(', ') }) }}</span></RouterLink></li></ul>
    </template>
  </section>
</template>
