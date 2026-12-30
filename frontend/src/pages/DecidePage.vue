<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, type PlaceSummary, type RecipeSummary, type VoteSummary } from '../api'
import type { Meal } from '../changes'
import { MAX, planned, shortlist, toggle, type Candidate } from '../deciding'
import { chance, play, shuffled, stopAt } from '../pick'
import { plain } from '../recipe'
import { here } from '../session'
import { cached } from '../store'
import { nextMeal } from '../tonight'
import { useAction } from '../useAction'
import { change, newId } from '../week'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const { busy, error, run } = useAction()
const when = nextMeal(route.query.day, route.query.meal)
const known = ref<Candidate[]>([])
const votes = ref<VoteSummary[]>([])
onMounted(() => run(async () => {
  const [recipes, places] = await Promise.all([cached<RecipeSummary[]>(here('/recipes')), cached<PlaceSummary[]>(here('/places'))])
  known.value = [...recipes.map((r) => ({ key: `recipe:${r.id}`, kind: 'recipe' as const, title: r.title, recipe_id: r.id })), ...places.map((p) => ({ key: `place:${p.id}`, kind: 'place' as const, title: p.name, place_id: p.id }))]
  votes.value = await api<VoteSummary[]>('GET', here('/votes'), undefined, 15_000)
}))

const text = ref('')
function add() {
  const title = text.value.trim()
  if (!title) return
  toggle(known.value.find((c) => plain(c.title) === plain(title)) ?? { key: `text:${title}`, kind: 'text', title })
  text.value = ''
}

const mode = ref<'' | 'wheel' | 'duel' | 'vote'>('')
const winner = ref<Candidate | null>(null)
const spinning = ref(false)
const angle = ref(0)
const line = ref<Candidate[]>([])
const slices = computed(() => {
  const n = shortlist.list.length
  const at = (k: number, r: number) => { const a = (k / n) * 2 * Math.PI; return `${100 + r * Math.sin(a)} ${100 - r * Math.cos(a)}` }
  return shortlist.list.map((c, i) => ({ c, path: `M100 100 L${at(i, 96)} A96 96 0 ${n === 1 ? 1 : 0} 1 ${at(i + 1, 96)} Z`, turn: ((i + 0.5) * 360) / n, color: `hsl(${(20 + (i * 360) / n) % 360} 70% 78%)`, text: c.title.length > 15 ? `${c.title.slice(0, 14)}…` : c.title }))
})
function open(m: 'wheel' | 'duel' | 'vote') {
  mode.value = m
  winner.value = null
  if (m === 'duel') line.value = shuffled(shortlist.list)
}
function spin() {
  const index = Math.floor(chance() * shortlist.list.length)
  const chosen = shortlist.list[index]!
  winner.value = null
  angle.value = stopAt(index, shortlist.list.length, angle.value)
  spinning.value = true
  setTimeout(() => { spinning.value = false; winner.value = chosen }, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 4100)
}
function duel(side: 0 | 1) {
  line.value = play(line.value, side)
  if (line.value.length === 1) winner.value = line.value[0]!
}
const plan = () => { change(planned(winner.value!, when.day, when.meal)); shortlist.list = []; router.replace({ path: '/week', query: { from: when.day } }) }

const form = reactive({ title: t('vote.defaultTitle'), day: when.day, meal: when.meal as Meal, hours: 24 })
const create = () => run(async () => {
  const options = shortlist.list.map(({ kind, title, recipe_id, place_id, stock_id }) => ({ kind, title, recipe_id, place_id, stock_id }))
  const { id } = await api<{ id: string }>('POST', here('/votes'), { ...form, options })
  shortlist.list = []
  router.push(`/votes/${id}`)
})
const remove = (c: Candidate) => { toggle(c); mode.value = ''; winner.value = null }
const listId = newId()
</script>

