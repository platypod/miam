<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{ url: string }>()
const copied = ref(false)
async function copy() {
  try {
    await navigator.clipboard.writeText(props.url)
    copied.value = true
  } catch { /* the link stays selectable */ }
}
</script>

<template>
  <div class="card" style="margin-top: 12px">
    <p>{{ $t('household.inviteReady') }}</p>
    <p class="token">{{ url }}</p>
    <button class="quiet" @click="copy">{{ copied ? $t('common.copied') : $t('common.copy') }}</button>
  </div>
</template>
