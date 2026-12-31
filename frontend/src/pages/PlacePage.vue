<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, type Business, type Linked, type Place, type Visit } from '../api'
import BackLink from '../BackLink.vue'
import ClosedDays from '../ClosedDays.vue'
import CookAgain from '../CookAgain.vue'
import { cuisineName } from '../cuisines'
import PlaceFacts from '../PlaceFacts.vue'
import PlaceOpinion from '../PlaceOpinion.vue'
import { active, here } from '../session'
import SiteNotices from '../SiteNotices.vue'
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
// Behind the person's back: what is on screen stays usable meanwhile.
const reload = () => void load().catch(() => {})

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
  <BackLink to="/places" :label="$t('places.title')" />
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="place">
    <h1>{{ place.name }}</h1>
    <p v-if="place.shared_by" class="soft">{{ $t('recipes.sharedBy', { name: place.shared_by }) }}</p>
    <section v-if="place.alert" class="notice">
      {{ $t(`closure.${place.alert.kind}`, { date: place.alert.date ? d(day(place.alert.date), 'long') : '?', name: place.alert.name ?? '' }) }}
      <div v-if="!place.shared_by" class="actions" style="margin: 8px 0 4px"><button class="quiet small" :disabled="busy" @click="stillOpen">{{ $t(place.alert.kind === 'renamed' ? 'closure.sameName' : 'closure.stillOpen') }}</button></div>
    </section>
    <p class="soft"><span v-if="place.favourite">♥ </span>{{ [$t(`places.${place.status}`), ...place.cuisine.map(cuisineName), ...place.tags].join(' · ') }} <StarRating v-if="place.rating" :model-value="place.rating" readonly /></p>
    <SiteNotices :place="place" :path="path" :saved="!place.shared_by" @changed="reload" />
    <PlaceFacts :place="place"><PlaceOpinion v-if="!place.shared_by" :place="place" @changed="reload" /></PlaceFacts>
    <p v-if="place.source_url" class="soft"><a :href="place.source_url" target="_blank" rel="noopener noreferrer">{{ $t('places.source') }}</a></p>
    <p v-if="place.shared_by && place.notes" style="white-space: pre-wrap; overflow-wrap: anywhere">{{ place.notes }}</p>
    <ClosedDays :place="place" @changed="run(load)" />

    <div v-if="place.shared_by" class="actions">
      <button :disabled="busy" @click="keep">{{ $t('recipes.keep') }}</button>
      <button class="danger" :disabled="busy" @click="drop">{{ $t('recipes.drop') }}</button>
    </div>
    <template v-else>
      <div class="actions">
        <RouterLink class="button" :to="{ path: '/week/add', query: { place: place.id } }">{{ $t('week.add') }}</RouterLink>
        <RouterLink class="button quiet" :to="`${path}/edit`">{{ $t(place.lat === null ? 'places.locate' : 'recipes.edit') }}</RouterLink>
        <button class="danger" :disabled="busy" @click="remove">{{ $t('common.delete') }}</button>
      </div>
      <template v-if="place.can_check">
        <h2>{{ $t('closure.follow') }}</h2>
        <template v-if="!nearby"><p class="soft">{{ $t('closure.followHelp') }}</p><button class="quiet" :disabled="busy" @click="look">{{ $t('closure.look') }}</button></template>
        <p v-else-if="!nearby.length">{{ $t('closure.none') }}</p>
        <ul v-else class="list"><li v-for="b in nearby" :key="b.siret">
          <span>{{ b.name }}<span class="soft block">{{ b.address }}</span><span v-if="b.state === 'closed'" class="flag block">{{ $t('closure.closedOn', { date: d(day(b.closed_on!), 'long') }) }}</span></span>
          <button class="quiet small" :disabled="busy" :aria-label="`${$t('closure.thisOne')} ${b.name}`" @click="choose(b)">{{ $t('closure.thisOne') }}</button>
        </li></ul>
      </template>
      <details style="margin-top: 24px">
        <summary>{{ $t('visits.title') }}<template v-if="place.visits.length"> ({{ place.visits.length }})</template></summary>
        <p class="soft">{{ $t('visits.help') }}</p>
      <article v-for="v in place.visits" :key="v.id" class="card" style="margin-bottom: 10px">
        <div class="head" style="margin: 0"><strong>{{ d(day(v.visited_on), 'long') }}</strong><RouterLink :to="`${path}/visit?id=${v.id}`">{{ $t('recipes.edit') }}</RouterLink></div>
        <p v-if="v.people.length" class="soft">{{ $t('visits.with', { names: v.people.join(', ') }) }}</p>
        <p v-if="v.notes" style="white-space: pre-wrap; overflow-wrap: anywhere">{{ v.notes }}</p>
        <div v-for="(x, i) in v.dishes" :key="i" class="dish">
          <img v-if="x.photo_id" :src="`/api${here(`/photos/${x.photo_id}`)}`" :alt="x.name" loading="lazy" />
          <span>{{ x.name }} <StarRating v-if="x.rating" :model-value="x.rating" readonly /></span>
          <span v-if="x.price !== null" class="soft">{{ n(x.price, 'money') }}</span>
          <CookAgain :dish="x" :path="`/visits/${v.id}/dishes/${x.id}`" @changed="run(load)" />
        </div>
        <p v-if="total(v) !== null" class="soft">{{ $t('visits.sum', { sum: n(total(v)!, 'money') }) }}</p>
      </article>
        <RouterLink class="button quiet" :to="`${path}/visit`">{{ $t('visits.add') }}</RouterLink>
      </details>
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
