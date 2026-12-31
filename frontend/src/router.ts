import { createRouter, createWebHistory } from 'vue-router'
import { startPage } from './look'
import { active, refresh, session } from './session'

const router = createRouter({
  history: createWebHistory(),
  // A new page opens at its top. The week goes to today by itself.
  scrollBehavior: (to, from, saved) => saved ?? (to.path === from.path || to.path === '/week' ? false : { top: 0 }),
  routes: [
    { path: '/', component: () => import('./pages/WeekPage.vue') }, // sent on to the opening page below
    { path: '/login', component: () => import('./pages/LoginPage.vue'), meta: { open: true } },
    { path: '/join', component: () => import('./pages/JoinPage.vue'), meta: { open: true } },
    { path: '/welcome', component: () => import('./pages/WelcomePage.vue'), meta: { alone: true } },
    { path: '/vote', component: () => import('./pages/VotePage.vue'), meta: { open: true, guest: true } },
    { path: '/share', component: () => import('./pages/SharePage.vue') },
    { path: '/week', component: () => import('./pages/WeekPage.vue') },
    { path: '/week/add', component: () => import('./pages/PlanPage.vue') },
    { path: '/week/:id', component: () => import('./pages/PlanPage.vue') },
    { path: '/tonight', component: () => import('./pages/TonightPage.vue') },
    { path: '/decide', component: () => import('./pages/DecidePage.vue') },
    { path: '/votes/:id', component: () => import('./pages/VoteResultPage.vue') },
    { path: '/people', component: () => import('./pages/PeoplePage.vue') },
    { path: '/shopping', component: () => import('./pages/ShoppingPage.vue') },
    { path: '/stock', component: () => import('./pages/StockPage.vue') },
    { path: '/shopping/plan', component: () => import('./pages/ShoppingPlanPage.vue') },
    { path: '/recipes', component: () => import('./pages/RecipesPage.vue') },
    { path: '/recipes/discover', component: () => import('./pages/RecipeDiscoverPage.vue') },
    { path: '/recipes/discover/:id', component: () => import('./pages/PublicRecipePage.vue') },
    { path: '/recipes/new', component: () => import('./pages/RecipeEditPage.vue') },
    { path: '/recipes/:id', component: () => import('./pages/RecipePage.vue') },
    { path: '/recipes/:id/cook', component: () => import('./pages/CookPage.vue') },
    { path: '/recipes/:id/cooked', component: () => import('./pages/CookedPage.vue') },
    { path: '/recipes/:id/edit', component: () => import('./pages/RecipeEditPage.vue') },
    { path: '/places', component: () => import('./pages/PlacesPage.vue') },
    { path: '/places/new', component: () => import('./pages/PlaceEditPage.vue') },
    { path: '/places/discover', component: () => import('./pages/DiscoverPage.vue') },
    { path: '/places/import', component: () => import('./pages/PlaceImportPage.vue') },
    { path: '/places/known/:kind(node|way|relation)/:number(\\d+)', component: () => import('./pages/KnownPlacePage.vue') },
    { path: '/places/:id', component: () => import('./pages/PlacePage.vue') },
    { path: '/places/:id/edit', component: () => import('./pages/PlaceEditPage.vue') },
    { path: '/places/:id/visit', component: () => import('./pages/VisitPage.vue') },
    { path: '/household', component: () => import('./pages/HouseholdPage.vue') },
    { path: '/settings', component: () => import('./pages/SettingsPage.vue'), meta: { alone: true } },
    { path: '/phone', component: () => import('./pages/PhonePage.vue'), meta: { alone: true } },
    { path: '/:rest(.*)', redirect: '/' },
  ],
})

// guest: asks nothing about the account, whose routes may be behind an access gate.
// open: works signed out. alone: works without a household.
router.beforeEach(async (to) => {
  if (to.meta.guest) return true
  if (!session.ready) {
    try { await refresh() } catch { /* App.vue offers to try again */ return true }
  }
  if (to.meta.open) return to.path === '/login' && session.me ? pendingOr('/') : true
  if (!session.me) {
    if (to.path === '/share') sessionStorage.setItem('miam.next', to.fullPath)
    return '/login'
  }
  // Coming back from the login provider with an invitation or a shared link in hand.
  const next = pendingOr('')
  if (next && next !== to.path) return next
  if (!active.value && !to.meta.alone) return '/welcome'
  // Meal ideas need the network, the week does not.
  if (to.path === '/') return { path: navigator.onLine === false && startPage() === '/tonight' ? '/week' : startPage(), replace: true }
})

function pendingOr(fallback: string): string {
  if (sessionStorage.getItem('miam.invitation')) return '/join'
  const next = sessionStorage.getItem('miam.next')
  sessionStorage.removeItem('miam.next')
  return next ?? fallback
}

export default router
