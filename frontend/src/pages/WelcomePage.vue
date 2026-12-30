<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, type Household } from '../api'
import { refresh, session, switchTo } from '../session'
import { useAction } from '../useAction'

const router = useRouter()
const { busy, error, run } = useAction()
const name = ref('')
const create = () => run(async () => {
  const made = await api<Household>('POST', '/households', { name: name.value })
  await refresh()
  switchTo(made.id)
  router.replace('/')
})
</script>

<template>
  <h1>{{ $t('welcome.title', { name: session.me?.name ?? '' }) }}</h1>
  <p>{{ $t('welcome.text') }}</p>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <form @submit.prevent="create">
    <label>{{ $t('welcome.name') }}<input v-model="name" required maxlength="80" /></label>
    <button :disabled="busy">{{ $t('welcome.create') }}</button>
  </form>
  <p><RouterLink to="/settings">{{ $t('nav.settings') }}</RouterLink></p>
</template>
