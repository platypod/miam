<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, type ClosedDays, type Place } from './api'
import { here } from './session'
import { useAction } from './useAction'
import { today } from './week'

const props = defineProps<{ place: Place }>()
const emit = defineEmits<{ changed: [] }>()
const { t, d } = useI18n()
const { busy, error, run } = useAction()
const adding = ref(false)
const form = reactive({ first_day: today(), last_day: today() })
const path = `/places/${props.place.id}/closed-days`

const day = (date: string) => d(new Date(`${date}T12:00:00`), 'long')
const when = (c: ClosedDays) => t(c.first_day === c.last_day ? 'closedDays.one' : 'closedDays.range', { first: day(c.first_day), last: day(c.last_day) })
const moved = () => { if (form.last_day < form.first_day) form.last_day = form.first_day }
const add = () => run(async () => { await api('POST', here(path), form); adding.value = false; emit('changed') })
const remove = (c: ClosedDays) => run(async () => { await api('DELETE', here(`${path}/${c.id}`)); emit('changed') })
</script>

<template>
  <h2>{{ $t('closedDays.title') }}</h2>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <ul v-if="place.closed_days.length" class="list">
    <li v-for="c in place.closed_days" :key="c.id">
      <span>{{ when(c) }}</span>
      <button class="danger small" :disabled="busy" :aria-label="$t('closedDays.delete', { when: when(c) })" @click="remove(c)">{{ $t('common.delete') }}</button>
    </li>
  </ul>
  <p v-else class="soft">{{ $t('closedDays.none') }}</p>
  <div v-if="!adding" class="actions"><button class="quiet" @click="adding = true">{{ $t('closedDays.add') }}</button></div>
  <form v-else class="card" style="margin-top: 12px" @submit.prevent="add">
    <div class="dates">
      <label>{{ $t('closedDays.first') }}<input v-model="form.first_day" type="date" required :min="today()" @change="moved" /></label>
      <label>{{ $t('closedDays.last') }}<input v-model="form.last_day" type="date" required :min="form.first_day" /></label>
    </div>
    <p class="soft" style="margin: 0">{{ $t(place.osm_id ? 'closedDays.public' : 'closedDays.own') }}</p>
    <div class="actions" style="margin: 0"><button :disabled="busy">{{ $t('common.save') }}</button><button type="button" class="quiet" @click="adding = false">{{ $t('common.cancel') }}</button></div>
  </form>
</template>
