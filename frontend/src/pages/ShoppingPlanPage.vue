<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api, type Food } from '../api'
import type { Amount } from '../changes'
import { byAisle, itemAmounts, itemName } from '../aisles'
import { loadFoods } from '../recipe'
import { here } from '../session'
import { useAction } from '../useAction'
import { addDays, sync, today } from '../week'

interface Need { key: string; name: string; food: string | null; aisle: string; staple: boolean; have: boolean; amounts: Amount[]; meals: string[] }
const router = useRouter()
const { busy, error, run } = useAction()
const foods = ref(new Map<string, Food>())
const until = ref(addDays(today(), 6))
const plan = ref<{ entries: string[]; empty: string[]; needs: Need[] } | null>(null)
const skip = ref(new Set<string>())

const load = () => run(async () => {
  await sync() // a meal planned a moment ago counts
  foods.value = await loadFoods()
  plan.value = await api('GET', here(`/week/needs?start=${today()}&until=${until.value}`))
  skip.value = new Set(plan.value!.needs.filter((n) => n.staple || n.have).map((n) => n.key))
})
onMounted(load)
watch(until, (day) => { if (day) void load() })

const name = (n: Need) => itemName(n, foods.value)
const groups = computed(() => {
  const needs = plan.value?.needs ?? []
  const home = needs.filter((n) => n.have)
  const staples = needs.filter((n) => n.staple && !n.have)
  return [...byAisle(needs.filter((n) => !n.staple && !n.have), name), { aisle: 'home', items: home }, { aisle: 'staples', items: staples }].filter((g) => g.items.length)
})
const toggle = (key: string) => { if (!skip.value.delete(key)) skip.value.add(key) }
const count = computed(() => (plan.value?.needs.length ?? 0) - skip.value.size)
const save = () => run(async () => {
  await api('POST', here('/week/needs'), { entries: plan.value!.entries, skip: [...skip.value] })
  await sync()
  router.replace('/shopping')
})
</script>

<template>
  <p><RouterLink to="/shopping">‹ {{ $t('shopping.title') }}</RouterLink></p>
  <h1>{{ $t('shopping.plan') }}</h1>
  <form style="margin-top: 12px" @submit.prevent><label>{{ $t('shopping.until') }}<input v-model="until" type="date" :min="today()" required /></label></form>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="plan">
    <p v-if="!plan.entries.length">{{ $t('shopping.nothing') }}</p>
    <p v-else class="soft">{{ $t('shopping.untick') }}</p>
    <p v-if="plan.empty.length" class="soft">{{ $t('shopping.noIngredients', { titles: plan.empty.join(', ') }) }}</p>
    <section v-for="g in groups" :key="g.aisle">
      <h2>{{ $t(`aisles.${g.aisle}`) }}</h2>
      <ul class="list">
        <li v-for="n in g.items" :key="n.key" class="item"><label class="check"><input type="checkbox" :checked="!skip.has(n.key)" @change="toggle(n.key)" /><span>{{ name(n) }} <strong v-if="n.amounts.length">{{ itemAmounts(n.amounts) }}</strong><span class="soft block">{{ n.meals.join(', ') }}</span></span></label></li>
      </ul>
    </section>
    <div v-if="plan.entries.length" class="actions"><button :disabled="busy" style="width: 100%" @click="save">{{ $t('shopping.save', { n: count }, count) }}</button></div>
  </template>
  <p v-else-if="busy" class="soft">{{ $t('common.loading') }}</p>
</template>
