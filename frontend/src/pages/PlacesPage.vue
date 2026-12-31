<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import type { PlaceSummary } from '../api'
import { onReturn } from '../browsing'
import { cuisineName } from '../cuisines'
import MapView from '../MapView.vue'
import PlaceSearch from '../PlaceSearch.vue'
import { distance, position, showDistance } from '../position'
import { plain, searchWords } from '../recipe'
import { active, here } from '../session'
import { cached } from '../store'
import StarRating from '../StarRating.vue'
import { useAction } from '../useAction'

const router = useRouter()
const { error, run } = useAction()
const places = ref<PlaceSummary[] | null>(null)
const search = ref('')
const filter = ref<'' | 'to_try' | 'visited' | 'favourite' | 'open'>('')
const map = ref(false)
const load = () => run(async () => { places.value = await cached<PlaceSummary[]>(here('/places')) })
onMounted(load)
onReturn(load, () => { search.value = ''; void load() })

const far = (p: PlaceSummary) => (position.at && p.lat !== null ? distance(position.at, { lat: p.lat, lon: p.lon! }) : null)
const found = computed(() => {
  const words = searchWords(search.value)
  const keep = (p: PlaceSummary) => (!filter.value || (filter.value === 'favourite' ? p.favourite : filter.value === 'open' ? p.open : p.status === filter.value))
    && words.every((w) => plain([p.name, p.address, ...p.tags, ...p.cuisine.map(cuisineName)].join(' ')).includes(w))
  const list = (places.value ?? []).filter(keep).map((p) => ({ p, far: far(p) }))
  return position.at ? list.sort((a, b) => (a.far ?? Infinity) - (b.far ?? Infinity)) : list
})
const pins = computed(() => found.value.filter(({ p }) => p.lat !== null).map(({ p }) => ({ id: p.id, name: p.name, lat: p.lat!, lon: p.lon!, strong: p.favourite || p.status === 'to_try' })))
const alerts = computed(() => (places.value ?? []).filter((p) => p.alert))
const lost = computed(() => found.value.length - pins.value.length)
</script>

<template>
  <div class="head">
    <div><h1>{{ $t('places.title') }}</h1><span class="soft">{{ active?.name }}</span></div>
    <RouterLink class="button" to="/places/new">{{ $t('recipes.add') }}</RouterLink>
  </div>
  <div class="actions" style="margin: 0 0 12px">
    <RouterLink class="button quiet" to="/places/discover">{{ $t('discover.title') }}</RouterLink>
    <RouterLink class="button quiet" to="/places/import">{{ $t('placeImport.short') }}</RouterLink>
  </div>
  <input v-model="search" type="search" maxlength="200" style="margin-bottom: 12px" :placeholder="$t('places.search')" :aria-label="$t('places.search')" />
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-else-if="!places" class="soft">{{ $t('common.loading') }}</p>
  <p v-else-if="!places.length">{{ $t('places.empty') }}</p>
  <template v-else>
    <section v-if="alerts.length" class="notice" style="margin-bottom: 12px">
      <strong>{{ $t('closure.title') }}</strong>
      <ul class="plain" style="margin: 4px 0"><li v-for="p in alerts" :key="p.id"><RouterLink :to="`/places/${p.id}`">{{ p.name }}</RouterLink> <span class="soft">{{ $t(`closure.short.${p.alert!.kind}`) }}</span></li></ul>
    </section>
    <div class="chips" style="margin-top: 0">
      <button v-for="f in (['to_try', 'visited', 'favourite', 'open'] as const)" :key="f" class="small" :class="{ quiet: filter !== f }" :aria-pressed="filter === f" @click="filter = filter === f ? '' : f">{{ $t(`places.${f}`) }}</button>
      <button class="small" :class="{ quiet: !map }" :aria-pressed="map" @click="map = !map">{{ $t('places.map') }}</button>
    </div>
    <template v-if="map">
      <MapView :pins="pins" :me="position.at" @select="router.push(`/places/${$event}`)" />
      <p v-if="lost" class="soft">{{ $t('places.notOnMap', { n: lost }, lost) }}</p>
    </template>
    <p v-if="!found.length" role="status">{{ $t('places.noMatch') }}</p>
    <ul v-else class="list" style="margin-top: 12px">
      <li v-for="{ p, far: metres } in found" :key="p.id" class="link">
        <RouterLink :to="`/places/${p.id}`">
          <span v-if="p.favourite" :aria-label="$t('places.favourite')">♥ </span>{{ p.name }} <StarRating v-if="p.rating" :model-value="p.rating" readonly />
          <span class="soft block">{{ [metres === null ? '' : showDistance(metres), $t(`places.${p.status}`), p.open === null ? '' : $t(p.open ? 'places.openNow' : 'places.closedNow'), p.announced ? $t('siteNotices.short') : p.maybe_closed?.length ? $t('closedDays.maybe') : '', ...p.cuisine.slice(0, 2).map(cuisineName), ...p.tags].filter(Boolean).join(' · ') }}</span>
          <span v-if="p.lat === null" class="flag block">{{ $t('places.locate') }}</span>
          <span v-if="p.waiting" class="soft block">{{ $t('closure.waiting', { date: $d(new Date(`${p.waiting}T12:00:00`), 'long') }) }}</span>
          <span v-if="p.shared_by" class="soft block">{{ $t('recipes.sharedBy', { name: p.shared_by }) }}</span>
        </RouterLink>
      </li>
    </ul>
  </template>
  <PlaceSearch :q="search" others @kept="load" />
</template>
