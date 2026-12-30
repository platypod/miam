<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, type Recipe } from '../api'
import { here } from '../session'
import { useAction } from '../useAction'

const route = useRoute()
const router = useRouter()
const { busy, error, run } = useAction()
const id = route.params.id as string | undefined
const loaded = ref(!id)
const form = reactive({ title: String(route.query.title ?? ''), notes: '', source_url: String(route.query.url ?? '') })

onMounted(() => {
  if (id) run(async () => {
    const { title, notes, source_url } = await api<Recipe>('GET', here(`/recipes/${id}`))
    Object.assign(form, { title, notes, source_url: source_url ?? '' })
    loaded.value = true
  })
})
const save = () => run(async () => {
  const body = { ...form, source_url: form.source_url.trim() || null }
  if (id) await api('PUT', here(`/recipes/${id}`), body)
  const target = id ?? (await api<{ id: string }>('POST', here('/recipes'), body)).id
  router.replace(`/recipes/${target}`)
})
</script>

<template>
  <div class="head"><h1>{{ id ? $t('recipes.edit') : $t('recipes.add') }}</h1></div>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <form v-if="loaded" @submit.prevent="save">
    <label>{{ $t('recipes.recipe') }}<input v-model="form.title" required maxlength="200" /></label>
    <label>{{ $t('recipes.source') }}<input v-model="form.source_url" type="url" placeholder="https://" pattern="[hH][tT][tT][pP][sS]?://.+" /></label>
    <label>{{ $t('recipes.notes') }}<textarea v-model="form.notes" maxlength="20000"></textarea></label>
    <div class="actions">
      <button :disabled="busy">{{ $t('common.save') }}</button>
      <button type="button" class="quiet" @click="router.back()">{{ $t('common.cancel') }}</button>
    </div>
  </form>
</template>
