<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, type Linked, type Recipe } from '../api'
import { active, here } from '../session'
import { useAction } from '../useAction'

const { t } = useI18n()
const router = useRouter()
const path = `/recipes/${useRoute().params.id}`
const { busy, error, run } = useAction()
const recipe = ref<Recipe | null>(null)
const links = ref<Linked[]>([])
const shares = ref<string[]>([])

async function load() {
  recipe.value = await api<Recipe>('GET', here(path))
  if (!recipe.value.shared_by) {
    links.value = await api<Linked[]>('GET', here('/links'))
    shares.value = await api<string[]>('GET', here(`${path}/shares`))
  }
}
onMounted(() => run(load))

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
  <p><RouterLink to="/recipes">‹ {{ $t('recipes.title') }}</RouterLink></p>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="recipe">
    <h1>{{ recipe.title }}</h1>
    <p v-if="recipe.shared_by" class="soft">{{ $t('recipes.sharedBy', { name: recipe.shared_by }) }}</p>
    <p v-if="recipe.source_url"><a :href="recipe.source_url" target="_blank" rel="noopener noreferrer">{{ $t('recipes.open') }}</a></p>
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
      <h2>{{ $t('recipes.share') }}</h2>
      <p v-if="!links.length" class="soft">{{ $t('recipes.shareNone') }}</p>
      <ul v-else class="list">
        <li v-for="h in links" :key="h.id">
          <label :for="h.id" style="color: var(--ink)">{{ h.name }}</label>
          <input :id="h.id" type="checkbox" :checked="shares.includes(h.id)" :disabled="busy" @change="toggle(h.id)" />
        </li>
      </ul>
    </template>
  </template>
</template>
