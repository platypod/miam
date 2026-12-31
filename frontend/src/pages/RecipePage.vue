<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, ApiError, type Food, type Ingredient, type Linked, type Recipe, type Verdict } from '../api'
import BackLink from '../BackLink.vue'
import IngredientFix from '../IngredientFix.vue'
import VerdictList from '../VerdictList.vue'
import { duration, foodName, formatNumber, inSeason, loadFoods, monthName, scaled, thisMonth } from '../recipe'
import { active, here } from '../session'
import { cached } from '../store'
import StarRating from '../StarRating.vue'
import { useAction } from '../useAction'

const { t } = useI18n()
const router = useRouter()
const route = useRoute()
const path = `/recipes/${route.params.id}`
const { busy, error, run } = useAction()
const recipe = ref<Recipe | null>(null)
const links = ref<Linked[]>([])
const shares = ref<string[]>([])
const sharing = ref(false)
const foods = ref(new Map<string, Food>())
const fixing = ref('')
// Asked each time, never from a copy: an old answer about an allergy is a wrong one.
const verdicts = ref<Verdict[]>([])
const unchecked = ref(false)
async function verify() {
  try { verdicts.value = await api<Verdict[]>('GET', here(`${path}/people`), undefined, 15_000); unchecked.value = false } catch { verdicts.value = []; unchecked.value = true }
}

// Without a number of servings, the same buttons multiply the recipe: ×½, ×1, ×1½…
const wanted = ref(1)
const stepBy = computed(() => (recipe.value?.servings ? 1 : 0.5))
const factor = computed(() => wanted.value / (recipe.value?.servings ?? 1))
const unread = computed(() => recipe.value?.ingredients.filter((i) => i.status === 'unread').length ?? 0)
const shown = computed(() => recipe.value?.ingredients.map((line) => ({ line, ...scaled(line, factor.value) })) ?? [])
const season = computed(() => inSeason(recipe.value?.seasonal ?? [], foods.value, thisMonth()))
const names = (ids: string[]) => ids.map((f) => foodName(foods.value.get(f))).join(', ')
const figures = computed(() => (recipe.value?.nutrition?.kcal == null ? [] : (['protein', 'carbs', 'fat', 'fibre'] as const).map((k) => ({ k, grams: recipe.value!.nutrition![k] ?? 0 }))))
const canFix = (line: Ingredient) => !recipe.value?.shared_by && line.status !== 'heading'
async function fixed() {
  fixing.value = ''
  await run(async () => { recipe.value = await api<Recipe>('GET', here(path)); await verify() })
}

async function load() {
  recipe.value = await cached<Recipe>(here(path))
  if (!recipe.value.shared_by) {
    try {
      links.value = await api<Linked[]>('GET', here('/links'))
      shares.value = await api<string[]>('GET', here(`${path}/shares`))
      sharing.value = true
    } catch (e) {
      // Offline, the recipe is what matters.
      if (!(e instanceof ApiError) || e.code !== 'offline') throw e
      sharing.value = false
    }
  }
}
onMounted(() => run(async () => {
  await load().finally(() => {
    // Planned for more or fewer people than the recipe says.
    const planned = Number(route.query.for)
    wanted.value = recipe.value?.servings ? (planned >= 1 ? planned : recipe.value.servings) : 1
  })
  void verify()
  foods.value = await loadFoods()
}))

const toggle = async (id: string) => {
  await run(() => api(shares.value.includes(id) ? 'DELETE' : 'PUT', here(`${path}/shares/${id}`)).then(load))
}
const remove = () => {
  if (confirm(t('recipes.confirmDelete'))) run(async () => { await api('DELETE', here(path)); router.replace('/recipes') })
}
const keep = () => run(async () => {
  router.replace(`/recipes/${(await api<{ id: string }>('POST', here(`${path}/copy`))).id}`)
})
const drop = () => run(async () => {
  await api('DELETE', here(`${path}/shares/${active.value!.id}`))
  router.replace('/recipes')
})
</script>

