<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { api, type Address, type Found } from '../api'
import { COMMON, cuisineName } from '../cuisines'
import MapView from '../MapView.vue'
import { locate, position, setPosition, showDistance } from '../position'
import { here } from '../session'
import { useAction } from '../useAction'

const { t } = useI18n()
const router = useRouter()
const { busy, error, run } = useAction()
const filters = reactive({ radius: 1500, cuisine: '', kind: 'restaurant', diet: '', open_now: true })
const found = ref<Found[] | null>(null)
const where = ref('')
const addresses = ref<Address[]>([])
const map = ref(false)

const load = () => run(async () => {
  if (!position.at) return
  const query = new URLSearchParams({ lat: String(position.at.lat), lon: String(position.at.lon), ...Object.fromEntries(Object.entries(filters).map(([k, v]) => [k, String(v)])) })
  found.value = await api<Found[]>('GET', here(`/places/discover?${query}`))
})
const aroundMe = async () => {
  try { await locate() } catch (e) { error.value = t(`errors.${e}`); return }
  addresses.value = []
  void load()
}
const findAddress = () => run(async () => {
  addresses.value = (await api<{ addresses: Address[] }>('GET', here(`/places/search?q=${encodeURIComponent(where.value)}`))).addresses
  if (!addresses.value.length) error.value = t('errors.address_not_found')
})
const choose = (a: Address) => { setPosition(a, a.label); addresses.value = []; where.value = ''; void load() }
watch(filters, load)
if (position.at) load()

const add = (p: Found) => run(async () => {
  const { address } = await api<{ address: string }>('GET', here(`/places/address?lat=${p.lat}&lon=${p.lon}`))
  p.place_id = (await api<{ id: string }>('POST', here('/places'), { name: p.name, osm_id: p.osm_id, lat: p.lat, lon: p.lon, address, cuisine: p.cuisine, phone: p.phone, website: p.website || null, opening_hours: p.opening_hours, siret: p.siret })).id
})
const pins = computed(() => (found.value ?? []).map((p) => ({ id: p.osm_id, name: p.name, lat: p.lat, lon: p.lon, strong: !!p.place_id })))
function select(id: string) {
  const p = found.value?.find((f) => f.osm_id === id)
  if (p?.place_id) router.push(`/places/${p.place_id}`)
  else { map.value = false; setTimeout(() => document.getElementById(id)?.scrollIntoView({ block: 'center' })) }
}
</script>

<template>
  <p><RouterLink to="/places">‹ {{ $t('places.title') }}</RouterLink></p>
  <div class="head"><h1>{{ $t('discover.title') }}</h1></div>
  <div class="card">
    <button style="width: 100%" :disabled="busy" @click="aroundMe">{{ $t('discover.aroundMe') }}</button>
    <form style="margin-top: 12px" @submit.prevent="findAddress">
      <label>{{ $t('discover.orAddress') }}<input v-model="where" type="search" required minlength="3" enterkeyhint="search" /></label>
    </form>
    <div v-if="addresses.length" class="actions">
      <button v-for="a in addresses" :key="a.label" class="quiet small" @click="choose(a)">{{ a.label }}</button>
    </div>
    <p v-if="position.at" class="soft">{{ position.label ? $t('discover.around', { where: position.label }) : $t('discover.aroundYou') }}</p>
  </div>
  <div class="three" style="margin-top: 12px">
    <label>{{ $t('discover.radius') }}<select v-model.number="filters.radius"><option v-for="r in [500, 1500, 3000, 5000, 10000, 20000]" :key="r" :value="r">{{ showDistance(r) }}</option></select></label>
    <label>{{ $t('discover.kind') }}<select v-model="filters.kind"><option value="">{{ $t('discover.all') }}</option><option v-for="k in ['restaurant', 'fast_food', 'cafe', 'bar', 'ice_cream']" :key="k" :value="k">{{ $t(`kinds.${k}`) }}</option></select></label>
    <label>{{ $t('places.cuisine') }}<select v-model="filters.cuisine"><option value="">{{ $t('discover.all') }}</option><option v-for="c in COMMON" :key="c" :value="c">{{ cuisineName(c) }}</option></select></label>
  </div>
  <div class="chips">
    <button class="small" :class="{ quiet: !filters.open_now }" :aria-pressed="filters.open_now" @click="filters.open_now = !filters.open_now">{{ $t('places.open') }}</button>
    <button v-for="d in ['vegetarian', 'vegan']" :key="d" class="small" :class="{ quiet: filters.diet !== d }" :aria-pressed="filters.diet === d" @click="filters.diet = filters.diet === d ? '' : d">{{ $t(`discover.${d}`) }}</button>
    <button class="small" :class="{ quiet: !map }" :aria-pressed="map" @click="map = !map">{{ $t('places.map') }}</button>
  </div>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="position.at && found">
    <p class="soft" role="status">{{ $t('discover.count', { n: found.length === 150 ? '150+' : found.length }, found.length) }} <template v-if="filters.open_now || filters.diet">{{ $t('discover.partial') }}</template></p>
    <MapView v-if="map" :pins="pins" :me="position.at" @select="select" />
    <ul v-if="found.length" class="list" style="margin-top: 12px">
      <li v-for="p in found" :id="p.osm_id" :key="p.osm_id">
        <span>{{ p.name }}
          <span class="soft block">{{ [showDistance(p.distance), $t(p.open === null ? 'places.hoursUnknown' : p.open ? 'places.openNow' : 'places.closedNow'), ...p.cuisine.slice(0, 3).map(cuisineName)].join(' · ') }}</span>
          <a v-if="p.website" class="soft" :href="p.website" target="_blank" rel="noopener noreferrer">{{ $t('places.website') }}</a>
        </span>
        <RouterLink v-if="p.place_id" class="button quiet small" :to="`/places/${p.place_id}`">{{ $t('discover.saved') }}</RouterLink>
        <button v-else class="small" :disabled="busy" :aria-label="`${$t('discover.keep')} ${p.name}`" @click="add(p)">{{ $t('discover.keep') }}</button>
      </li>
    </ul>
    <p class="soft">{{ $t('discover.source') }} <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a></p>
  </template>
</template>
