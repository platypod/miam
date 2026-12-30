<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { api, type Member, type Place } from '../api'
import PhotoField from '../PhotoField.vue'
import { here } from '../session'
import StarRating from '../StarRating.vue'
import { useAction } from '../useAction'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const { busy, error, run } = useAction()
const back = `/places/${route.params.id}`
const id = route.query.id as string | undefined
const loaded = ref(false)
const name = ref('')
const members = ref<string[]>([])
const now = new Date()
const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
interface DishForm { key: number; name: string; rating: number | null; price: number | ''; photo_id: string | null; recipe_id: string | null }
const form = reactive({ visited_on: today, people: [] as string[], guests: '', total: '' as number | '', notes: '', dishes: [] as DishForm[] })
let next = 0
const addDish = () => form.dishes.push({ key: next++, name: '', rating: null, price: '', photo_id: null, recipe_id: null })

onMounted(() => run(async () => {
  const place = await api<Place>('GET', here(back))
  members.value = (await api<Member[]>('GET', here('/members'))).map((m) => m.name)
  name.value = place.name
  const visit = place.visits.find((v) => v.id === id)
  if (visit) {
    Object.assign(form, {
      visited_on: visit.visited_on, notes: visit.notes, total: visit.total ?? '', people: visit.people.filter((p) => members.value.includes(p)),
      guests: visit.people.filter((p) => !members.value.includes(p)).join(', '), dishes: visit.dishes.map((d) => ({ ...d, key: next++, price: d.price ?? '' })),
    })
  } else { form.people = [...members.value]; addDish() }
  loaded.value = true
}))
const save = () => run(async () => {
  const body = {
    visited_on: form.visited_on, notes: form.notes, total: form.total === '' ? null : form.total,
    people: [...form.people, ...form.guests.split(',').map((g) => g.trim()).filter(Boolean)],
    dishes: form.dishes.filter((d) => d.name.trim() || d.photo_id || d.rating || d.price !== '').map(({ name: dish, rating, price, photo_id, recipe_id }) => ({ name: dish.trim() || t('visits.dish'), rating, price: price === '' ? null : price, photo_id, recipe_id })),
  }
  if (id) await api('PUT', here(`/visits/${id}`), body)
  else await api('POST', here(`${back}/visits`), body)
  router.replace(back)
})
const remove = () => { if (confirm(t('visits.confirmDelete'))) run(async () => { await api('DELETE', here(`/visits/${id}`)); router.replace(back) }) }
</script>

<template>
  <div class="head"><h1>{{ name || $t('visits.add') }}</h1></div>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <form v-if="loaded" @submit.prevent="save">
    <label>{{ $t('visits.date') }}<input v-model="form.visited_on" type="date" required :max="today" /></label>
    <fieldset>
      <legend class="soft">{{ $t('visits.people') }}</legend>
      <label v-for="m in members" :key="m" class="check"><input v-model="form.people" type="checkbox" :value="m" />{{ m }}</label>
    </fieldset>
    <label>{{ $t('visits.guests') }}<input v-model="form.guests" :placeholder="$t('visits.guestsHint')" /></label>
    <h2 style="margin-bottom: 0">{{ $t('visits.dishes') }}</h2>
    <div v-for="(dish, i) in form.dishes" :key="dish.key" class="card" style="display: grid; gap: 10px">
      <label>{{ $t('visits.dish') }}<input v-model="dish.name" maxlength="200" /></label>
      <div class="line"><StarRating v-model="dish.rating" /><button type="button" class="danger small" @click="form.dishes.splice(i, 1)">{{ $t('household.remove') }}</button></div>
      <label>{{ $t('visits.price') }}<input v-model.number="dish.price" type="number" min="0" step="0.01" inputmode="decimal" /></label>
      <PhotoField v-model="dish.photo_id" />
    </div>
    <button type="button" class="quiet" @click="addDish">{{ $t('visits.addDish') }}</button>
    <label>{{ $t('visits.total') }}<input v-model.number="form.total" type="number" min="0" step="0.01" inputmode="decimal" /></label>
    <label>{{ $t('recipes.notes') }}<textarea v-model="form.notes" maxlength="5000" style="min-height: 90px"></textarea></label>
    <div class="actions">
      <button :disabled="busy">{{ $t('common.save') }}</button>
      <button type="button" class="quiet" @click="router.back()">{{ $t('common.cancel') }}</button>
      <button v-if="id" type="button" class="danger" :disabled="busy" @click="remove">{{ $t('common.delete') }}</button>
    </div>
  </form>
</template>
