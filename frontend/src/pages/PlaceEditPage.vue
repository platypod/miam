<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, type Address, type Found, type Place, type PlaceDraft } from '../api'
import { COMMON, cuisineName } from '../cuisines'
import MapView from '../MapView.vue'
import { position, showDistance, type Point } from '../position'
import { here } from '../session'
import StarRating from '../StarRating.vue'
import { useAction } from '../useAction'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const { busy, error, run } = useAction()
const id = route.params.id as string | undefined
const chosen = ref(false)
const query = ref(String(route.query.url ?? ''))
const results = ref<{ places: Found[]; addresses: Address[] } | null>(null)
const form = reactive({
  name: '', osm_id: null as string | null, lat: null as number | null, lon: null as number | null, address: '', cuisine: [] as string[], phone: '', website: '', source_url: null as string | null,
  opening_hours: '', siret: '', status: 'to_try' as 'to_try' | 'visited', favourite: false, rating: null as number | null, notes: '', tags: '',
})
const FACTS = ['name', 'osm_id', 'lat', 'lon', 'address', 'cuisine', 'phone', 'opening_hours', 'siret'] as const

function take(p: Partial<PlaceDraft>) {
  for (const key of FACTS) if (p[key] != null) Object.assign(form, { [key]: p[key] })
  form.website = p.website ?? form.website
  if (p.source_url) form.source_url = p.source_url
  results.value = null
  chosen.value = true
}
onMounted(() => {
  if (id) run(async () => {
    const p = await api<Place>('GET', here(`/places/${id}`))
    take(p)
    Object.assign(form, { status: p.status, favourite: p.favourite, rating: p.rating, notes: p.notes, tags: p.tags.join(', ') })
    if (p.lat === null) { query.value = p.name; await look() }
  })
  else if (query.value) find()
})

const isLink = computed(() => /^https?:\/\/\S+$/i.test(query.value.trim()))
async function look() {
  const near = position.at ? `&lat=${position.at.lat}&lon=${position.at.lon}` : ''
  results.value = await api('GET', here(`/places/search?q=${encodeURIComponent(query.value.trim())}${near}`))
}
const find = () => run(async () => {
  if (!isLink.value) return look()
  const draft = await api<PlaceDraft>('POST', here('/places/link'), { url: query.value.trim() })
  if (draft.place_id && !id) router.replace(`/places/${draft.place_id}`)
  else take(draft)
})
const pickPlace = (p: Found) => {
  if (p.place_id && p.place_id !== id) { router.push(`/places/${p.place_id}`); return }
  const name = id ? form.name : p.name
  run(async () => {
    const { address } = await api<{ address: string }>('GET', here(`/places/address?lat=${p.lat}&lon=${p.lon}`))
    take({ ...p, name, address: address || form.address })
  })
}
const pickAddress = (a: Address) => take({ lat: a.lat, lon: a.lon, address: a.label })
const pin = (at: Point) => run(async () => {
  Object.assign(form, at)
  const { address } = await api<{ address: string }>('GET', here(`/places/address?lat=${at.lat}&lon=${at.lon}`))
  if (address) form.address = address
})
const pins = computed(() => (form.lat !== null ? [{ id: '', name: form.name, lat: form.lat, lon: form.lon!, strong: true }] : []))

