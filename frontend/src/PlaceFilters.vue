<script lang="ts">
export interface Filters { radius: number; cuisines: string[]; kind: string; diet: string; open_now: boolean }
/** Nothing left out. A radius of 0 is any distance. */
export const NO_FILTER: Filters = { radius: 0, cuisines: [], kind: '', diet: '', open_now: false }
export function asQuery(f: Filters): [string, string][] {
  return [...(f.radius ? [['radius', String(f.radius)] as [string, string]] : []), ...f.cuisines.map((c) => ['cuisine', c] as [string, string]), ['kind', f.kind], ['diet', f.diet], ['open_now', String(f.open_now)]]
}
</script>

<script setup lang="ts">
import { computed } from 'vue'
import ChipList from './ChipList.vue'
import { COMMON, cuisineName } from './cuisines'
import { showDistance } from './position'

/** The same filters around us and by name. `any`: the distance may be left open. */
defineProps<{ any?: boolean }>()
const f = defineModel<Filters>({ required: true })
const set = (change: Partial<Filters>) => { f.value = { ...f.value, ...change } }
const cuisines = computed(() => COMMON.map((c) => ({ value: c, label: cuisineName(c) })).sort((a, b) => a.label.localeCompare(b.label)))
const chosen = computed({ get: () => f.value.cuisines, set: (list) => set({ cuisines: list }) })
</script>

<template>
  <div class="two">
    <label>{{ $t('discover.radius') }}<select :value="f.radius" @change="set({ radius: Number(($event.target as HTMLSelectElement).value) })"><option v-if="any" :value="0">{{ $t('placeSearch.anyDistance') }}</option><option v-for="r in [500, 1500, 3000, 5000, 10000, 20000]" :key="r" :value="r">{{ showDistance(r) }}</option></select></label>
    <label>{{ $t('discover.kind') }}<select :value="f.kind" @change="set({ kind: ($event.target as HTMLSelectElement).value })"><option value="">{{ $t('discover.all') }}</option><option v-for="k in ['restaurant', 'fast_food', 'cafe', 'bar', 'ice_cream']" :key="k" :value="k">{{ $t(`kinds.${k}`) }}</option></select></label>
  </div>
  <details class="inner"><summary>{{ $t('places.cuisine') }}<template v-if="f.cuisines.length"> : {{ f.cuisines.map(cuisineName).join(', ') }}</template></summary><ChipList v-model="chosen" :options="cuisines" :label="$t('places.cuisine')" /></details>
  <div class="chips">
    <button type="button" class="small" :class="{ quiet: !f.open_now }" :aria-pressed="f.open_now" @click="set({ open_now: !f.open_now })">{{ $t('places.open') }}</button>
    <button v-for="d in ['vegetarian', 'vegan']" :key="d" type="button" class="small" :class="{ quiet: f.diet !== d }" :aria-pressed="f.diet === d" @click="set({ diet: f.diet === d ? '' : d })">{{ $t(`discover.${d}`) }}</button>
    <slot />
  </div>
</template>
