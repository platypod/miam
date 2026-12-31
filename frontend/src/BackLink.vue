<script setup lang="ts">
import { useRouter } from 'vue-router'

/** Back to the list being browsed when we come from it, as it was left. Else to `to`. */
defineProps<{ to: string; label: string }>()
const router = useRouter()
const from = /^\/(tonight|places|places\/discover|recipes\/discover)([?]|$)/.test(String(history.state?.back ?? ''))
</script>

<template>
  <p><a v-if="from" href="#" @click.prevent="router.back()">‹ {{ $t('common.back') }}</a><RouterLink v-else :to="to">‹ {{ label }}</RouterLink></p>
</template>
