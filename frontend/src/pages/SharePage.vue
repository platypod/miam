<script setup lang="ts">
import { useRoute } from 'vue-router'

// Android's Share menu and the iPhone Shortcut both open /share?url=...
// Android apps often put the link inside `text` instead.
const query = useRoute().query
const received = [query.url, query.text, query.title].map((v) => String(v ?? '')).join(' ')
const link = received.match(/https?:\/\/\S+/)?.[0] ?? ''
</script>

<template>
  <h1>{{ $t('share.title') }}</h1>
  <template v-if="link">
    <p class="token">{{ link }}</p>
    <RouterLink class="button" :to="{ path: '/recipes/new', query: { url: link, title: String(query.title ?? '') } }">{{ $t('share.create') }}</RouterLink>
  </template>
  <p v-else>{{ $t('share.none') }}</p>
</template>
