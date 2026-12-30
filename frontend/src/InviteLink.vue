<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{ url: string; text?: string }>()
const copied = ref(false)
const canShare = 'share' in navigator
const share = () => navigator.share({ url: props.url }).catch(() => { /* closed the menu */ })
async function copy() {
  try {
    await navigator.clipboard.writeText(props.url)
    copied.value = true
  } catch { /* the link stays selectable */ }
}
</script>

<template>
  <div class="card" style="margin-top: 12px">
    <p>{{ text ?? $t('household.inviteReady') }}</p>
    <p class="token">{{ url }}</p>
    <button v-if="canShare" style="margin-right: 8px" @click="share">{{ $t('common.share') }}</button>
    <button class="quiet" @click="copy">{{ copied ? $t('common.copied') : $t('common.copy') }}</button>
  </div>
</template>
