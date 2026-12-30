<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api, type Recipe } from '../api'
import { active, here } from '../session'
import { useAction } from '../useAction'

const { error, run } = useAction()
const recipes = ref<Recipe[] | null>(null)
onMounted(() => run(async () => { recipes.value = await api<Recipe[]>('GET', here('/recipes')) }))
</script>

<template>
  <div class="head">
    <div><h1>{{ $t('recipes.title') }}</h1><span class="soft">{{ active?.name }}</span></div>
    <RouterLink class="button" to="/recipes/new">{{ $t('recipes.add') }}</RouterLink>
  </div>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-else-if="!recipes" class="soft">{{ $t('common.loading') }}</p>
  <p v-else-if="!recipes.length">{{ $t('recipes.empty') }}</p>
  <ul v-else class="list">
    <li v-for="r in recipes" :key="r.id" class="link">
      <RouterLink :to="`/recipes/${r.id}`">{{ r.title }}<br v-if="r.shared_by" /><span v-if="r.shared_by" class="soft">{{ $t('recipes.sharedBy', { name: r.shared_by }) }}</span></RouterLink>
    </li>
  </ul>
</template>
