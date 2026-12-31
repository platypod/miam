<script setup lang="ts">
import { useRoute, useRouter } from 'vue-router'
import { active, session } from './session'

const route = useRoute()
const router = useRouter()
const retry = () => router.go(0)
</script>

<template>
  <main>
    <div v-if="!session.ready && !route.meta.open && route.matched.length" class="card" role="alert">
      <p>{{ $t('errors.offline') }}</p>
      <button @click="retry">{{ $t('common.retry') }}</button>
    </div>
    <!-- Changing household rebuilds the page, so nothing of the previous one stays on screen. -->
    <!-- The lists people browse stay as they were while a detail is open. -->
    <RouterView v-else v-slot="{ Component }">
      <KeepAlive :include="['TonightPage', 'DiscoverPage', 'PlacesPage', 'RecipeDiscoverPage']" :max="4"><component :is="Component" :key="`${active?.id}:${route.path}`" /></KeepAlive>
    </RouterView>
  </main>
  <nav v-if="session.me && active && !route.meta.open" class="tabs">
    <RouterLink to="/tonight" :class="{ 'router-link-active': /^\/(decide|votes)/.test(route.path) }">{{ $t('nav.ideas') }}</RouterLink>
    <RouterLink to="/week">{{ $t('nav.week') }}</RouterLink>
    <RouterLink to="/shopping" :class="{ 'router-link-active': route.path === '/stock' }">{{ $t('nav.shopping') }}</RouterLink>
    <RouterLink to="/recipes" :class="{ 'router-link-active': route.path.startsWith('/recipes/') }">{{ $t('nav.recipes') }}</RouterLink>
    <RouterLink to="/places" :class="{ 'router-link-active': route.path.startsWith('/places/') }">{{ $t('nav.places') }}</RouterLink>
    <RouterLink to="/settings" :class="{ 'router-link-active': /^\/(household|people|phone)$/.test(route.path) }">{{ $t('nav.settings') }}</RouterLink>
  </nav>
</template>
