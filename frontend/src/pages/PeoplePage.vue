<script setup lang="ts">
import { nextTick, onMounted, reactive, ref, useTemplateRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, type Food, type Person } from '../api'
import ChipList from '../ChipList.vue'
import { COMMON, cuisineName } from '../cuisines'
import FoodPicker from '../FoodPicker.vue'
import { foodName, loadFoods } from '../recipe'
import { here } from '../session'
import { useAction } from '../useAction'

const ALLERGENS = ['gluten', 'milk', 'eggs', 'nuts', 'peanuts', 'soy', 'fish', 'crustaceans', 'molluscs', 'sesame', 'mustard', 'celery', 'sulphites', 'lupin']
const DIETS = ['vegetarian', 'vegan', 'pescatarian', 'no_pork', 'no_alcohol']
const { t } = useI18n()
const { busy, error, run } = useAction()
const people = ref<Person[]>([])
const foods = ref(new Map<string, Food>())
const empty = () => ({ name: '', allergens: [] as string[], allergy_foods: [] as string[], diets: [] as string[], dislikes: [] as string[], likes: [] as string[], cuisines: [] as string[] })
const form = reactive(empty())
const editing = ref<string | null>(null) // an id, or 'new' for a guest
const pickers = (['allergy', 'dislike', 'like'] as const).map((name) => useTemplateRef<InstanceType<typeof FoodPicker>>(name))

// Never from a copy: an old profile must not pass for today's.
const load = async () => { people.value = await api<Person[]>('GET', here('/people')) }
onMounted(() => run(async () => { await load(); foods.value = await loadFoods() }))
function edit(p?: Person) {
  const { id, guest: _g, filled: _f, ...values } = p ?? { ...empty(), id: 'new', guest: true, filled: true }
  Object.assign(form, JSON.parse(JSON.stringify(values)))
  editing.value = id
  void nextTick(() => document.getElementById('profile')?.scrollIntoView())
}
const save = async () => {
  if (!pickers.map((p) => p.value!.flush()).every(Boolean)) return
  await nextTick()
  await run(async () => {
    if (editing.value === 'new') await api('POST', here('/people'), form)
    else await api('PUT', here(`/people/${editing.value}`), form)
    editing.value = null
    await load()
  })
}
const remove = (p: Person) => { if (confirm(t(p.guest ? 'people.confirmGuest' : 'people.confirmClear', { name: p.name }))) run(async () => { await api('DELETE', here(`/people/${p.id}`)); editing.value = null; await load() }) }
const summary = (p: Person) => {
  if (!p.filled) return t('people.unfilled')
  const allergies = [...p.allergens.map((a) => t(`allergens.${a}`)), ...p.allergy_foods.map((f) => foodName(foods.value.get(f)) || f)]
  return [allergies.length ? t('people.allergicTo', { list: allergies.join(', ') }) : t('people.noAllergy'), ...p.diets.map((x) => t(`diets.${x}`)), p.dislikes.length ? t('people.dislikesList', { list: p.dislikes.map((f) => foodName(foods.value.get(f))).join(', ') }) : ''].filter(Boolean).join(' · ')
}
</script>

<template>
  <p><RouterLink to="/household">‹ {{ $t('nav.household') }}</RouterLink></p>
  <h1>{{ $t('people.title') }}</h1>
  <p class="soft">{{ $t('people.private') }}</p>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="editing === null">
    <ul class="list">
      <li v-for="p in people" :key="p.id" class="link"><button class="line" @click="edit(p)"><span>{{ p.name }}<span v-if="p.guest" class="soft"> · {{ $t('people.guest') }}</span><span class="soft block">{{ summary(p) }}</span></span><span aria-hidden="true">›</span></button></li>
    </ul>
    <div class="actions"><button class="quiet" @click="edit()">{{ $t('people.addGuest') }}</button></div>
  </template>
  <form v-else id="profile" @submit.prevent="save">
    <label v-if="editing === 'new' || people.find((p) => p.id === editing)?.guest">{{ $t('common.name') }}<input v-model="form.name" required maxlength="80" /></label>
    <h2 v-else style="margin: 8px 0 0">{{ form.name }}</h2>
    <div><h2>{{ $t('people.allergies') }}</h2><ChipList v-model="form.allergens" :label="$t('people.allergies')" :options="ALLERGENS.map((a) => ({ value: a, label: $t(`allergens.${a}`) }))" /></div>
    <FoodPicker ref="allergy" v-model="form.allergy_foods" :foods="foods" :label="$t('people.otherAllergy')" />
    <p class="notice">{{ $t('people.warning') }}</p>
    <div><h2>{{ $t('people.diets') }}</h2><ChipList v-model="form.diets" :label="$t('people.diets')" :options="DIETS.map((x) => ({ value: x, label: $t(`diets.${x}`) }))" /></div>
    <h2 style="margin-bottom: 0">{{ $t('people.tastes') }}</h2>
    <FoodPicker ref="dislike" v-model="form.dislikes" :foods="foods" :label="$t('people.dislikes')" />
    <FoodPicker ref="like" v-model="form.likes" :foods="foods" :label="$t('people.likes')" />
    <details><summary>{{ $t('people.cuisines') }}<template v-if="form.cuisines.length"> ({{ form.cuisines.length }})</template></summary><ChipList v-model="form.cuisines" style="margin-top: 8px" :label="$t('people.cuisines')" :options="COMMON.map((c) => ({ value: c, label: cuisineName(c) }))" /></details>
    <div class="actions">
      <button :disabled="busy">{{ $t('common.save') }}</button>
      <button type="button" class="quiet" @click="editing = null">{{ $t('common.cancel') }}</button>
      <template v-for="p in people" :key="p.id"><button v-if="p.id === editing && p.filled" type="button" class="danger" :disabled="busy" @click="remove(p)">{{ $t(p.guest ? 'common.delete' : 'people.clear') }}</button></template>
    </div>
  </form>
</template>