<template>
  <BackLink to="/recipes" :label="$t('recipes.title')" />
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="recipe">
    <img v-if="recipe.photo_id" class="cover" :src="`/api${here(`/photos/${recipe.photo_id}`)}`" alt="" />
    <h1>{{ recipe.title }}</h1>
    <p v-if="recipe.shared_by" class="soft">{{ $t('recipes.sharedBy', { name: recipe.shared_by }) }}</p>
    <p v-if="recipe.source_url"><a :href="recipe.source_url" target="_blank" rel="noopener noreferrer">{{ $t('recipes.open') }}</a></p>
    <p v-if="recipe.prep_minutes || recipe.cook_minutes" class="soft">
      <span v-if="recipe.prep_minutes">{{ $t('recipes.prepTime', { time: duration(recipe.prep_minutes) }) }}</span>
      <span v-if="recipe.prep_minutes && recipe.cook_minutes"> · </span>
      <span v-if="recipe.cook_minutes">{{ $t('recipes.cookTime', { time: duration(recipe.cook_minutes) }) }}</span>
    </p>
    <p v-if="recipe.tags.length" class="soft">{{ recipe.tags.join(' · ') }}</p>
    <RouterLink v-if="recipe.steps.length" class="button" style="margin: 8px 0" :to="{ path: `${path}/cook`, query: factor === 1 ? {} : { x: factor } }">{{ $t('recipes.cook') }}</RouterLink>

    <RouterLink class="button quiet" style="margin: 8px 0 8px 8px" :to="{ path: '/week/add', query: { recipe: recipe.id, for: recipe.servings ? wanted : undefined } }">{{ $t('week.add') }}</RouterLink>
    <RouterLink class="button quiet" style="margin: 8px 0 8px 8px" :to="{ path: `${path}/cooked`, query: recipe.servings ? { for: wanted } : { x: factor } }">{{ $t('cooked.button') }}</RouterLink>

    <section v-if="verdicts.length || unchecked" class="card" style="margin-top: 12px"><p v-if="unchecked" class="soft" style="margin: 0">{{ $t('verdict.offline') }}</p><VerdictList v-else :list="verdicts" :foods="foods" /></section>

    <template v-if="recipe.ingredients.length">
      <div class="head" style="margin: 20px 0 8px">
        <h2 style="margin: 0">{{ $t('recipes.ingredients') }}</h2>
        <div class="stepper" role="group" :aria-label="$t('recipes.servings')">
          <button class="quiet small" :aria-label="$t('recipes.fewer')" :disabled="wanted <= stepBy" @click="wanted -= stepBy">−</button>
          <output>{{ recipe.servings ? `${wanted} ${$t('recipes.servings').toLowerCase()}` : `× ${formatNumber(wanted)}` }}</output>
          <button class="quiet small" :aria-label="$t('recipes.more')" :disabled="wanted >= 1000" @click="wanted += stepBy">+</button>
        </div>
      </div>
      <p v-if="unread && !recipe.shared_by" class="soft">{{ $t('recipes.toCheck', { n: unread }, unread) }}</p>
      <ul class="list">
        <li v-for="{ line, text, partial } in shown" :key="line.id" :class="{ heading: line.status === 'heading' }">
          <IngredientFix v-if="fixing === line.id" :line="line" :recipe="recipe.id" :foods="foods" @done="fixed" @cancel="fixing = ''" />
          <component :is="canFix(line) ? 'button' : 'span'" v-else class="line" :title="canFix(line) ? $t('recipes.fixLine') : undefined" @click="canFix(line) && (fixing = line.id)">
            <span>{{ text }}<span v-if="partial" class="soft block">{{ $t('recipes.written', { text: line.raw }) }}</span></span>
            <span v-if="line.status === 'unread' && !recipe.shared_by" class="flag">{{ $t('recipes.check') }}</span>
          </component>
        </li>
      </ul>
    </template>
    <p v-if="season.good.length" class="soft">{{ $t('season.good', { month: monthName(), foods: names(season.good) }) }}</p>
    <p v-if="season.bad.length" class="soft">{{ $t('season.bad', { month: monthName(), foods: names(season.bad) }) }}</p>
    <template v-if="recipe.steps.length">
      <h2>{{ $t('recipes.steps') }}</h2>
      <ol class="steps"><li v-for="(s, n) in recipe.steps" :key="n">{{ s }}</li></ol>
    </template>
    <details v-if="recipe.nutrition" class="card" style="margin-top: 20px">
      <summary>{{ recipe.nutrition.kcal === null ? $t('nutrition.none') : $t(recipe.nutrition.servings ? 'nutrition.each' : 'nutrition.whole', { n: recipe.nutrition.kcal }) }}</summary>
      <ul v-if="figures.length" class="plain" style="list-style: none; padding: 0"><li v-for="f in figures" :key="f.k" class="line"><span>{{ $t(`nutrition.${f.k}`) }}</span><span>{{ f.grams }} g</span></li></ul>
      <template v-if="recipe.nutrition.missing.length">
        <p class="soft" style="margin-bottom: 0">{{ $t(recipe.nutrition.kcal === null ? 'nutrition.tooMany' : 'nutrition.missing') }}</p>
        <ul class="plain soft"><li v-for="(m, i) in recipe.nutrition.missing" :key="i">{{ m }}</li></ul>
      </template>
      <p class="soft">{{ $t('nutrition.help') }}</p>
    </details>
    <h2 v-if="recipe.dishes?.length">{{ $t('again.inspired') }}</h2>
    <ul v-if="recipe.dishes?.length" class="list">
      <li v-for="(x, i) in recipe.dishes" :key="i" class="link"><RouterLink :to="`/places/${x.place_id}`">
        <img v-if="x.photo_id" class="thumb" :src="`/api${here(`/photos/${x.photo_id}`)}`" alt="" loading="lazy" />{{ x.name }} <StarRating v-if="x.rating" :model-value="x.rating" readonly />
        <span class="soft block">{{ x.place }}<template v-if="x.visited_on"> · {{ $d(new Date(`${x.visited_on}T12:00:00`), 'long') }}</template></span>
      </RouterLink></li>
    </ul>
    <h2 v-if="recipe.notes">{{ $t('recipes.notes') }}</h2>
    <p v-if="recipe.notes" style="white-space: pre-wrap; overflow-wrap: anywhere">{{ recipe.notes }}</p>

    <div v-if="recipe.shared_by" class="actions">
      <button :disabled="busy" @click="keep">{{ $t('recipes.keep') }}</button>
      <button class="danger" :disabled="busy" @click="drop">{{ $t('recipes.drop') }}</button>
    </div>
    <template v-else>
      <div class="actions">
        <RouterLink class="button quiet" :to="`${path}/edit`">{{ $t('recipes.edit') }}</RouterLink>
        <button class="danger" :disabled="busy" @click="remove">{{ $t('common.delete') }}</button>
      </div>
      <h2 v-if="sharing">{{ $t('recipes.share') }}</h2>
      <p v-if="sharing && !links.length" class="soft">{{ $t('recipes.shareNone') }}</p>
      <ul v-else-if="sharing" class="list">
        <li v-for="h in links" :key="h.id">
          <label :for="h.id" style="color: var(--ink)">{{ h.name }}</label>
          <input :id="h.id" type="checkbox" :checked="shares.includes(h.id)" :disabled="busy" @change="toggle(h.id)" />
        </li>
      </ul>
    </template>
  </template>
</template>