<template>
  <p><RouterLink to="/tonight">‹ {{ $t('tonight.title') }}</RouterLink></p>
  <h1>{{ $t('decide.title') }}</h1>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p class="soft">{{ $t('decide.help') }}</p>
  <form v-if="shortlist.list.length < MAX" class="add" @submit.prevent="add">
    <input v-model="text" :list="listId" maxlength="200" enterkeyhint="done" :placeholder="$t('decide.hint')" :aria-label="$t('decide.hint')" />
    <button>{{ $t('recipes.add') }}</button>
    <datalist :id="listId"><option v-for="c in known" :key="c.key" :value="c.title" /></datalist>
  </form>
  <ul v-if="shortlist.list.length" class="list" style="margin-top: 12px">
    <li v-for="c in shortlist.list" :key="c.key" class="item"><span class="grow">{{ c.title }}</span><button class="more" :disabled="spinning" :aria-label="`${$t('household.remove')} ${c.title}`" @click="remove(c)">✕</button></li>
  </ul>
  <div v-if="shortlist.list.length > 1" class="actions">
    <button :class="{ quiet: mode !== 'vote' }" :disabled="spinning" @click="open('vote')">{{ $t('decide.vote') }}</button>
    <button :class="{ quiet: mode !== 'wheel' }" :disabled="spinning" @click="open('wheel')">{{ $t('decide.wheel') }}</button>
    <button :class="{ quiet: mode !== 'duel' }" :disabled="spinning" @click="open('duel')">{{ $t('decide.duel') }}</button>
  </div>

  <section v-if="mode === 'wheel' && slices.length > 1" class="wheel">
    <div class="pointer" aria-hidden="true">▼</div>
    <svg viewBox="0 0 200 200" role="img" :aria-label="$t('decide.wheel')" :style="{ transform: `rotate(${angle}deg)` }">
      <g v-for="s in slices" :key="s.c.key"><path :d="s.path" :fill="s.color" stroke="#fff" /><text x="100" y="100" :transform="`rotate(${s.turn - 90} 100 100) translate(88 3)`" text-anchor="end">{{ s.text }}</text></g>
    </svg>
    <button :disabled="spinning" @click="spin">{{ $t(winner ? 'decide.again' : 'decide.spin') }}</button>
  </section>
  <section v-if="mode === 'duel' && line.length > 1" class="duel">
    <p class="soft">{{ $t('decide.left', { n: line.length - 1 }, line.length - 1) }}</p>
    <button class="quiet" @click="duel(0)">{{ line[0]!.title }}</button>
    <span class="soft">{{ $t('decide.or') }}</span>
    <button class="quiet" @click="duel(1)">{{ line[1]!.title }}</button>
  </section>
  <section v-if="winner" class="card winner" role="status">
    <p class="soft">{{ $t('decide.decided') }}</p>
    <p class="cook-step">{{ winner.title }}</p>
    <button @click="plan">{{ $t('week.add') }}</button>
  </section>
  <form v-if="mode === 'vote'" class="card" style="margin-top: 16px" @submit.prevent="create">
    <label>{{ $t('vote.question') }}<input v-model="form.title" required maxlength="200" /></label>
    <div class="two">
      <label>{{ $t('visits.date') }}<input v-model="form.day" type="date" required /></label>
      <label>{{ $t('week.meal') }}<select v-model="form.meal"><option value="lunch">{{ $t('week.lunch') }}</option><option value="dinner">{{ $t('week.dinner') }}</option></select></label>
    </div>
    <label>{{ $t('vote.duration') }}<select v-model.number="form.hours"><option v-for="h in [1, 3, 24, 72, 168]" :key="h" :value="h">{{ h < 24 ? $t('vote.hours', { n: h }, h) : $t('vote.days', { n: h / 24 }, h / 24) }}</option></select></label>
    <p class="soft">{{ $t('vote.who') }}</p>
    <button :disabled="busy">{{ $t('vote.create') }}</button>
  </form>

  <template v-if="votes.length">
    <h2>{{ $t('vote.title') }}</h2>
    <ul class="list"><li v-for="v in votes" :key="v.id" class="link"><RouterLink :to="`/votes/${v.id}`">{{ v.title }}<span class="soft block">{{ v.open ? $t('vote.until', { date: $d(new Date(v.closes_at), 'moment') }) : $t('vote.closed') }} · {{ $t('vote.count', { n: v.voters }, v.voters) }}</span></RouterLink></li></ul>
  </template>
</template>
