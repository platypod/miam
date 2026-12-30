<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, type Dish, type RecipeSummary } from './api'
import { plain } from './recipe'
import { here } from './session'
import { cached } from './store'
import { useAction } from './useAction'

/** "Cook that dish": our recipe for something eaten outside, or ways to get one. */
const props = defineProps<{ dish: Dish; visit: string }>()
const emit = defineEmits<{ changed: [] }>()
const { t } = useI18n()
const { busy, error, run } = useAction()
const recipes = ref<RecipeSummary[]>([])
const chosen = ref('')
// Another household's recipe must be copied first: it can disappear.
const open = () => run(async () => {
  recipes.value = (await cached<RecipeSummary[]>(here('/recipes'))).filter((r) => !r.shared_by)
  chosen.value = recipes.value.find((r) => plain(r.title) === plain(props.dish.name))?.id ?? ''
})
const web = computed(() => `https://duckduckgo.com/?${new URLSearchParams({ q: `${t('again.query')} ${props.dish.name}` })}`)
const link = (recipe_id: string | null) => run(async () => {
  await api('PUT', here(`/visits/${props.visit}/dishes/${props.dish.id}/recipe`), { recipe_id })
  emit('changed')
})
</script>

<template>
  <div class="again">
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="dish.recipe_id" class="line"><RouterLink :to="`/recipes/${dish.recipe_id}`">{{ $t('again.ours', { title: dish.recipe }) }}</RouterLink><button class="quiet small" :disabled="busy" @click="link(null)">{{ $t('household.remove') }}</button></p>
    <details v-else @toggle.once="open">
      <summary>{{ $t('again.title') }}</summary>
      <form v-if="recipes.length" @submit.prevent="link(chosen)">
        <label>{{ $t('again.pick') }}<span class="with-button"><select v-model="chosen" required><option value="" disabled>–</option><option v-for="r in recipes" :key="r.id" :value="r.id">{{ r.title }}</option></select><button class="quiet" :disabled="busy || !chosen">{{ $t('again.link') }}</button></span></label>
      </form>
      <div class="actions">
        <RouterLink class="button quiet small" :to="{ path: '/recipes/new', query: { title: dish.name, visit, dish: dish.id } }">{{ $t('again.write') }}</RouterLink>
        <a class="button quiet small" :href="web" target="_blank" rel="noopener noreferrer">{{ $t('again.web') }}</a>
      </div>
      <p class="soft">{{ $t('again.help') }}</p>
    </details>
  </div>
</template>
