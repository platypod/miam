<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, type Business, type Linked, type Place, type Visit } from '../api'
import ClosedDays from '../ClosedDays.vue'
import CookAgain from '../CookAgain.vue'
import { cuisineName } from '../cuisines'
import MapView from '../MapView.vue'
import { active, here } from '../session'
import StarRating from '../StarRating.vue'
import { useAction } from '../useAction'

const { t, d, n } = useI18n()
const router = useRouter()
const path = `/places/${useRoute().params.id}`
const { busy, error, run } = useAction()
const place = ref<Place | null>(null)
const links = ref<Linked[]>([])
const shares = ref<string[]>([])

async function load() {
  place.value = await api<Place>('GET', here(path))
  if (!place.value.shared_by) {
    links.value = await api<Linked[]>('GET', here('/links'))
    shares.value = await api<string[]>('GET', here(`${path}/shares`))
  }
}
onMounted(() => run(load))

const pins = computed(() => (place.value?.lat != null ? [{ id: '', name: place.value.name, lat: place.value.lat, lon: place.value.lon!, strong: true }] : []))
const google = computed(() => `https://www.google.com/maps/search/?${new URLSearchParams({ api: '1', query: [place.value?.name, place.value?.address].filter(Boolean).join(' ') })}`)
// A date without a time is a day, whatever the phone's time zone.
const day = (date: string) => new Date(`${date}T12:00:00`)
const total = (v: Visit) => v.total ?? (v.dishes.some((x) => x.price !== null) ? v.dishes.reduce((sum, x) => sum + (x.price ?? 0), 0) : null)

const toggle = (id: string) => run(() => api(shares.value.includes(id) ? 'DELETE' : 'PUT', here(`${path}/shares/${id}`)).then(load))
const remove = () => { if (confirm(t('places.confirmDelete'))) run(async () => { await api('DELETE', here(path)); router.replace('/places') }) }
const keep = () => run(async () => { router.replace(`/places/${(await api<{ id: string }>('POST', here(`${path}/copy`))).id}`) })
const nearby = ref<Business[] | null>(null)
const stillOpen = () => run(async () => { await api('PUT', here(`${path}/alert`), { key: place.value!.alert!.key }); await load() })
const look = () => run(async () => { nearby.value = await api<Business[]>('GET', here(`${path}/business`), undefined, 25_000) })
const choose = (b: Business) => run(async () => { await api('PUT', here(`${path}/business`), { siret: b.siret }); nearby.value = null; await load() })
const drop = () => run(async () => { await api('DELETE', here(`${path}/shares/${active.value!.id}`)); router.replace('/places') })
</script>

