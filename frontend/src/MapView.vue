<script setup lang="ts">
import * as L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { api, type MapSettings } from './api'
import type { Point } from './position'

export interface Pin extends Point { id: string; name: string; strong?: boolean }
const props = defineProps<{ pins: Pin[]; me?: Point | null; pick?: boolean }>()
const emit = defineEmits<{ select: [id: string]; pick: [at: Point] }>()

const box = ref<HTMLElement>()
let map: L.Map | undefined
let layer: L.LayerGroup | undefined
const color = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim()

function draw(fit: boolean) {
  if (!map || !layer) return
  layer.clearLayers()
  for (const pin of props.pins) {
    const dot = L.circleMarker([pin.lat, pin.lon], { radius: 10, weight: 2, color: '#fff', fillColor: color(pin.strong ? '--accent' : '--soft'), fillOpacity: 0.95 })
    dot.bindTooltip(document.createTextNode(pin.name) as unknown as HTMLElement) // never HTML: names come from others
    if (!props.pick) dot.on('click', () => emit('select', pin.id))
    dot.addTo(layer)
  }
  if (props.me) L.circleMarker([props.me.lat, props.me.lon], { radius: 7, weight: 3, color: '#fff', fillColor: '#2563eb', fillOpacity: 1, interactive: false }).addTo(layer)
  if (!fit) return
  // When placing one point, only that point matters; elsewhere show where you are too.
  const mine = props.me && !(props.pick && props.pins.length) ? [props.me] : []
  const points = [...props.pins, ...mine].map((p) => [p.lat, p.lon] as L.LatLngTuple)
  if (points.length) map.fitBounds(L.latLngBounds(points), { padding: [30, 30], maxZoom: 16 })
  else map.setView([46.6, 2.5], 5)
}

onMounted(async () => {
  const { tile_url, attribution } = await api<MapSettings>('GET', '/map').catch(() => ({ tile_url: '', attribution: '' }))
  if (!box.value) return
  map = L.map(box.value)
  // OpenStreetMap asks that its credit stays visible.
  if (tile_url) L.tileLayer(tile_url, { maxZoom: 19, attribution }).addTo(map)
  layer = L.layerGroup().addTo(map)
  if (props.pick) map.on('click', (e) => emit('pick', { lat: e.latlng.lat, lon: e.latlng.wrap().lng }))
  box.value.style.borderColor = color('--line')
  draw(true)
})
watch(() => [props.pins, props.me], () => draw(!props.pick))
onBeforeUnmount(() => map?.remove())
</script>

<template><div ref="box" class="map" /></template>
