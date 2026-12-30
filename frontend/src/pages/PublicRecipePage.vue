<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, type Food, type PublicRecipe } from '../api'
import { keepRecipe } from '../deciding'
import { duration, loadFoods } from '../recipe'
import { here } from '../session'
import { useAction } from '../useAction'
import VerdictList from '../VerdictList.vue'

const route = useRoute()
const router = useRouter()
const { busy, error, run } = useAction()
const recipe = ref<PublicRecipe | null>(null)
const foods = ref(new Map<string, Food>())
onMounted(() => run(async () => {
  [recipe.value, foods.value] = await Promise.all([api<PublicRecipe>('GET', here(`/public-recipes/${route.params.id}`), undefined, 20_000), loadFoods()])
}))
const keep = () => run(async () => { router.replace(`/recipes/${await keepRecipe(recipe.value!.id)}`) })
const heading = (line: string) => line.endsWith(':')
</script>

<template>
  <p><a href="#" @click.prevent="router.back()">‹ {{ $t('common.back') }}</a></p>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-else-if="!recipe" class="soft">{{ $t('common.loading') }}</p>
  <template v-if="recipe">
    <h1>{{ recipe.title }}</h1>
    <p class="soft">{{ $t('publicRecipes.from', { source: $t(`publicRecipes.credits.${recipe.source}`) }) }} · <a :href="recipe.url" target="_blank" rel="noopener noreferrer">{{ $t('recipes.open') }}</a></p>
    <p v-if="recipe.prep_minutes || recipe.cook_minutes || recipe.servings" class="soft">{{ [recipe.prep_minutes && $t('recipes.prepTime', { time: duration(recipe.prep_minutes) }), recipe.cook_minutes && $t('recipes.cookTime', { time: duration(recipe.cook_minutes) }), recipe.servings && `${recipe.servings} ${$t('recipes.servings').toLowerCase()}`].filter(Boolean).join(' · ') }}</p>
    <RouterLink v-if="recipe.kept" class="button quiet" :to="`/recipes/${recipe.kept}`">✓ {{ $t('publicRecipes.kept') }}</RouterLink>
    <button v-else :disabled="busy" @click="keep">{{ $t('publicRecipes.keep') }}</button>
    <section v-if="recipe.verdicts.length" class="card" style="margin-top: 12px"><VerdictList :list="recipe.verdicts" :foods="foods" /></section>
    <h2>{{ $t('recipes.ingredients') }}</h2>
    <ul class="list"><li v-for="(line, i) in recipe.lines" :key="i" :class="{ heading: heading(line) }">{{ line }}</li></ul>
    <h2>{{ $t('recipes.steps') }}</h2>
    <ol v-if="recipe.steps.length" class="steps"><li v-for="(s, i) in recipe.steps" :key="i">{{ s }}</li></ol>
    <p v-else class="soft">{{ $t('publicRecipes.stepsLater') }}</p>
  </template>
</template>
