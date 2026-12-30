<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { Food } from '../api'
import type { Item, Usual } from '../changes'
import HomeTabs from '../HomeTabs.vue'
import { byAisle, itemAmounts, itemName } from '../aisles'
import { foodName, loadFoods, plain } from '../recipe'
import { active } from '../session'
import SyncState from '../SyncState.vue'
import { staples, suggested } from '../usual'
import { addDays, change, live, newId, today, useLive, week } from '../week'

useLive()
const { locale } = useI18n()
const foods = ref(new Map<string, Food>())
onMounted(async () => { try { foods.value = await loadFoods() } catch { /* names of foods come later */ } })

const name = (i: Item) => itemName(i, foods.value)
const aisles = computed(() => byAisle((week.value?.items ?? []).filter((i) => !i.done), name))
const basket = computed(() => (week.value?.items ?? []).filter((i) => i.done))
const unlisted = computed(() => (week.value?.entries ?? []).filter((e) => e.kind === 'recipe' && e.recipe_id && !e.listed && !e.cooked && e.day >= today() && e.day <= addDays(today(), 6)).length)

const added = ref('')
const add = () => {
  const text = added.value.trim()
  if (text) change({ type: 'item.add', item: newId(), name: text })
  added.value = ''
}
// What they buy, then common things. Typing narrows both.
const every = ref(false)
const removing = ref(false)
const waiting = computed(() => (week.value?.items ?? []).filter((i) => !i.done).map((i) => ({ food: i.food, name: name(i) })))
const past = computed(() => suggested((week.value?.usual ?? []).map((u) => ({ ...u, name: itemName(u, foods.value) })), waiting.value, added.value))
const common = computed(() => suggested(staples(locale.value === 'fr'), [...waiting.value, ...(week.value?.usual ?? []).map((u) => ({ food: u.food, name: u.name }))], added.value))
const SHORT = 8
const shownPast = computed(() => (every.value ? past.value : past.value.slice(0, SHORT)))
const shownCommon = computed(() => (every.value ? common.value : common.value.slice(0, SHORT - shownPast.value.length)))
const pick = (text: string) => { change({ type: 'item.add', item: newId(), name: text }); if (added.value && plain(text).includes(plain(added.value.trim()))) added.value = '' }
const touch = (u: Usual) => (removing.value ? change({ type: 'usual.forget', key: u.key }) : pick(u.name))
const tick = (i: Item) => change({ type: 'item.tick', item: i.id, done: !i.done })
const editing = ref('')
const words = ref('')
const edit = (i: Item) => { editing.value = i.id; words.value = name(i) }
const rename = (i: Item) => { if (words.value.trim() && words.value.trim() !== name(i)) change({ type: 'item.name', item: i.id, name: words.value.trim() }); editing.value = '' }
const remove = (i: Item) => { change({ type: 'item.delete', item: i.id }); editing.value = '' }
const clear = () => change({ type: 'item.clear', items: basket.value.map((i) => i.id) })
</script>

<template>
  <div class="head"><div><h1>{{ $t('shopping.title') }}</h1><span class="soft">{{ active?.name }}</span></div></div>
  <HomeTabs />
  <SyncState />
  <form class="add" @submit.prevent="add">
    <input v-model="added" maxlength="500" list="foods" enterkeyhint="done" :placeholder="$t('shopping.hint')" :aria-label="$t('shopping.add')" />
    <button>{{ $t('recipes.add') }}</button>
    <datalist id="foods"><option v-for="f in foods.values()" :key="f.id" :value="foodName(f)" /></datalist>
  </form>
  <section v-if="week && (past.length || common.length)" class="usual" :aria-label="$t('shopping.suggestions')">
    <template v-if="shownPast.length"><p v-if="every" class="soft">{{ $t('shopping.past') }} <button class="quiet small" :aria-pressed="removing" @click="removing = !removing">{{ $t(removing ? 'shopping.removed' : 'household.remove') }}</button></p>
      <div class="chips"><button v-for="u in shownPast" :key="u.key" class="quiet small" :aria-label="`${$t(removing ? 'household.remove' : 'recipes.add')} ${u.name}`" @click="touch(u)">{{ removing ? '✕' : '+' }} {{ u.name }}</button></div></template>
    <template v-if="shownCommon.length"><p v-if="every" class="soft">{{ $t('shopping.common') }}</p>
      <div class="chips"><button v-for="s in shownCommon" :key="s.name" class="quiet small" :aria-label="`${$t('recipes.add')} ${s.name}`" @click="pick(s.name)">+ {{ s.name }}</button></div></template>
    <button v-if="every || past.length + common.length > SHORT" class="link" @click="every = !every; removing = false">{{ $t(every ? 'shopping.fewer' : 'shopping.more') }}</button>
  </section>
  <RouterLink v-if="unlisted" class="button quiet" style="width: 100%; margin-top: 12px" to="/shopping/plan">{{ $t('shopping.fromPlan', { n: unlisted }, unlisted) }}</RouterLink>
  <p v-if="!week" class="soft">{{ $t(live.online ? 'common.loading' : 'errors.offline') }}</p>
  <p v-else-if="!aisles.length">{{ $t(basket.length ? 'shopping.allDone' : 'shopping.empty') }}</p>
  <section v-for="a in aisles" :key="a.aisle">
    <h2>{{ $t(`aisles.${a.aisle}`) }}</h2>
    <ul class="list">
      <li v-for="i in a.items" :key="i.id" class="item">
        <form v-if="editing === i.id" class="fix" @submit.prevent="rename(i)">
          <label>{{ $t('common.name') }}<input v-model="words" required maxlength="500" /></label>
          <div class="actions" style="margin: 0"><button>{{ $t('common.save') }}</button><button type="button" class="quiet" @click="editing = ''">{{ $t('common.cancel') }}</button><button type="button" class="danger" @click="remove(i)">{{ $t('common.delete') }}</button></div>
        </form>
        <template v-else>
          <label class="check"><input type="checkbox" :checked="i.done" @change="tick(i)" /><span>{{ name(i) }} <strong v-if="i.amounts.length">{{ itemAmounts(i.amounts) }}</strong><span v-if="i.meals.length" class="soft block">{{ i.meals.join(', ') }}</span></span></label>
          <button class="more" :aria-label="`${$t('recipes.edit')} ${name(i)}`" @click="edit(i)">⋯</button>
        </template>
      </li>
    </ul>
  </section>
  <section v-if="basket.length">
    <div class="head" style="margin: 28px 0 8px"><h2 style="margin: 0">{{ $t('shopping.basket') }} ({{ basket.length }})</h2><button class="quiet small" @click="clear">{{ $t('shopping.clear') }}</button></div>
    <ul class="list">
      <li v-for="i in basket" :key="i.id" class="item"><label class="check done"><input type="checkbox" checked @change="tick(i)" /><span>{{ name(i) }} {{ itemAmounts(i.amounts) }}</span></label></li>
    </ul>
  </section>
</template>
