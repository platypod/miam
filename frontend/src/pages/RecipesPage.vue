<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import type { Food, RecipeSummary } from '../api'
import { duration, foodName, inSeason, loadFoods, monthName, plain, searchWords, thisMonth } from '../recipe'
import { active, here } from '../session'
import { cached } from '../store'
import RecipeTabs from '../RecipeTabs.vue'
import { useAction } from '../useAction'

const { error, run } = useAction()
const recipes = ref<RecipeSummary[] | null>(null)
const foods = ref(new Map<string, Food>())
const search = ref('')
const tag = ref('')
const season = ref(false)
onMounted(() => run(async () => {
  [recipes.value, foods.value] = await Promise.all([cached<RecipeSummary[]>(here('/recipes')), loadFoods()])
}))

const tags = computed(() => [...new Set(recipes.value?.flatMap((r) => r.tags))].sort((a, b) => a.localeCompare(b)))
// At least one fruit or vegetable of the month, and none out of season.
const seasonal = (r: RecipeSummary) => { const { good, bad } = inSeason(r.seasonal ?? [], foods.value, thisMonth()); return good.length > 0 && !bad.length }
const hasSeasons = computed(() => recipes.value?.some((r) => r.seasonal?.length))
const nowGrowing = computed(() => inSeason([...foods.value.keys()], foods.value, thisMonth()).good.map((f) => foodName(foods.value.get(f))).sort((a, b) => a.localeCompare(b)).join(', '))
// Every word typed must be found somewhere: title, tag or ingredient, in either language.
const searchable = computed(() => (recipes.value ?? []).map((r) => ({
  recipe: r,
  text: plain([r.title, ...r.tags, ...r.foods.flatMap((f) => { const food = foods.value.get(f); return food ? [food.fr, food.en] : [] })].join(' ')),
})))
const found = computed(() => {
  const words = searchWords(search.value)
  return searchable.value.filter(({ recipe, text }) => (!tag.value || recipe.tags.includes(tag.value)) && (!season.value || seasonal(recipe)) && words.every((w) => text.includes(w))).map((s) => s.recipe)
})
const about = (r: RecipeSummary) => {
  const minutes = (r.prep_minutes ?? 0) + (r.cook_minutes ?? 0)
  return [minutes ? duration(minutes) : '', ...r.tags].filter(Boolean).join(' · ')
}
// Says why a recipe came up when its title alone does not.
const because = (r: RecipeSummary) => {
  const words = searchWords(search.value).filter((w) => !plain(r.title).includes(w))
  return r.foods.map((f) => foodName(foods.value.get(f))).filter((name) => words.some((w) => plain(name).includes(w))).join(', ')
}
</script>

<template>
  <div class="head">
    <div><h1>{{ $t('recipes.title') }}</h1><span class="soft">{{ active?.name }}</span></div>
    <RouterLink class="button" to="/recipes/new">{{ $t('recipes.add') }}</RouterLink>
  </div>
  <RecipeTabs />
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-else-if="!recipes" class="soft">{{ $t('common.loading') }}</p>
  <p v-else-if="!recipes.length">{{ $t('recipes.empty') }}</p>
  <template v-else>
    <input v-model="search" type="search" :placeholder="$t('recipes.search')" :aria-label="$t('recipes.search')" />
    <div v-if="tags.length || hasSeasons" class="chips">
      <button v-if="hasSeasons" class="small" :class="{ quiet: !season }" :aria-pressed="season" @click="season = !season">{{ $t('season.filter') }}</button>
      <button v-for="name in tags" :key="name" class="small" :class="{ quiet: tag !== name }" :aria-pressed="tag === name" @click="tag = tag === name ? '' : name">{{ name }}</button>
    </div>
    <p v-if="season" class="soft">{{ $t('season.now', { month: monthName(), foods: nowGrowing }) }}</p>
    <p v-if="!found.length" role="status">{{ $t('recipes.noMatch') }}</p>
    <ul v-else class="list" style="margin-top: 12px">
      <li v-for="r in found" :key="r.id" class="link">
        <RouterLink :to="`/recipes/${r.id}`">
          <img v-if="r.photo_id" class="thumb" :src="`/api${here(`/photos/${r.photo_id}`)}`" alt="" loading="lazy" />
          {{ r.title }}
          <span v-if="about(r)" class="soft block">{{ about(r) }}</span>
          <span v-if="search && because(r)" class="soft block">{{ because(r) }}</span>
          <span v-if="r.shared_by" class="soft block">{{ $t('recipes.sharedBy', { name: r.shared_by }) }}</span>
        </RouterLink>
      </li>
    </ul>
  </template>
</template>
