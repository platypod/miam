<script lang="ts">
/** Over what people said of their tastes, for one look: never kept, so never a surprise tomorrow. */
export interface Over { diet_for_all: string; cuisines: string[]; foods: string[]; no_tastes: boolean; no_diets: boolean }
export const NONE = (): Over => ({ diet_for_all: '', cuisines: [], foods: [], no_tastes: false, no_diets: false })
export const countOver = (o: Over) => [o.diet_for_all, o.cuisines.length, o.foods.length, o.no_tastes, o.no_diets].filter(Boolean).length
export const askOver = (o: Over) => ({ ...(o.diet_for_all ? { diet_for_all: o.diet_for_all } : {}), cuisines: o.cuisines, foods: o.foods, tastes: !o.no_tastes, diets: !o.no_diets })
</script>

<script setup lang="ts">
import { computed } from 'vue'
import type { Food } from './api'
import ChipList from './ChipList.vue'
import { COMMON, cuisineName } from './cuisines'
import FoodPicker from './FoodPicker.vue'

/** `over` is the page's own reactive object. `foodLabel` is empty where ingredients mean nothing. */
const props = defineProps<{ over: Over; foods: Map<string, Food>; foodLabel: string }>()
const over = props.over
const cuisines = computed(() => COMMON.map((c) => ({ value: c, label: cuisineName(c) })).sort((a, b) => a.label.localeCompare(b.label)))
</script>

<template>
  <p class="soft">{{ $t('tonight.overHelp') }}</p>
  <label>{{ $t('tonight.diet') }}<select v-model="over.diet_for_all"><option value="">{{ $t('tonight.eachDiet') }}</option><option v-for="x in ['vegetarian', 'vegan', 'pescatarian', 'no_pork', 'no_alcohol']" :key="x" :value="x">{{ $t(`diets.${x}`) }}</option></select></label>
  <FoodPicker v-if="foodLabel" v-model="over.foods" :foods="foods" :label="foodLabel" />
  <details class="inner"><summary>{{ $t('places.cuisine') }}<template v-if="over.cuisines.length"> : {{ over.cuisines.map(cuisineName).join(', ') }}</template></summary><ChipList v-model="over.cuisines" :options="cuisines" :label="$t('places.cuisine')" /></details>
  <label v-for="k in (['no_tastes', 'no_diets'] as const)" :key="k" class="check"><input v-model="over[k]" type="checkbox" /><span>{{ $t(`tonight.${k}`) }}</span></label>
</template>
