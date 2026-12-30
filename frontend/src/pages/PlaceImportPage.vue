<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, type ImportItem } from '../api'
import { position } from '../position'
import { here } from '../session'
import { useAction } from '../useAction'

const { t } = useI18n()
const { busy, error, run } = useAction()
const files = ref<File[]>([])
const items = ref<(ImportItem & { keep: boolean })[] | null>(null)
const status = ref<'to_try' | 'visited'>('to_try')
const result = ref<{ added: number; skipped: number } | null>(null)

const pick = (e: Event) => { files.value = [...((e.target as HTMLInputElement).files ?? [])]; result.value = null; items.value = null }
const read = () => run(async () => {
  const body = new FormData()
  for (const f of files.value) body.append('files', f)
  const near = position.at ? `?lat=${position.at.lat}&lon=${position.at.lon}` : ''
  // Ticked: what we recognise as a food place. Google's lists hold museums and friends' homes too.
  items.value = (await api<ImportItem[]>('POST', here(`/places/import/read${near}`), body)).map((i) => ({ ...i, keep: !!i.osm_id && !i.exists }))
})
const fresh = computed(() => items.value?.filter((i) => !i.exists) ?? [])
const known = computed(() => (items.value?.length ?? 0) - fresh.value.length)
const groups = computed(() => [
  { key: 'sure', list: fresh.value.filter((i) => i.osm_id && !i.guessed) },
  { key: 'guessed', list: fresh.value.filter((i) => i.osm_id && i.guessed) },
  { key: 'unknown', list: fresh.value.filter((i) => !i.osm_id) },
].filter((g) => g.list.length))
const chosen = computed(() => fresh.value.filter((i) => i.keep))
const all = (list: { keep: boolean }[], keep: boolean) => { for (const i of list) i.keep = keep }

const save = () => run(async () => {
  const places = chosen.value.map(({ keep: _k, exists: _e, guessed: _g, city: _c, ...p }) => ({ ...p, status: p.status ?? status.value }))
  result.value = await api('POST', here('/places/import'), { places })
  items.value = null
  files.value = []
})
const where = (i: ImportItem) => i.address || i.city || (i.lat === null ? t('placeImport.noPosition') : '')
</script>

<template>
  <p><RouterLink to="/places">‹ {{ $t('places.title') }}</RouterLink></p>
  <h1>{{ $t('placeImport.title') }}</h1>
  <details class="card" style="margin: 12px 0"><summary>{{ $t('placeImport.how') }}</summary><p>{{ $t('placeImport.google') }}</p><p>{{ $t('placeImport.mapstr') }}</p></details>
  <form @submit.prevent="read">
    <label>{{ $t('placeImport.files') }}<input type="file" multiple accept=".zip,.json,.geojson,.csv" required @change="pick" /></label>
    <p v-if="!position.at" class="soft">{{ $t('placeImport.near') }} <RouterLink to="/places/discover">{{ $t('discover.title') }}</RouterLink></p>
    <button :disabled="busy || !files.length">{{ busy ? $t('common.loading') : $t('placeImport.read') }}</button>
  </form>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-if="result" role="status">{{ $t('placeImport.done', result) }} <RouterLink to="/places">{{ $t('places.title') }}</RouterLink></p>
  <template v-if="items">
    <p v-if="known" class="soft">{{ $t('placeImport.known', { n: known }, known) }}</p>
    <section v-for="g in groups" :key="g.key">
      <div class="head" style="margin: 24px 0 4px"><h2 style="margin: 0">{{ $t(`placeImport.${g.key}`) }} ({{ g.list.length }})</h2>
        <button class="quiet small" @click="all(g.list, !g.list.every((i) => i.keep))">{{ $t(g.list.every((i) => i.keep) ? 'placeImport.none' : 'placeImport.all') }}</button></div>
      <p class="soft">{{ $t(`placeImport.${g.key}Help`) }}</p>
      <ul class="list"><li v-for="(i, n) in g.list" :key="n"><label class="check"><input v-model="i.keep" type="checkbox" /><span>{{ i.name }}<span class="soft block">{{ where(i) }}</span></span></label></li></ul>
    </section>
    <form v-if="fresh.length" style="margin-top: 16px" @submit.prevent="save">
      <label v-if="chosen.some((i) => !i.status)">{{ $t('placeImport.status') }}<select v-model="status"><option value="to_try">{{ $t('places.to_try') }}</option><option value="visited">{{ $t('places.visited') }}</option></select></label>
      <button :disabled="busy || !chosen.length">{{ $t('placeImport.save', { n: chosen.length }, chosen.length) }}</button>
    </form>
  </template>
</template>
