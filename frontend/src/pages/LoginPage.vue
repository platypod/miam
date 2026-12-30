<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, type AuthConfig } from '../api'
import { refresh } from '../session'
import { useAction } from '../useAction'

const { t, te } = useI18n()
const route = useRoute()
const router = useRouter()
const { busy, error, run } = useAction()
const config = ref<AuthConfig | null>(null)
const form = reactive({ name: '', email: '', password: '', code: '' })

onMounted(async () => {
  await run(async () => { config.value = await api<AuthConfig>('GET', '/auth/config') })
  const key = `errors.${route.query.error}`
  if (route.query.error && te(key)) error.value = t(key)
})

const submit = () => run(async () => {
  if (config.value!.setup_required) await api('POST', '/auth/setup', form)
  else await api('POST', '/auth/login', { email: form.email, password: form.password })
  await refresh()
  router.replace('/')
})
</script>

<template>
  <h1>Miam</h1>
  <p class="soft">{{ $t('login.tagline') }}</p>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="config">
    <p v-if="config.oidc"><a class="button" href="/api/auth/oidc/login">{{ $t('login.sso', { name: config.oidc_name }) }}</a></p>
    <form v-if="config.local" @submit.prevent="submit">
      <template v-if="config.setup_required">
        <h2>{{ $t('login.setup') }}</h2>
        <p class="soft">{{ $t('login.setupHelp') }}</p>
        <label>{{ $t('login.code') }}<input v-model="form.code" required autocomplete="one-time-code" autocapitalize="none" /></label>
        <label>{{ $t('common.name') }}<input v-model="form.name" required maxlength="80" autocomplete="name" /></label>
      </template>
      <label>{{ $t('common.email') }}<input v-model="form.email" type="email" required autocomplete="username" /></label>
      <label>{{ $t('common.password') }}
        <input v-model="form.password" type="password" required :minlength="config.setup_required ? 10 : undefined" :autocomplete="config.setup_required ? 'new-password' : 'current-password'" />
        <span v-if="config.setup_required">{{ $t('login.passwordHelp') }}</span>
      </label>
      <button :disabled="busy">{{ config.setup_required ? $t('login.create') : $t('login.submit') }}</button>
    </form>
  </template>
</template>