const save = () => run(async () => {
  const website = form.website.trim()
  const body = { ...form, website: website ? (/^https?:\/\//i.test(website) ? website : `https://${website}`) : null, tags: form.tags.split(',').map((x) => x.trim()).filter(Boolean) }
  if (id) await api('PUT', here(`/places/${id}`), body)
  const target = id ?? (await api<{ id: string }>('POST', here('/places'), body)).id
  router.replace(`/places/${target}`)
})
const manual = () => { form.name = isLink.value ? '' : query.value.trim(); results.value = null; chosen.value = true }
const cuisines = computed(() => [...new Set([...COMMON, ...form.cuisine])].sort((a, b) => cuisineName(a).localeCompare(cuisineName(b))))
const addCuisine = (e: Event) => { const s = e.target as HTMLSelectElement; if (s.value && !form.cuisine.includes(s.value)) form.cuisine.push(s.value); s.value = '' }
</script>

<template>
  <div class="head"><h1>{{ id ? $t('recipes.edit') : $t('places.add') }}</h1></div>
  <form v-if="!id || form.lat === null || results" class="card" style="margin-bottom: 20px" @submit.prevent="find">
    <label>{{ $t('places.find') }}<input v-model="query" type="text" required minlength="2" maxlength="2000" autocapitalize="none" enterkeyhint="search" :placeholder="$t('places.findHint')" /></label>
    <button class="quiet" :disabled="busy">{{ busy ? $t('common.loading') : $t('places.lookUp') }}</button>
  </form>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="results">
    <ul class="list">
      <li v-for="p in results.places" :key="p.osm_id" class="link">
        <button class="line" @click="pickPlace(p)"><span>{{ p.name }}<span class="soft block">{{ [p.city, position.at ? showDistance(p.distance) : '', ...p.cuisine.slice(0, 2).map(cuisineName)].filter(Boolean).join(' · ') }}</span></span><span v-if="p.place_id && p.place_id !== id" class="soft">{{ $t('discover.saved') }}</span></button>
      </li>
      <li v-for="a in results.addresses" :key="a.label" class="link"><button class="line" @click="pickAddress(a)"><span>{{ a.label }}<span class="soft block">{{ $t('places.anAddress') }}</span></span></button></li>
      <li v-if="!results.places.length && !results.addresses.length"><span>{{ $t('places.nothingFound') }}</span></li>
    </ul>
  </template>
  <div v-if="!id && !chosen" class="actions"><button class="quiet" @click="manual">{{ $t('places.byHand') }}</button></div>

  <form v-if="chosen" style="margin-top: 16px" @submit.prevent="save">
    <label>{{ $t('common.name') }}<input v-model="form.name" required maxlength="200" /></label>
    <label>{{ $t('places.address') }}<input v-model="form.address" maxlength="500" /></label>
    <div><span class="soft">{{ $t(form.lat === null ? 'places.tapMap' : 'places.moveMap') }}</span><MapView :pins="pins" :me="position.at" pick style="height: 240px" @pick="pin" /></div>
    <div class="line"><span>{{ $t('places.rating') }}</span><StarRating v-model="form.rating" /></div>
    <label>{{ $t('places.status') }}<select v-model="form.status"><option value="to_try">{{ $t('places.to_try') }}</option><option value="visited">{{ $t('places.visited') }}</option></select></label>
    <div class="line"><label for="fav" style="color: var(--ink)">{{ $t('places.isFavourite') }}</label><input id="fav" v-model="form.favourite" type="checkbox" /></div>
    <label>{{ $t('places.cuisine') }}
      <select @change="addCuisine"><option value="">{{ $t('places.addCuisine') }}</option><option v-for="c in cuisines" :key="c" :value="c">{{ cuisineName(c) }}</option></select>
    </label>
    <div v-if="form.cuisine.length" class="chips" style="margin: 0"><button v-for="c in form.cuisine" :key="c" type="button" class="quiet small" :aria-label="`${t('household.remove')} ${cuisineName(c)}`" @click="form.cuisine = form.cuisine.filter((x) => x !== c)">{{ cuisineName(c) }} ×</button></div>
    <label>{{ $t('recipes.tags') }}<input v-model="form.tags" :placeholder="$t('places.tagsHint')" autocapitalize="none" /></label>
    <label>{{ $t('recipes.notes') }}<textarea v-model="form.notes" maxlength="20000"></textarea></label>
    <label>{{ $t('places.phone') }}<input v-model="form.phone" type="tel" maxlength="100" /></label>
    <label>{{ $t('places.website') }}<input v-model="form.website" maxlength="2000" inputmode="url" autocapitalize="none" /></label>
    <div class="actions">
      <button :disabled="busy">{{ $t('common.save') }}</button>
      <button type="button" class="quiet" @click="router.back()">{{ $t('common.cancel') }}</button>
    </div>
  </form>
</template>
