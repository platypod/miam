<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { api, type Address, type Invitation, type Linked, type Member } from '../api'
import InviteLink from '../InviteLink.vue'
import { ask } from '../position'
import { active, here, refresh, session, switchTo } from '../session'
import { useAction } from '../useAction'

const { t, locale } = useI18n()
const router = useRouter()
const { busy, error, run } = useAction()
const members = ref<Member[]>([])
const links = ref<Linked[]>([])
const invitations = ref<Invitation[]>([])
const link = ref({ member: '', link: '' })
const owner = computed(() => active.value?.role === 'owner')
const day = (date: string) => new Date(date).toLocaleDateString(locale.value, { day: 'numeric', month: 'long' })

async function load() {
  members.value = await api<Member[]>('GET', here('/members'))
  links.value = await api<Linked[]>('GET', here('/links'))
  if (owner.value) invitations.value = await api<Invitation[]>('GET', here('/invitations'))
}
onMounted(() => run(load))

const act = (method: string, path: string, body?: unknown) => run(async () => { await api(method, here(path), body); await load() })
const where = ref('')
const addresses = ref<Address[]>([])
const findAddress = () => run(async () => {
  addresses.value = (await api<{ addresses: Address[] }>('GET', here(`/places/search?q=${encodeURIComponent(where.value)}`))).addresses
  if (!addresses.value.length) error.value = t('errors.address_not_found')
})
const setHome = (a: Omit<Address, 'label'> & { label?: string }) => run(async () => {
  await api('PUT', here('/home'), a)
  addresses.value = []
  where.value = ''
  await refresh()
})
const homeHere = async () => { try { await setHome(await ask()) } catch (e) { error.value = t(`errors.${e}`) } }
const forgetHome = () => run(async () => { await api('DELETE', here('/home')); await refresh() })
const invite = (kind: 'member' | 'link') => run(async () => {
  link.value[kind] = (await api<{ url: string }>('POST', here('/invitations'), { kind })).url
  await load()
})
const setRole = (m: Member) => run(async () => {
  await api('PATCH', here(`/members/${m.id}`), { role: m.role === 'owner' ? 'member' : 'owner' })
  await refresh()
  await load()
})
const removeMember = (m: Member) => { if (confirm(t('household.confirmRemove', { name: m.name }))) act('DELETE', `/members/${m.id}`) }
const unlink = (h: Linked) => { if (confirm(t('household.confirmUnlink', { name: h.name }))) act('DELETE', `/links/${h.id}`) }
const gone = (path: string) => run(async () => { await api('DELETE', here(path)); await refresh(); router.replace('/') })
const leave = () => { if (confirm(t('household.confirmLeave'))) gone(`/members/${session.me!.id}`) }
const destroy = () => { if (confirm(t('household.confirmDelete', { name: active.value!.name }))) gone('') }
const rename = () => {
  const name = prompt(t('household.rename'), active.value!.name)?.trim()
  if (name) run(async () => { await api('PATCH', here(), { name }); await refresh() })
}
</script>

<template>
  <p><RouterLink to="/settings">‹ {{ $t('nav.settings') }}</RouterLink></p>
  <div class="head">
    <h1>{{ active?.name }}</h1>
    <button v-if="owner" class="quiet small" @click="rename">{{ $t('household.rename') }}</button>
  </div>
  <label v-if="session.households.length > 1">{{ $t('household.switch') }}
    <select :value="active?.id" @change="switchTo(($event.target as HTMLSelectElement).value)">
      <option v-for="h in session.households" :key="h.id" :value="h.id">{{ h.name }}</option>
    </select>
  </label>
  <p v-if="error" class="error" role="alert">{{ error }}</p>

  <h2>{{ $t('home.title') }}</h2>
  <p class="soft">{{ $t('home.help') }}</p>
  <p v-if="active?.home">{{ active.home.label }} <button class="danger small" :disabled="busy" @click="forgetHome">{{ $t('household.remove') }}</button></p>
  <form @submit.prevent="findAddress"><label>{{ $t(active?.home ? 'home.change' : 'home.address') }}<input v-model="where" type="search" required minlength="3" maxlength="200" enterkeyhint="search" /></label>
    <div class="actions"><button :disabled="busy">{{ $t('home.find') }}</button><button type="button" class="quiet" :disabled="busy" @click="homeHere">{{ $t('home.here') }}</button></div>
  </form>
  <div v-if="addresses.length" class="actions"><button v-for="a in addresses" :key="a.label" class="quiet small" :disabled="busy" @click="setHome(a)">{{ a.label }}</button></div>

  <h2>{{ $t('household.members') }}</h2>
  <p class="soft">{{ $t('household.membersHelp') }}</p>
  <ul class="list">
    <li v-for="m in members" :key="m.id">
      <span>{{ m.name }} <span v-if="m.id === session.me?.id" class="soft">({{ $t('household.you') }})</span><br /><span class="soft">{{ $t(`household.${m.role}`) }}</span></span>
      <template v-if="owner && members.length > 1">
        <button class="quiet small" :disabled="busy" @click="setRole(m)">{{ m.role === 'owner' ? $t('household.makeMember') : $t('household.makeOwner') }}</button>
        <button v-if="m.id !== session.me?.id" class="danger small" :disabled="busy" @click="removeMember(m)">{{ $t('household.remove') }}</button>
      </template>
    </li>
  </ul>
  <div v-if="owner" class="actions"><button :disabled="busy" @click="invite('member')">{{ $t('household.inviteMember') }}</button></div>
  <InviteLink v-if="link.member" :key="link.member" :url="link.member" />

  <h2>{{ $t('household.links') }}</h2>
  <p class="soft">{{ links.length ? $t('household.linksHelp') : $t('household.noLinks') }}</p>
  <ul v-if="links.length" class="list">
    <li v-for="h in links" :key="h.id">
      <span>{{ h.name }}</span>
      <button v-if="owner" class="danger small" :disabled="busy" @click="unlink(h)">{{ $t('household.unlink') }}</button>
    </li>
  </ul>
  <div v-if="owner" class="actions"><button class="quiet" :disabled="busy" @click="invite('link')">{{ $t('household.inviteLink') }}</button></div>
  <InviteLink v-if="link.link" :key="link.link" :url="link.link" />

  <template v-if="invitations.length">
    <h2>{{ $t('household.pending') }}</h2>
    <ul class="list">
      <li v-for="i in invitations" :key="i.id">
        <span>{{ i.kind === 'member' ? $t('household.pendingMember') : $t('household.pendingLink') }} <span class="soft">{{ $t('household.expires', { date: day(i.expires_at) }) }}</span></span>
        <button class="danger small" :disabled="busy" @click="act('DELETE', `/invitations/${i.id}`)">{{ $t('household.revoke') }}</button>
      </li>
    </ul>
  </template>

  <div class="actions" style="margin-top: 32px">
    <RouterLink class="button quiet" to="/welcome">{{ $t('household.another') }}</RouterLink>
    <button v-if="members.length > 1" class="danger" :disabled="busy" @click="leave">{{ $t('household.leave') }}</button>
    <button v-if="owner" class="danger" :disabled="busy" @click="destroy">{{ $t('household.delete') }}</button>
  </div>
</template>
