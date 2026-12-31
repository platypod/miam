<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, type AdminAccount, type AuthConfig, type Me } from '../api'
import type { Language } from '../i18n'
import { setLanguage } from '../i18n'
import InviteLink from '../InviteLink.vue'
import LookSettings from '../LookSettings.vue'
import { active, forget, session, toLogin } from '../session'
import { useAction } from '../useAction'
import { unsent } from '../week'

const { t } = useI18n()
const { busy, error, run } = useAction()
const profile = reactive({ name: session.me!.name, language: session.me!.language as Language })
const password = reactive({ current: '', new: '' })
const done = ref('')
const local = ref(false)
const accounts = ref<AdminAccount[]>([])
const invitation = ref('')
const reset = ref<{ name: string; password: string } | null>(null)

async function loadAccounts() { accounts.value = await api<AdminAccount[]>('GET', '/admin/accounts') }
onMounted(() => run(async () => {
  if (!session.me!.is_admin) return
  local.value = (await api<AuthConfig>('GET', '/auth/config')).local
  await loadAccounts()
}))

const save = () => run(async () => {
  done.value = ''
  session.me = await api<Me>('PATCH', '/me', profile)
  setLanguage(session.me.language)
  done.value = 'profile'
})
const changePassword = () => run(async () => {
  done.value = ''
  await api('POST', '/me/password', password)
  Object.assign(password, { current: '', new: '' })
  done.value = 'password'
})
const logout = () => {
  if (unsent() && !confirm(t('sync.loseChanges'))) return
  void run(async () => { await api('POST', '/auth/logout'); forget(); toLogin() })
}
const invite = () => run(async () => { invitation.value = (await api<{ url: string }>('POST', '/admin/invitations')).url })
const toggle = (a: AdminAccount) => run(async () => { await api('PATCH', `/admin/accounts/${a.id}`, { disabled: !a.disabled }); await loadAccounts() })
const resetPassword = (a: AdminAccount) => {
  if (confirm(t('settings.confirmReset', { name: a.name }))) run(async () => {
    reset.value = { name: a.name, ...(await api<{ password: string }>('POST', `/admin/accounts/${a.id}/reset-password`)) }
  })
}
</script>

<template>
  <p v-if="!active"><RouterLink to="/welcome">‹ {{ $t('common.back') }}</RouterLink></p>
  <h1>{{ $t('settings.title') }}</h1>
  <p v-if="error" class="error" role="alert">{{ error }}</p>

  <ul v-if="active" class="list" style="margin-top: 12px">
    <li class="link"><RouterLink to="/household">{{ $t('nav.household') }} ›<span class="soft block">{{ active.name }}</span></RouterLink></li>
    <li class="link"><RouterLink to="/people">{{ $t('people.title') }} ›<span class="soft block">{{ $t('settings.peopleHelp') }}</span></RouterLink></li>
  </ul>

  <LookSettings />

  <h2>{{ $t('settings.profile') }}</h2>
  <form @submit.prevent="save">
    <label>{{ $t('common.name') }}<input v-model="profile.name" required maxlength="80" autocomplete="name" /></label>
    <label>{{ $t('settings.language') }}
      <select v-model="profile.language"><option value="fr">Français</option><option value="en">English</option></select>
    </label>
    <button :disabled="busy">{{ done === 'profile' ? $t('common.saved') : $t('common.save') }}</button>
  </form>

  <template v-if="session.me?.local">
    <h2>{{ $t('settings.password') }}</h2>
    <form @submit.prevent="changePassword">
      <label>{{ $t('settings.current') }}<input v-model="password.current" type="password" required autocomplete="current-password" /></label>
      <label>{{ $t('settings.new') }}<input v-model="password.new" type="password" required minlength="10" autocomplete="new-password" /><span>{{ $t('login.passwordHelp') }}</span></label>
      <button class="quiet" :disabled="busy">{{ done === 'password' ? $t('common.saved') : $t('settings.password') }}</button>
    </form>
  </template>

  <template v-if="session.me?.is_admin">
    <h2>{{ $t('settings.accounts') }}</h2>
    <ul class="list">
      <li v-for="a in accounts" :key="a.id">
        <span>{{ a.name }} <span class="soft">{{ [a.email, a.is_admin && $t('settings.admin'), a.disabled && $t('settings.disabled')].filter(Boolean).join(' · ') }}</span></span>
        <template v-if="a.id !== session.me.id">
          <button v-if="a.local && local" class="quiet small" :disabled="busy" @click="resetPassword(a)">{{ $t('settings.reset') }}</button>
          <button class="danger small" :disabled="busy" @click="toggle(a)">{{ a.disabled ? $t('settings.enable') : $t('settings.disable') }}</button>
        </template>
      </li>
    </ul>
    <div v-if="reset" class="card" style="margin-top: 12px"><p>{{ $t('settings.resetDone', { name: reset.name }) }}</p><p class="token">{{ reset.password }}</p></div>
    <div v-if="local" class="actions"><button class="quiet" :disabled="busy" @click="invite">{{ $t('settings.inviteAccount') }}</button></div>
    <InviteLink v-if="invitation" :key="invitation" :url="invitation" />
  </template>

  <div class="actions" style="margin-top: 32px">
    <RouterLink class="button quiet" to="/phone">{{ $t('settings.phone') }}</RouterLink>
    <button class="danger" :disabled="busy" @click="logout">{{ $t('settings.logout') }}</button>
  </div>
</template>
