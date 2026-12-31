<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, type KnownPlace } from '../api'
import BackLink from '../BackLink.vue'
import type { Meal } from '../changes'
import { cuisineName } from '../cuisines'
import { isListed, keepPlace, planned, toggle } from '../deciding'
import PlaceFacts from '../PlaceFacts.vue'
import { distance, position, showDistance } from '../position'
import { here } from '../session'
import SiteNotices from '../SiteNotices.vue'
import { useAction } from '../useAction'
import { change } from '../week'

/** A place from OpenStreetMap that is not among ours: a look before choosing it. */
const route = useRoute()
const router = useRouter()
const { busy, error, run } = useAction()
const osm = `${route.params.kind}/${route.params.number}`
const place = ref<KnownPlace | null>(null)
// Coming from the meal ideas: the meal being decided.
const day = String(route.query.day ?? '')
const meal = route.query.meal as Meal
onMounted(() => run(async () => {
  const found = await api<KnownPlace>('GET', here(`/places/known/${osm}`), undefined, 20_000)
  if (found.place_id) await router.replace(`/places/${found.place_id}`)
  else place.value = found
}))
const reload = () => void api<KnownPlace>('GET', here(`/places/known/${osm}`), undefined, 20_000).then((p) => { place.value = p }).catch(() => {})
const candidate = () => ({ key: `osm:${osm}`, kind: 'text' as const, title: place.value!.name })
const keep = () => run(async () => { await router.replace(`/places/${await keepPlace(place.value!)}`) })
const eat = () => run(async () => {
  change(planned({ kind: 'place', title: place.value!.name, place_id: await keepPlace(place.value!) }, day, meal))
  router.push({ path: '/week', query: { from: day } })
})
</script>

<template>
  <BackLink to="/places" :label="$t('places.title')" />
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-else-if="!place" class="soft">{{ $t('common.loading') }}</p>
  <template v-if="place">
    <h1>{{ place.name }}</h1>
    <p class="soft">{{ [$t(`kinds.${place.kind}`), ...place.cuisine.map(cuisineName), place.vegan ? $t('discover.vegan') : place.vegetarian ? $t('discover.vegetarian') : '', place.takeaway ? $t('places.takeaway') : '', position.at ? showDistance(distance(position.at, place)) : ''].filter(Boolean).join(' · ') }}</p>
    <div class="actions">
      <button v-if="day && meal" :disabled="busy" @click="eat">{{ $t('tonight.eat') }}</button>
      <button v-if="day && meal" class="quiet" :aria-pressed="isListed(`osm:${osm}`)" @click="toggle(candidate())">{{ isListed(`osm:${osm}`) ? `✓ ${$t('tonight.listed')}` : $t('tonight.compare') }}</button>
      <button class="quiet" :disabled="busy" @click="keep">{{ $t('discover.keep') }}</button>
    </div>
    <SiteNotices :place="place" :path="`/places/known/${osm}`" @changed="reload" />
    <PlaceFacts :place="place" />
    <p class="soft">{{ $t('places.moreOnMaps') }}</p>
    <p class="soft">{{ $t('discover.source') }} <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a></p>
  </template>
</template>
