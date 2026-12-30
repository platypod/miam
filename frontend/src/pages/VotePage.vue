<script setup lang="ts">
import { onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { api, ApiError, type Mark, type VoteState } from '../api'
import { useAction } from '../useAction'
import { asDate, newId } from '../week'
import VoteResult from '../VoteResult.vue'

/** Open to people without an account: this page asks nothing but /api/vote. */
type Seen = VoteState & { mine: { name: string; marks: Record<string, Mark> } | null }
const { busy, error, run } = useAction()
const KEY = 'miam.vote'
const token = location.hash.slice(1) || sessionStorage.getItem(KEY) || ''
if (token) sessionStorage.setItem(KEY, token)
history.replaceState(history.state, '', '/vote') // not left in the address bar for the next screenshot

let voter = localStorage.getItem('miam.voter') ?? ''
if (!voter) localStorage.setItem('miam.voter', (voter = newId() + newId()))
const account = (() => { try { return JSON.parse(localStorage.getItem('miam.session') ?? 'null')?.me?.name as string | undefined } catch { return undefined } })()

const vote = ref<Seen | null>(null)
const over = ref(false)
const editing = ref(true)
const form = reactive({ name: account ?? localStorage.getItem('miam.voterName') ?? '', marks: {} as Record<string, Mark> })
const MARKS: Mark[] = ['yes', 'ok', 'no']

async function load() {
  try { vote.value = await api<Seen>('POST', '/vote/open', { token, voter }, 15_000) } catch (e) {
    if (e instanceof ApiError && e.status === 404) over.value = true
    throw e
  }
}
onMounted(() => run(async () => {
  await load()
  const { mine, options } = vote.value!
  for (const o of options) form.marks[o.id] = mine?.marks[o.id] ?? 'ok'
  if (mine) { form.name = mine.name; editing.value = false }
}))
const timer = setInterval(() => { if (vote.value?.open && !editing.value && document.visibilityState === 'visible') load().catch(() => {}) }, 5000)
onBeforeUnmount(() => clearInterval(timer))

const cast = () => run(async () => {
  vote.value = await api<Seen>('POST', '/vote/cast', { token, voter, ...form }, 15_000)
  if (!account) localStorage.setItem('miam.voterName', form.name)
  editing.value = false
})
</script>

<template>
  <p v-if="account"><RouterLink to="/week">‹ Miam</RouterLink></p>
  <h1>{{ vote?.title ?? 'Miam' }}</h1>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-if="!token">{{ $t('errors.vote_over') }}</p>
  <template v-if="vote && !over">
    <p class="soft">{{ $d(asDate(vote.day), 'weekday') }} · {{ $t(`week.${vote.meal}`) }} · {{ vote.open ? $t('vote.until', { date: $d(new Date(vote.closes_at), 'moment') }) : $t('vote.closed') }}</p>
    <form v-if="vote.open && editing" @submit.prevent="cast">
      <fieldset v-for="o in vote.options" :key="o.id" class="card">
        <legend class="ballot-title">{{ o.title }}</legend>
        <div class="marks">
          <label v-for="m in MARKS" :key="m" class="mark" :class="[m, { on: form.marks[o.id] === m }]"><input v-model="form.marks[o.id]" type="radio" :name="o.id" :value="m" />{{ $t(`vote.${m}`) }}</label>
        </div>
      </fieldset>
      <p class="soft">{{ $t('vote.help') }}</p>
      <label>{{ $t('vote.yourName') }}<input v-model="form.name" required maxlength="40" autocomplete="given-name" /></label>
      <button :disabled="busy">{{ $t('vote.send') }}</button>
    </form>
    <template v-else>
      <VoteResult :vote="vote" />
      <button v-if="vote.open" class="quiet" @click="editing = true">{{ $t(vote.mine ? 'vote.change' : 'vote.send') }}</button>
    </template>
  </template>
</template>
