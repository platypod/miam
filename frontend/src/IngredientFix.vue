<script setup lang="ts">
import { computed, onMounted, reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, type Food, type Ingredient } from './api'
import { foodName, plain } from './recipe'
import { here } from './session'
import { useAction } from './useAction'

const props = defineProps<{ line: Ingredient; recipe: string; foods: Map<string, Food> }>()
const emit = defineEmits<{ done: []; cancel: [] }>()
const { t, tm } = useI18n()
const { busy, error, run } = useAction()
const units = Object.keys(tm('units'))
const names = computed(() => [...props.foods.values()].sort((a, b) => foodName(a).localeCompare(foodName(b))))
const form = reactive({ quantity: '', unit: '', food: '' })
onMounted(() => {
  const { quantity, unit, food } = props.line
  Object.assign(form, { quantity: quantity === null ? '' : String(+quantity.toFixed(4)), unit: unit ?? '', food: foodName(props.foods.get(food ?? '')) })
})

function save() {
  const typed = plain(form.food.trim())
  const food = typed ? names.value.find((f) => plain(f.fr) === typed || plain(f.en) === typed) : undefined
  if (typed && !food) { error.value = t('fix.unknown'); return }
  let quantity = form.quantity.trim() ? Number(form.quantity.trim().replace(',', '.')) : null
  // Untouched: send the exact value back (⅓ is shown rounded), or the line could no longer be scaled.
  if (props.line.quantity !== null && quantity === +props.line.quantity.toFixed(4)) quantity = props.line.quantity
  if (quantity !== null && !(quantity > 0)) { error.value = t('errors.invalid'); return }
  run(async () => {
    await api('PATCH', here(`/recipes/${props.recipe}/ingredients/${props.line.id}`), { quantity, unit: form.unit || null, food: food?.id ?? null })
    emit('done')
  })
}
</script>

<template>
  <form class="fix" @submit.prevent="save">
    <p><strong>{{ line.raw }}</strong></p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <label>{{ $t('fix.quantity') }}<input v-model="form.quantity" inputmode="decimal" autocomplete="off" /></label>
    <label>{{ $t('fix.unit') }}
      <select v-model="form.unit"><option value="">—</option><option v-for="u in units" :key="u" :value="u">{{ $t(`units.${u}`) }}</option></select>
    </label>
    <label>{{ $t('fix.food') }}<input v-model="form.food" list="foods" autocomplete="off" /></label>
    <datalist id="foods"><option v-for="f in names" :key="f.id" :value="foodName(f)" /></datalist>
    <p class="soft">{{ $t('fix.help') }}</p>
    <div class="actions" style="margin: 0">
      <button :disabled="busy">{{ $t('common.save') }}</button>
      <button type="button" class="quiet" @click="emit('cancel')">{{ $t('common.cancel') }}</button>
    </div>
  </form>
</template>
