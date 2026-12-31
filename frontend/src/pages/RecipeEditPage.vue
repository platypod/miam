<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, ApiError, type Draft, type Recipe } from '../api'
import PhotoField from '../PhotoField.vue'
import { here } from '../session'
import { useAction } from '../useAction'

const route = useRoute()
const router = useRouter()
const { busy, error, run } = useAction()
const id = route.params.id as string | undefined
const loaded = ref(!id)
const imported = ref(false)
const form = reactive({
  title: String(route.query.title ?? ''), source_url: String(route.query.url ?? ''), notes: '', tags: '',
  servings: '' as number | '', prep_minutes: '' as number | '', cook_minutes: '' as number | '', ingredients: '', steps: '', photo_id: null as string | null,
})
const lines = (text: string) => text.split('\n').map((l) => l.trim()).filter(Boolean)

function fill(r: Draft) {
  form.title = r.title
  form.source_url = r.source_url ?? ''
  form.servings = r.servings ?? ''
  form.prep_minutes = r.prep_minutes ?? ''
  form.cook_minutes = r.cook_minutes ?? ''
  form.steps = r.steps.join('\n')
  form.photo_id = r.photo_id
}

const load = () => run(async () => {
  const r = await api<Recipe>('GET', here(`/recipes/${id}`))
  fill(r)
  form.notes = r.notes
  form.tags = r.tags.join(', ')
  form.ingredients = r.ingredients.map((i) => i.raw).join('\n')
  loaded.value = true
})
const importLink = () => run(async () => {
  const draft = await api<Draft & { ingredients: string[] }>('POST', here('/recipes/import'), { url: form.source_url.trim() })
  fill(draft)
  form.ingredients = draft.ingredients.join('\n')
  imported.value = true
})
onMounted(() => { if (id) load(); else if (form.source_url) importLink() })

const save = () => run(async () => {
  const number = (value: number | '') => (value === '' ? null : value)
  const body = {
    title: form.title, notes: form.notes, source_url: form.source_url.trim() || null,
    servings: number(form.servings), prep_minutes: number(form.prep_minutes), cook_minutes: number(form.cook_minutes),
    tags: form.tags.split(',').map((tag) => tag.trim()).filter(Boolean), steps: lines(form.steps), ingredients: lines(form.ingredients), photo_id: form.photo_id,
  }
  if (id) await api('PUT', here(`/recipes/${id}`), body)
  const target = id ?? (await api<{ id: string }>('POST', here('/recipes'), body)).id
  // "Cook that dish": the new recipe is for something eaten outside.
  const dish = String(route.query.dish ?? '')
  if (!id && /^\/(visits|places)\/[\w-]+\/dishes\/[\w-]+$/.test(dish)) {
    await api('PUT', here(`${dish}/recipe`), { recipe_id: target }).catch((e) => {
      if (!(e instanceof ApiError)) throw e // the recipe is saved: the visit may have changed since
    })
  }
  router.replace(`/recipes/${target}`)
})
</script>

<template>
  <div class="head"><h1>{{ id ? $t('recipes.edit') : $t('recipes.add') }}</h1></div>
  <form v-if="!id" class="card" style="margin-bottom: 20px" @submit.prevent="importLink">
    <label>{{ $t('import.link') }}<input v-model="form.source_url" type="url" required placeholder="https://" pattern="[hH][tT][tT][pP][sS]?://.+" /></label>
    <button class="quiet" :disabled="busy">{{ busy ? $t('common.loading') : $t('import.button') }}</button>
  </form>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-else-if="imported" role="status">{{ $t('import.done') }}</p>
  <form v-if="loaded" @submit.prevent="save">
    <label>{{ $t('recipes.recipe') }}<input v-model="form.title" required maxlength="200" /></label>
    <PhotoField v-model="form.photo_id" />
    <div class="three">
      <label>{{ $t('recipes.servings') }}<input v-model.number="form.servings" type="number" min="1" max="1000" inputmode="numeric" /></label>
      <label>{{ $t('recipes.prep') }}<input v-model.number="form.prep_minutes" type="number" min="0" max="100000" inputmode="numeric" /></label>
      <label>{{ $t('recipes.cooking') }}<input v-model.number="form.cook_minutes" type="number" min="0" max="100000" inputmode="numeric" /></label>
    </div>
    <label>{{ $t('recipes.ingredientLines') }}<textarea v-model="form.ingredients" class="tall"></textarea></label>
    <label>{{ $t('recipes.stepLines') }}<textarea v-model="form.steps" class="tall"></textarea></label>
    <label>{{ $t('recipes.tags') }}<input v-model="form.tags" :placeholder="$t('recipes.tagsHint')" autocapitalize="none" /></label>
    <label v-if="id">{{ $t('recipes.source') }}<input v-model="form.source_url" type="url" placeholder="https://" pattern="[hH][tT][tT][pP][sS]?://.+" /></label>
    <label>{{ $t('recipes.notes') }}<textarea v-model="form.notes" maxlength="20000"></textarea></label>
    <div class="actions">
      <button :disabled="busy">{{ $t('common.save') }}</button>
      <button type="button" class="quiet" @click="router.back()">{{ $t('common.cancel') }}</button>
    </div>
  </form>
</template>
