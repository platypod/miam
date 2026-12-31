<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { PlaceDetails } from './api'
import MapView from './MapView.vue'

/** What is known of a place, saved or not: hours, contacts, map. The slot goes above the map. */
const props = defineProps<{ place: PlaceDetails }>()
const { d } = useI18n()
const pins = computed(() => (props.place.lat != null ? [{ id: '', name: props.place.name, lat: props.place.lat, lon: props.place.lon!, strong: true }] : []))
const google = computed(() => `https://www.google.com/maps/search/?${new URLSearchParams({ api: '1', query: [props.place.name, props.place.address].filter(Boolean).join(' ') })}`)
// A date without a time is a day, whatever the phone's time zone.
const day = (date: string) => new Date(`${date}T12:00:00`)
</script>

<template>
  <p v-if="place.address">{{ place.address }}</p>
  <p><strong>{{ $t(place.open === null ? 'places.hoursUnknown' : place.open ? 'places.openNow' : 'places.closedNow') }}</strong></p>
  <p v-if="place.announced" class="flag">{{ $t('siteNotices.today') }}</p>
  <p v-else-if="place.maybe_closed.length" class="flag">{{ $t('closedDays.today', { years: place.maybe_closed.join(', ') }) }}</p>
  <details v-if="place.week" class="card">
    <summary>{{ $t('places.hours') }}</summary>
    <ul class="plain" style="list-style: none; padding: 0">
      <li v-for="w in place.week" :key="w.date" class="line"><span>{{ d(day(w.date), 'weekday') }}</span><span>{{ w.spans.length ? w.spans.map((s) => s.join(' – ')).join(', ') : $t(w.exceptional ? 'closedDays.exceptional' : 'places.closedNow') }}</span></li>
    </ul>
    <p class="soft">{{ $t(place.site_hours ? 'siteNotices.hours' : 'places.hoursSource') }}</p>
  </details>
  <p v-else-if="place.opening_hours" class="soft">{{ place.opening_hours }}</p>
  <div class="actions">
    <a v-if="place.phone" class="button quiet" :href="`tel:${place.phone.replace(/[^+\d]/g, '')}`">{{ $t('places.call') }}</a>
    <a v-if="place.website" class="button quiet" :href="place.website" target="_blank" rel="noopener noreferrer">{{ $t('places.website') }}</a>
    <a class="button quiet" :href="google" target="_blank" rel="noopener noreferrer">{{ $t('places.google') }}</a>
  </div>
  <slot />
  <MapView v-if="pins.length" :pins="pins" style="height: 220px; margin-top: 12px" />
</template>
