<script setup lang="ts">
import { reactive, ref } from 'vue'
import { api, type Place, type Tasted } from './api'
import CookAgain from './CookAgain.vue'
import { here } from './session'
import StarRating from './StarRating.vue'
import { useAction } from './useAction'

/** A score, a note, for the place and for its dishes. Saved as soon as it is given. */
const props = defineProps<{ place: Place }>()
const emit = defineEmits<{ changed: [] }>()
const { error, run } = useAction()
const path = `/places/${props.place.id}`
const opinion = reactive({ rating: props.place.rating, notes: props.place.notes })
const saved = ref('')
const editing = ref('')
const blank = () => ({ name: '', rating: null as number | null, notes: '' })
const fresh = reactive(blank())
const form = reactive(blank())

// One after the other: a tap on the stars right after a note must not be lost.
let queue: Promise<unknown> = Promise.resolve()
function save(what: string, method: string, to: string, body?: unknown, then?: () => void) {
  saved.value = ''
  queue = queue.then(async () => {
    if (await run(async () => { await api(method, here(`${path}${to}`), body) })) { then?.(); saved.value = what; emit('changed') }
  })
}
const rate = (rating: number | null | undefined) => { opinion.rating = rating ?? null; save('place', 'PATCH', '/opinion', { rating: opinion.rating }) }
const note = () => save('place', 'PATCH', '/opinion', { notes: opinion.notes })
const add = () => save('', 'POST', '/dishes', { ...fresh }, () => Object.assign(fresh, blank()))
const dish = (x: Tasted, changes: Partial<Tasted>) => { const { name, rating, notes } = { ...x, ...changes }; save('', 'PUT', `/dishes/${x.id}`, { name, rating, notes }, () => { editing.value = '' }) }
const edit = (x: Tasted) => { editing.value = x.id; Object.assign(form, { name: x.name, notes: x.notes }) }
</script>

<template>
  <h2>{{ $t('opinion.title') }}</h2>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <div class="card opinion">
    <div class="line"><StarRating :model-value="opinion.rating" @update:model-value="rate" /><span class="soft" role="status">{{ saved === 'place' ? `✓ ${$t('common.saved')}` : '' }}</span></div>
    <textarea v-model="opinion.notes" maxlength="20000" rows="2" :placeholder="$t('opinion.note')" :aria-label="$t('opinion.note')" @change="note"></textarea>
  </div>
  <h3>{{ $t('visits.dishes') }}</h3>
  <article v-for="x in place.dishes" :key="x.id" class="card opinion">
    <form v-if="editing === x.id" @submit.prevent="dish(x, form)">
      <input v-model="form.name" required maxlength="200" :aria-label="$t('visits.dish')" />
      <textarea v-model="form.notes" maxlength="2000" rows="2" :placeholder="$t('opinion.note')" :aria-label="$t('opinion.note')"></textarea>
      <div class="actions" style="margin: 0"><button class="small">{{ $t('common.save') }}</button><button type="button" class="quiet small" @click="editing = ''">{{ $t('common.cancel') }}</button><button type="button" class="danger small" @click="save('', 'DELETE', `/dishes/${x.id}`)">{{ $t('common.delete') }}</button></div>
    </form>
    <template v-else>
      <div class="line"><strong>{{ x.name }}</strong><button class="quiet small" :aria-label="`${$t('recipes.edit')} ${x.name}`" @click="edit(x)">{{ $t('recipes.edit') }}</button></div>
      <StarRating :model-value="x.rating" :label="`${$t('places.rating')} : ${x.name}`" @update:model-value="dish(x, { rating: $event ?? null })" />
      <p v-if="x.notes" class="soft" style="margin: 0; white-space: pre-wrap; overflow-wrap: anywhere">{{ x.notes }}</p>
      <CookAgain :dish="x" :path="`${path}/dishes/${x.id}`" @changed="emit('changed')" />
    </template>
  </article>
  <form class="card opinion" @submit.prevent="add">
    <input v-model="fresh.name" required maxlength="200" :placeholder="$t('opinion.dishName')" :aria-label="$t('opinion.dishName')" />
    <template v-if="fresh.name.trim()">
      <StarRating v-model="fresh.rating" />
      <textarea v-model="fresh.notes" maxlength="2000" rows="2" :placeholder="$t('opinion.note')" :aria-label="$t('opinion.note')"></textarea>
    </template>
    <button class="quiet">{{ $t('visits.addDish') }}</button>
  </form>
</template>