<template>
  <p><RouterLink to="/places">‹ {{ $t('places.title') }}</RouterLink></p>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="place">
    <h1>{{ place.name }}</h1>
    <p v-if="place.shared_by" class="soft">{{ $t('recipes.sharedBy', { name: place.shared_by }) }}</p>
    <section v-if="place.alert" class="notice">
      {{ $t(`closure.${place.alert.kind}`, { date: place.alert.date ? d(day(place.alert.date), 'long') : '?', name: place.alert.name ?? '' }) }}
      <div v-if="!place.shared_by" class="actions" style="margin: 8px 0 4px"><button class="quiet small" :disabled="busy" @click="stillOpen">{{ $t(place.alert.kind === 'renamed' ? 'closure.sameName' : 'closure.stillOpen') }}</button></div>
    </section>
    <p class="soft"><span v-if="place.favourite">♥ </span>{{ [$t(`places.${place.status}`), ...place.cuisine.map(cuisineName), ...place.tags].join(' · ') }} <StarRating v-if="place.rating" :model-value="place.rating" readonly /></p>
    <p v-if="place.address">{{ place.address }}</p>
    <p><strong>{{ $t(place.open === null ? 'places.hoursUnknown' : place.open ? 'places.openNow' : 'places.closedNow') }}</strong></p>
    <details v-if="place.week" class="card">
      <summary>{{ $t('places.hours') }}</summary>
      <ul class="plain" style="list-style: none; padding: 0">
        <li v-for="w in place.week" :key="w.date" class="line"><span>{{ d(day(w.date), 'weekday') }}</span><span>{{ w.spans.length ? w.spans.map((s) => s.join(' – ')).join(', ') : $t(w.exceptional ? 'closedDays.exceptional' : 'places.closedNow') }}</span></li>
      </ul>
      <p class="soft">{{ $t('places.hoursSource') }}</p>
    </details>
    <p v-else-if="place.opening_hours" class="soft">{{ place.opening_hours }}</p>
    <div class="actions">
      <a v-if="place.phone" class="button quiet" :href="`tel:${place.phone.replace(/[^+\d]/g, '')}`">{{ $t('places.call') }}</a>
      <a v-if="place.website" class="button quiet" :href="place.website" target="_blank" rel="noopener noreferrer">{{ $t('places.website') }}</a>
      <a class="button quiet" :href="google" target="_blank" rel="noopener noreferrer">{{ $t('places.google') }}</a>
    </div>
    <p v-if="place.source_url" class="soft"><a :href="place.source_url" target="_blank" rel="noopener noreferrer">{{ $t('places.source') }}</a></p>
    <MapView v-if="pins.length" :pins="pins" style="height: 220px; margin-top: 12px" />
    <p v-if="place.notes" style="white-space: pre-wrap; overflow-wrap: anywhere">{{ place.notes }}</p>
    <ClosedDays :place="place" @changed="run(load)" />

    <div v-if="place.shared_by" class="actions">
      <button :disabled="busy" @click="keep">{{ $t('recipes.keep') }}</button>
      <button class="danger" :disabled="busy" @click="drop">{{ $t('recipes.drop') }}</button>
    </div>
    <template v-else>
      <div class="actions">
        <RouterLink class="button" :to="`${path}/visit`">{{ $t('visits.add') }}</RouterLink>
        <RouterLink class="button quiet" :to="{ path: '/week/add', query: { place: place.id } }">{{ $t('week.add') }}</RouterLink>
        <RouterLink class="button quiet" :to="`${path}/edit`">{{ $t(place.lat === null ? 'places.locate' : 'recipes.edit') }}</RouterLink>
        <button class="danger" :disabled="busy" @click="remove">{{ $t('common.delete') }}</button>
      </div>
      <h2 v-if="place.visits.length">{{ $t('visits.title') }}</h2>
      <article v-for="v in place.visits" :key="v.id" class="card" style="margin-bottom: 10px">
        <div class="head" style="margin: 0"><strong>{{ d(day(v.visited_on), 'long') }}</strong><RouterLink :to="`${path}/visit?id=${v.id}`">{{ $t('recipes.edit') }}</RouterLink></div>
        <p v-if="v.people.length" class="soft">{{ $t('visits.with', { names: v.people.join(', ') }) }}</p>
        <p v-if="v.notes" style="white-space: pre-wrap; overflow-wrap: anywhere">{{ v.notes }}</p>
        <div v-for="(x, i) in v.dishes" :key="i" class="dish">
          <img v-if="x.photo_id" :src="`/api${here(`/photos/${x.photo_id}`)}`" :alt="x.name" loading="lazy" />
          <span>{{ x.name }} <StarRating v-if="x.rating" :model-value="x.rating" readonly /></span>
          <span v-if="x.price !== null" class="soft">{{ n(x.price, 'money') }}</span>
          <CookAgain :dish="x" :visit="v.id" @changed="run(load)" />
        </div>
        <p v-if="total(v) !== null" class="soft">{{ $t('visits.sum', { sum: n(total(v)!, 'money') }) }}</p>
      </article>
      <template v-if="place.can_check">
        <h2>{{ $t('closure.follow') }}</h2>
        <template v-if="!nearby"><p class="soft">{{ $t('closure.followHelp') }}</p><button class="quiet" :disabled="busy" @click="look">{{ $t('closure.look') }}</button></template>
        <p v-else-if="!nearby.length">{{ $t('closure.none') }}</p>
        <ul v-else class="list"><li v-for="b in nearby" :key="b.siret">
          <span>{{ b.name }}<span class="soft block">{{ b.address }}</span><span v-if="b.state === 'closed'" class="flag block">{{ $t('closure.closedOn', { date: d(day(b.closed_on!), 'long') }) }}</span></span>
          <button class="quiet small" :disabled="busy" :aria-label="`${$t('closure.thisOne')} ${b.name}`" @click="choose(b)">{{ $t('closure.thisOne') }}</button>
        </li></ul>
      </template>
      <h2>{{ $t('recipes.share') }}</h2>
      <p class="soft">{{ $t(links.length ? 'places.shareHelp' : 'recipes.shareNone') }}</p>
      <ul v-if="links.length" class="list">
        <li v-for="h in links" :key="h.id">
          <label :for="h.id" style="color: var(--ink)">{{ h.name }}</label>
          <input :id="h.id" type="checkbox" :checked="shares.includes(h.id)" :disabled="busy" @change="toggle(h.id)" />
        </li>
      </ul>
    </template>
  </template>
</template>
