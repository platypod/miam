<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, type Found } from './api'
import { cuisineName } from './cuisines'
import PlaceFilters, { asQuery, NO_FILTER, type Filters } from './PlaceFilters.vue'
import { keepPlace, keptPlaces } from './deciding'
import { locate, locateIfAllowed, position, showDistance } from './position'
import { here } from './session'
import { useAction } from './useAction'

/** Restaurants known to OpenStreetMap by their name, nearest first: one that was recommended.
    `others`: leave out those we have. */
const props = defineProps<{ q: string; others?: boolean }>()
const filters = defineModel<Filters>('filters', { default: () => ({ ...NO_FILTER }) })
const hidden = ref(false)
const count = computed(() => { const f = filters.value; return [f.radius, f.cuisines.length, f.kind, f.diet, f.open_now].filter(Boolean).length })
const emit = defineEmits<{ kept: [] }>()
const { t } = useI18n()
const { busy, error, run } = useAction()
const found = ref<Found[] | null>(null)
const mine = (p: Found) => p.place_id ?? keptPlaces.get(p.osm_id)
const shown = computed(() => (found.value ?? []).filter((p) => !props.others || !mine(p)))
const text = computed(() => props.q.trim())

let asked = 0
async function look() {
  const number = ++asked
  if (text.value.length < 3) { found.value = null; return }
  // Without a position, a distance means nothing.
  const query = new URLSearchParams([['q', text.value.slice(0, 200)], ['addresses', 'false'], ...asQuery(position.at ? filters.value : { ...filters.value, radius: 0 })])
  if (position.at) { query.set('lat', String(position.at.lat)); query.set('lon', String(position.at.lon)) }
  error.value = ''
  busy.value = false
  await run(async () => {
    const answer = await api<{ places: Found[]; hidden: boolean }>('GET', here(`/places/search?${query}`))
    if (number !== asked) return // only the last thing typed counts
    found.value = answer.places
    hidden.value = answer.hidden
  })
}
let timer = 0
watch(text, () => { clearTimeout(timer); timer = window.setTimeout(look, 350) })
watch([() => position.at, filters], look)
onMounted(async () => { await locateIfAllowed(); void look() })
const aroundMe = async () => { try { await locate() } catch (e) { error.value = t(`errors.${e}`) } }
const keep = (p: Found) => run(async () => { await keepPlace(p); emit('kept') })
</script>

<template>
  <section v-if="text.length >= 3" style="margin-top: 16px">
    <h2>{{ $t(others ? 'placeSearch.others' : 'placeSearch.title') }}</h2>
    <p class="soft">{{ position.at ? $t('placeSearch.nearest') : $t('placeSearch.everywhere') }} <template v-if="position.label">{{ $t('discover.around', { where: position.label }) }}</template> <button v-if="!position.own" class="quiet small" @click="aroundMe">{{ $t('discover.aroundMe') }}</button> <RouterLink v-if="!position.at" to="/household">{{ $t('home.set') }}</RouterLink></p>
    <details v-if="others" class="inner"><summary>{{ $t('tonight.filters') }}<template v-if="count"> ({{ count }})</template></summary><div style="margin-top: 10px"><PlaceFilters v-model="filters" any /></div></details>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-else-if="!found" class="soft">{{ $t('common.loading') }}</p>
    <p v-else-if="!shown.length" role="status">{{ $t('places.nothingFound') }}</p>
    <ul v-if="shown.length" class="list">
      <li v-for="p in shown" :key="p.osm_id">
        <span><RouterLink :to="mine(p) ? `/places/${mine(p)}` : `/places/known/${p.osm_id}`">{{ p.name }}</RouterLink>
          <span class="soft block">{{ [p.city, position.at ? showDistance(p.distance) : '', $t(p.open === null ? 'places.hoursUnknown' : p.open ? 'places.openNow' : 'places.closedNow'), p.announced ? $t('siteNotices.short') : p.maybe_closed.length ? $t('closedDays.maybe') : '', ...p.cuisine.slice(0, 2).map(cuisineName)].filter(Boolean).join(' · ') }}</span></span>
        <RouterLink v-if="mine(p)" class="button quiet small" :to="`/places/${mine(p)}`">{{ $t('discover.saved') }}</RouterLink>
        <button v-else class="small" :disabled="busy" :aria-label="`${$t('discover.keep')} ${p.name}`" @click="keep(p)">{{ $t('discover.keep') }}</button>
      </li>
    </ul>
    <p v-if="found && hidden" class="notice">{{ $t('placeSearch.hidden') }} <button class="quiet small" @click="filters = { ...NO_FILTER }">{{ $t('placeSearch.noFilter') }}</button></p>
    <p v-if="found" class="soft">{{ $t('placeSearch.missing') }} <RouterLink :to="{ path: '/places/new', query: { url: text } }">{{ $t('placeSearch.byHand') }}</RouterLink></p>
  </section>
</template>
