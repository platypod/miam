<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, type AuthConfig } from '../api'
import { refresh, session, switchTo } from '../session'
import { useAction } from '../useAction'

// The token is kept for this tab only, to survive the trip to the login provider.
const KEY = 'miam.invitation'
const router = useRouter()
const { busy, error, run } = useAction()
const token = location.hash.slice(1) || sessionStorage.getItem(KEY) || ''
const invitation = ref<{ kind: 'member' | 'link' | 'account'; household: string | null } | null>(null)
const config = ref<AuthConfig | null>(null)
const form = reactive({ name: '', email: '', password: '' })
const owned = computed(() => session.households.filter((h) => h.role === 'owner'))
const chosen = ref('')

function forget() { sessionStorage.removeItem(KEY) }

onMounted(async () => {
  // An access gate in front of Miam drops what follows the # on the first visit.
  if (!token) return
  history.replaceState(history.state, '', '/join')
  sessionStorage.setItem(KEY, token)
  const found = await run(async () => {
    invitation.value = await api('POST', '/invitations/preview', { token })
    config.value = await api<AuthConfig>('GET', '/auth/config')
  })
  if (!found) forget()
  chosen.value = owned.value[0]?.id ?? ''
})

const finish = async (household?: string) => {
  forget()
  await refresh()
  if (household) switchTo(household)
  router.replace(invitation.value!.kind === 'link' ? '/household' : '/')
}
const accept = () => run(async () => {
  const body = { token, household_id: invitation.value!.kind === 'link' ? chosen.value : null }
  await finish((await api<{ household_id: string }>('POST', '/invitations/accept', body)).household_id)
})
const register = () => run(async () => {
  await api('POST', '/auth/register', { ...form, token })
  await finish()
})
const leave = () => { forget(); router.replace('/') }
</script>

<template>
  <h1>Miam</h1>
  <template v-if="!token">
    <p>{{ $t('join.reopen') }}</p>
    <button class="quiet" @click="leave">{{ $t('common.back') }}</button>
  </template>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <button v-if="error && !invitation" class="quiet" @click="leave">{{ $t('common.back') }}</button>
  <template v-if="invitation && config">
    <h2>{{ $t(`join.${invitation.kind}`, { household: invitation.household ?? '' }) }}</h2>
    <p v-if="invitation.kind === 'link'" class="soft">{{ $t('join.linkHelp') }}</p>

    <template v-if="session.me">
      <template v-if="invitation.kind === 'account'">
        <p>{{ $t('join.already') }}</p>
        <button class="quiet" @click="leave">{{ $t('common.back') }}</button>
      </template>
      <template v-else-if="invitation.kind === 'link' && !owned.length">
        <p>{{ $t('join.needOwner') }}</p>
        <button class="quiet" @click="leave">{{ $t('common.back') }}</button>
      </template>
      <form v-else @submit.prevent="accept">
        <label v-if="invitation.kind === 'link'">{{ $t('join.which') }}
          <select v-model="chosen"><option v-for="h in owned" :key="h.id" :value="h.id">{{ h.name }}</option></select>
        </label>
        <div class="actions">
          <button :disabled="busy">{{ $t('join.accept') }}</button>
          <button type="button" class="quiet" @click="leave">{{ $t('common.cancel') }}</button>
        </div>
      </form>
    </template>

    <template v-else>
      <p>{{ $t('join.needAccount') }}</p>
      <p v-if="config.oidc"><a class="button" href="/api/auth/oidc/login">{{ $t('login.sso', { name: config.oidc_name }) }}</a></p>
      <template v-if="config.local">
        <form v-if="invitation.kind !== 'link'" @submit.prevent="register">
          <label>{{ $t('common.name') }}<input v-model="form.name" required maxlength="80" autocomplete="name" /></label>
          <label>{{ $t('common.email') }}<input v-model="form.email" type="email" required autocomplete="username" /></label>
          <label>{{ $t('common.password') }}<input v-model="form.password" type="password" required minlength="10" autocomplete="new-password" /><span>{{ $t('login.passwordHelp') }}</span></label>
          <button :disabled="busy">{{ $t('login.create') }}</button>
        </form>
        <p v-if="invitation.kind !== 'account'"><RouterLink to="/login">{{ $t('join.have') }}</RouterLink></p>
      </template>
    </template>
  </template>
</template>
