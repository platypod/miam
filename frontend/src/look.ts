/**
 * How the app looks on this device: a copy of the account's choices, so that it opens in the
 * right colours, even without a network. Imported first by main.ts. The colours are in style.css.
 */
export const THEMES = ['auto', 'light', 'dark'] as const
export const PALETTES = ['orange', 'green', 'blue', 'purple', 'grey'] as const
export const TEXT_SIZES = ['normal', 'large', 'larger'] as const
export const START_PAGES = ['tonight', 'week', 'shopping', 'recipes', 'places'] as const

export interface Look { theme: (typeof THEMES)[number]; palette: (typeof PALETTES)[number]; text_size: (typeof TEXT_SIZES)[number]; start_page: (typeof START_PAGES)[number] }

const KEY = 'miam.look'
const night = matchMedia('(prefers-color-scheme: dark)')
let look: Partial<Look> = {}
try { look = JSON.parse(localStorage.getItem(KEY) ?? '{}') ?? {} } catch { /* unreadable: as if absent */ }

function show() {
  const root = document.documentElement
  root.dataset.theme = look.theme === 'light' || look.theme === 'dark' ? look.theme : night.matches ? 'dark' : 'light'
  root.dataset.palette = look.palette ?? 'orange'
  root.dataset.text = look.text_size ?? 'normal'
  // The phone's own bar, above the page.
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', getComputedStyle(root).getPropertyValue('--bg').trim())
}
show()
night.addEventListener('change', show)

export function useLook({ theme, palette, text_size, start_page }: Partial<Look>) {
  look = { theme, palette, text_size, start_page }
  localStorage.setItem(KEY, JSON.stringify(look))
  show()
}
export function forgetLook() {
  look = {}
  localStorage.removeItem(KEY)
}
export const startPage = () => `/${START_PAGES.find((p) => p === look.start_page) ?? 'tonight'}`
