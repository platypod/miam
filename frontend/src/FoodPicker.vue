<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Food } from './api'
import { foodName, plain } from './recipe'

const props = defineProps<{ foods: Map<string, Food>; label: string }>()
const chosen = defineModel<string[]>({ required: true })
const text = ref('')
const unknown = ref(false)
const id = `foods-${Math.random().toString(36).slice(2)}`
const byName = computed(() => new Map([...props.foods.values()].flatMap((f) => [[plain(f.fr), f.id], [plain(f.en), f.id]] as [string, string][])))
function add() {
  const words = plain(text.value.trim())
  if (!words) return
  const food = byName.value.get(words) ?? byName.value.get(words.replace(/s$/, ''))
  unknown.value = !food
  if (!food) return
  if (!chosen.value.includes(food)) chosen.value = [...chosen.value, food]
  text.value = ''
}
/** What was typed but not added yet must not be lost by saving. False when it is no known food. */
defineExpose({ flush: () => { add(); return !text.value.trim() } })
</script>

<template>
  <div>
    <label>{{ label }}
      <span class="with-button"><input v-model="text" :list="id" maxlength="60" enterkeyhint="done" @keydown.enter.prevent="add" @change="add" /><button type="button" class="quiet" @click="add">{{ $t('recipes.add') }}</button></span>
    </label>
    <datalist :id="id"><option v-for="f in foods.values()" :key="f.id" :value="foodName(f)" /></datalist>
    <p v-if="unknown" class="error" role="alert">{{ $t('people.unknownFood') }}</p>
    <div v-if="chosen.length" class="chips"><button v-for="f in chosen" :key="f" type="button" class="small" :aria-label="`${$t('household.remove')} ${foodName(foods.get(f))}`" @click="chosen = chosen.filter((x) => x !== f)">{{ foodName(foods.get(f)) || f }} ✕</button></div>
  </div>
</template>
