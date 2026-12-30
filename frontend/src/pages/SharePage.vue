<script setup lang="ts">
import { useRoute, useRouter } from 'vue-router'

// Android's Share menu and the iPhone Shortcut both open /share?url=...
// Android apps often put the link inside `text` instead.
const query = useRoute().query
const received = [query.url, query.text, query.title].map((v) => String(v ?? '')).join(' ')
const link = received.match(/https?:\/\/\S+/)?.[0] ?? ''
const isMap = /^https?:\/\/(maps\.app\.goo\.gl|goo\.gl\/maps|maps\.apple\.com|(www\.)?openstreetmap\.org|maps\.google\.[a-z.]+|(www\.)?google\.[a-z.]+\/maps)([/?]|$)/i.test(link)
if (isMap) useRouter().replace({ path: '/places/new', query: { url: link } })
</script>

<template>
  <h1>{{ $t('share.title') }}</h1>
  <template v-if="link">
    <p class="token">{{ link }}</p>
    <div class="actions">
      <RouterLink class="button" :to="{ path: '/recipes/new', query: { url: link, title: String(query.title ?? '') } }">{{ $t('share.create') }}</RouterLink>
      <RouterLink class="button" :to="{ path: '/places/new', query: { url: link } }">{{ $t('share.place') }}</RouterLink>
    </div>
  </template>
  <p v-else>{{ $t('share.none') }}</p>
</template>
