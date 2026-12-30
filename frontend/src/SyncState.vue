<script setup lang="ts">
import { live } from './week'
</script>

<template>
  <p v-if="live.refused" class="error" role="alert">{{ $t('sync.refused') }} <button class="quiet small" @click="live.refused = false">OK</button></p>
  <p v-if="!live.online" class="notice" role="status">{{ $t('sync.offline') }} <template v-if="live.waiting.length">{{ $t('sync.waiting', { n: live.waiting.length }, live.waiting.length) }}</template></p>
</template>
