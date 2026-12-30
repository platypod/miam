<template>
  <div class="chips" style="margin: 0 0 14px">
    <RouterLink class="button small" :class="{ quiet: $route.path !== '/shopping' }" to="/shopping" replace>{{ $t('shopping.title') }}</RouterLink>
    <RouterLink class="button small" :class="{ quiet: $route.path !== '/stock' }" to="/stock" replace>{{ $t('stock.title') }}</RouterLink>
  </div>
</template>
