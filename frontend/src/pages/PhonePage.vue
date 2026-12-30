<script setup lang="ts">
import { onMounted, reactive } from 'vue'

const ios = /iPhone|iPad/.test(navigator.userAgent) || (navigator.userAgent.includes('Mac') && navigator.maxTouchPoints > 1)
const checks = reactive({
  secure: window.isSecureContext,
  installed: matchMedia('(display-mode: standalone)').matches || (navigator as { standalone?: boolean }).standalone === true,
  offline: false,
  wake: false,
  push: 'PushManager' in window && 'Notification' in window,
})
const shareUrl = `${location.origin}/share?url=`

onMounted(async () => {
  checks.offline = !!(await navigator.serviceWorker?.getRegistration())?.active
  try {
    // Really ask: some browsers have the function but refuse it.
    await (await navigator.wakeLock.request('screen')).release()
    checks.wake = true
  } catch { /* stays "no" */ }
})
</script>

<template>
  <p><RouterLink to="/settings">‹ {{ $t('settings.title') }}</RouterLink></p>
  <h1>{{ $t('phone.title') }}</h1>
  <p class="soft">{{ $t('phone.intro') }}</p>
  <ul class="list">
    <li v-for="(value, name) in checks" :key="name"><span>{{ $t(`phone.${name}`) }}</span><strong>{{ value ? $t('phone.yes') : $t('phone.no') }}</strong></li>
    <li><span>{{ $t('phone.shareTarget') }}<br /><span class="soft">{{ ios ? $t('phone.shareIos', { url: shareUrl }) : $t('phone.shareAndroid') }}</span></span></li>
  </ul>
  <p class="soft">{{ $t('phone.installHelp') }}</p>
</template>
