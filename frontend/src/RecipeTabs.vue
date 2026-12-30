<template>
  <div class="chips" style="margin: 0 0 14px">
    <RouterLink class="button small" :class="{ quiet: $route.path !== '/recipes' }" to="/recipes" replace>{{ $t('publicRecipes.mine') }}</RouterLink>
    <RouterLink class="button small" :class="{ quiet: $route.path !== '/recipes/discover' }" to="/recipes/discover" replace>{{ $t('publicRecipes.title') }}</RouterLink>
  </div>
</template>
