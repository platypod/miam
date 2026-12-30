<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { Food, Recipe, RecipeSummary } from '../api'
import type { Action } from '../changes'
import { used, type Used } from '../cooking'
import { itemAmounts } from '../aisles'
import { loadFoods } from '../recipe'
import { here } from '../session'
import { FREEZER_DAYS, LEFTOVER_DAYS, stockAmount, stockName } from '../stock'
import { cached } from '../store'
import SyncState from '../SyncState.vue'
import { useAction } from '../useAction'
import { addDays, change, newId, sync, today, week } from '../week'

const route = useRoute()
const router = useRouter()
const { error, run } = useAction()
const recipe = ref<Recipe | null>(null)
const foods = ref(new Map<string, Food>())
const uses = ref<Used[]>([])
const leftovers = reactive({ portions: 0, place: 'fridge' as 'fridge' | 'freezer' })

/** The meal this was planned as: the one we came from, or today's or yesterday's. */
const planned = () => {
  const open = (week.value?.entries ?? []).filter((e) => e.kind === 'recipe' && !e.cooked && e.recipe_id === route.params.id)
  return open.find((e) => e.id === route.query.entry) ?? open.filter((e) => e.day <= today() && e.day >= addDays(today(), -1)).at(-1)
}
onMounted(() => run(async () => {
  recipe.value = await cached<Recipe>(here(`/recipes/${route.params.id}`))
  foods.value = await loadFoods()
  if (!week.value) await sync()
  const all = await cached<RecipeSummary[]>(here('/recipes')).catch(() => [])
  const mine = planned()
  const later = new Set((week.value?.entries ?? []).filter((e) => e.kind === 'recipe' && !e.cooked && e.id !== mine?.id && e.day >= today()).flatMap((e) => all.find((r) => r.id === e.recipe_id)?.foods ?? []))
  const people = Number(route.query.for) || mine?.servings || 0
  const factor = Number(route.query.x) || (recipe.value.servings && people ? people / recipe.value.servings : 1)
  uses.value = used(recipe.value.ingredients, factor, week.value?.stock ?? [], (f) => foods.value.get(f)?.days, later)
}))

function save() {
  const actions: Action[] = []
  const entry = planned()?.id ?? newId()
  if (!planned()) actions.push({ type: 'plan.add', entry, day: today(), meal: new Date().getHours() < 16 ? 'lunch' : 'dinner', kind: 'recipe', recipe_id: recipe.value!.id, title: recipe.value!.title, ...(Number(route.query.for) ? { servings: Number(route.query.for) } : {}) })
  actions.push({ type: 'plan.cooked', entry, cooked: true })
  for (const u of uses.value) {
    if (u.finished) actions.push({ type: 'stock.remove', stock: u.stock.id })
    else if (u.left) actions.push({ type: 'stock.set', stock: u.stock.id, quantity: u.left })
  }
  if (leftovers.portions) actions.push({ type: 'stock.add', stock: newId(), name: recipe.value!.title, leftover: true, recipe_id: recipe.value!.id, portions: leftovers.portions, place: leftovers.place, expires_on: addDays(today(), leftovers.place === 'freezer' ? FREEZER_DAYS : LEFTOVER_DAYS), estimated: true })
  change(...actions)
  router.replace('/week')
}
</script>

<template>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="recipe">
    <div class="head"><h1>{{ $t('cooked.title', { title: recipe.title }) }}</h1></div>
    <SyncState />
    <form @submit.prevent="save">
      <section class="card">
        <div class="line"><strong>{{ $t('cooked.leftovers') }}</strong>
          <div class="stepper" role="group" :aria-label="$t('cooked.leftovers')"><button type="button" class="quiet" :aria-label="$t('recipes.fewer')" :disabled="!leftovers.portions" @click="leftovers.portions--">−</button><output>{{ leftovers.portions }}</output><button type="button" class="quiet" :aria-label="$t('recipes.more')" @click="leftovers.portions++">+</button></div>
        </div>
        <label v-if="leftovers.portions" style="margin-top: 10px">{{ $t('stock.place') }}<select v-model="leftovers.place"><option value="fridge">{{ $t('cooked.fridge') }}</option><option value="freezer">{{ $t('stock.freezer') }}</option></select></label>
      </section>
      <section v-if="uses.length">
        <h2>{{ $t('cooked.finished') }}</h2>
        <p class="soft">{{ $t('cooked.help') }}</p>
        <ul class="list">
          <li v-for="u in uses" :key="u.stock.id" class="item"><label class="check"><input v-model="u.finished" type="checkbox" /><span>{{ stockName(u.stock, foods) }} {{ stockAmount(u.stock) }}<span v-if="u.left && !u.finished" class="soft block">{{ $t('cooked.left', { amount: itemAmounts([{ quantity: u.left, unit: u.stock.unit }]) }) }}</span></span></label></li>
        </ul>
      </section>
      <div class="actions"><button>{{ $t('common.save') }}</button><button type="button" class="quiet" @click="router.back()">{{ $t('common.cancel') }}</button></div>
    </form>
  </template>
</template>
