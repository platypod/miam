<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { Recipe } from '../api'
import { duration, durations, scaled } from '../recipe'
import { here } from '../session'
import { cached } from '../store'
import { remaining, start, stop, timers, unlock } from '../timers'
import { useAction } from '../useAction'

const route = useRoute()
const router = useRouter()
const { error, run } = useAction()
const path = `/recipes/${route.params.id}`
const recipe = ref<Recipe | null>(null)
const factor = Number(route.query.x) > 0 ? Number(route.query.x) : 1

const last = computed(() => (recipe.value?.steps.length ?? 1) - 1)
// In the address, so a reload in the middle of cooking comes back to the same step.
const step = computed(() => Math.min(Math.max(Math.trunc(Number(route.query.step)) || 0, 0), last.value))
const text = computed(() => recipe.value?.steps[step.value] ?? '')
const go = (to: number) => router.replace({ query: { ...route.query, step: to } })
const time = (seconds: number) => (seconds % 60 ? `${seconds} s` : duration(seconds / 60))

// The system drops the lock whenever the page is hidden: ask again on return.
let lock: WakeLockSentinel | undefined
let left = false
async function stayAwake() {
  if (document.visibilityState !== 'visible') return
  try {
    const got = await navigator.wakeLock.request('screen')
    if (left) void got.release()
    else lock = got
  } catch { /* not possible on this browser: the screen follows the phone's own setting */ }
}
onMounted(() => {
  run(async () => { recipe.value = await cached<Recipe>(here(path)) })
  void stayAwake()
  document.addEventListener('visibilitychange', stayAwake)
  document.addEventListener('click', unlock, { once: true })
})
onBeforeUnmount(() => {
  left = true
  document.removeEventListener('visibilitychange', stayAwake)
  document.removeEventListener('click', unlock)
  void lock?.release()
})
</script>

<template>
  <p><RouterLink :to="path">‹ {{ recipe?.title ?? $t('common.back') }}</RouterLink></p>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="recipe">
    <p v-if="!recipe.steps.length">{{ $t('cook.none') }}</p>
    <template v-else>
      <p class="soft" aria-live="polite">{{ $t('cook.step', { n: step + 1, total: recipe.steps.length }) }}</p>
      <p class="cook-step">{{ text }}</p>
      <div class="actions">
        <button v-for="s in durations(text)" :key="s" class="quiet" @click="start(`${step + 1}`, s)">⏱ {{ $t('cook.start', { time: time(s) }) }}</button>
      </div>
    </template>
    <details v-if="recipe.ingredients.length" class="card" style="margin-top: 20px">
      <summary>{{ $t('recipes.ingredients') }}</summary>
      <ul class="plain">
        <li v-for="i in recipe.ingredients" :key="i.id" :class="{ heading: i.status === 'heading' }">{{ scaled(i, factor).text }}</li>
      </ul>
    </details>
  </template>
  <div class="cook-bar">
    <ul v-if="timers.length" class="timers">
      <li v-for="timer in timers" :key="timer.id" :class="{ done: timer.rang }" :role="timer.rang ? 'alert' : undefined">
        <span>{{ $t('cook.timer', { n: timer.label }) }} <strong>{{ timer.rang ? $t('cook.done') : remaining(timer) }}</strong></span>
        <button class="quiet small" @click="stop(timer.id)">{{ $t('cook.stop') }}</button>
      </li>
    </ul>
    <div v-if="recipe?.steps.length" class="cook-move">
      <button class="quiet" :disabled="step === 0" @click="go(step - 1)">{{ $t('cook.previous') }}</button>
      <button v-if="step < last" @click="go(step + 1)">{{ $t('cook.next') }}</button>
      <RouterLink v-else class="button" :to="{ path: `${path}/cooked`, query: { x: factor } }">{{ $t('cook.finish') }}</RouterLink>
    </div>
  </div>
</template>
