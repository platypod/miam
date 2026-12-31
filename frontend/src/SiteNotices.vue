<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, type PlaceDetails, type SiteNotice } from './api'
import { here } from './session'
import { useAction } from './useAction'

/** What the place says on its own website. `path`: the place's. `saved`: ours, so we can answer. */
const props = defineProps<{ place: PlaceDetails; path: string; saved?: boolean }>()
const emit = defineEmits<{ changed: [] }>()
const { t, d } = useI18n()
const { busy, error, run } = useAction()
const reading = ref(false)
const day = (date: string) => d(new Date(`${date}T12:00:00`), 'long')
const when = (c: SiteNotice) => t(c.first_day === c.last_day ? 'closedDays.one' : 'closedDays.range', { first: day(c.first_day), last: day(c.last_day) })
// Not read for a day: the server does it now. The page is usable meanwhile.
onMounted(async () => {
  if (!props.place.site_due) return
  reading.value = true
  const got = await api<{ read: boolean }>('POST', here(`${props.path}/site`), undefined, 90_000).catch(() => null)
  reading.value = false
  if (got?.read) emit('changed')
})
const confirm = (c: SiteNotice) => run(async () => { await api('POST', here(`${props.path}/closed-days`), { first_day: c.first_day, last_day: c.last_day }); emit('changed') })
const dismiss = (c: SiteNotice) => run(async () => { await api('DELETE', here(`${props.path}/site-notices/${c.id}`)); emit('changed') })
</script>

<template>
  <p v-if="reading" class="soft" role="status">{{ $t('siteNotices.reading') }}</p>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <section v-for="c in place.site_notices" :key="c.id" class="notice" style="margin-bottom: 10px">
    <strong>{{ $t(c.sure ? 'siteNotices.sure' : 'siteNotices.title') }}</strong><br />{{ when(c) }}
    <blockquote v-if="c.quote" class="soft" style="margin: 6px 0; overflow-wrap: anywhere">« {{ c.quote }} »</blockquote>
    <a v-if="place.website" :href="place.website" target="_blank" rel="noopener noreferrer">{{ $t('siteNotices.see') }}</a>
    <div v-if="saved" class="actions" style="margin: 8px 0 4px">
      <button v-if="!c.sure" class="small" :disabled="busy" @click="confirm(c)">{{ $t('siteNotices.confirm') }}</button>
      <button class="quiet small" :disabled="busy" @click="dismiss(c)">{{ $t('siteNotices.dismiss') }}</button>
    </div>
  </section>
</template>
