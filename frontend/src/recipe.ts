import type { Food, Ingredient } from './api'
import { i18n } from './i18n'
import { cached } from './store'

const METRIC = ['mg', 'g', 'kg', 'ml', 'cl', 'dl', 'l', 'cm']
const FRACTIONS: [number, string][] = [[0.25, '¼'], [1 / 3, '⅓'], [0.5, '½'], [2 / 3, '⅔'], [0.75, '¾']]

export function formatNumber(value: number, unit: string | null = null): string {
  const whole = Math.floor(value + 0.02)
  const rest = value - whole
  if (!METRIC.includes(unit ?? '') && value < 10) {
    if (Math.abs(rest) <= 0.02 && whole) return String(whole)
    const fraction = FRACTIONS.find(([f]) => Math.abs(rest - f) <= 0.02)
    if (fraction) return whole ? `${whole} ${fraction[1]}` : fraction[1]
  }
  return new Intl.NumberFormat(i18n.global.locale.value, { maximumFractionDigits: value >= 100 ? 0 : value >= 10 ? 1 : 2, useGrouping: false }).format(value)
}

/**
 * The line as written, with its quantity multiplied. `partial` is true when the line holds
 * something we did not multiply: a second number, or a quantity we cannot locate.
 */
export function scaled(line: Ingredient, factor: number): { text: string; partial: boolean } {
  if (factor === 1 || line.quantity === null) return { text: line.raw, partial: false }
  if (line.qty_start === null || line.qty_end === null) return { text: line.raw, partial: true }
  const letters = [...line.raw] // the server counts characters, not UTF-16 units
  const before = letters.slice(0, line.qty_start).join('').replace(/^une? $/i, '') // "Un ½ cube"
  const old = letters.slice(line.qty_start, line.qty_end).join('')
  const after = letters.slice(line.qty_end).join('')
  let value = formatNumber(line.quantity * factor, line.unit)
  if (line.quantity_max) value += ` – ${formatNumber(line.quantity_max * factor, line.unit)}`
  if (/(de|d['’])$/i.test(old) && !after.startsWith(' ')) value += ' ' // "une douzaine d'huîtres"
  return { text: before + value + after, partial: /[\d½¼¾⅓⅔]/.test(before + after) }
}

/** Comparable text: no accents, no capitals, "oeuf" and "œuf" alike. */
export const plain = (text: string) => text.toLowerCase().replaceAll('œ', 'oe').normalize('NFD').replace(/\p{M}/gu, '')

/** Words to look for in `plain` text. Without their plural, so "oeufs" finds "oeuf". */
export const searchWords = (text: string) => plain(text).split(/[^\p{L}\d]+/u).filter(Boolean).map((w) => (w.length > 3 ? w.replace(/[sx]$/, '') : w))

let foods: Promise<Map<string, Food>> | undefined
export function loadFoods(): Promise<Map<string, Food>> {
  foods ??= cached<Food[]>('/foods').then((list) => new Map(list.map((f) => [f.id, f])))
  foods.catch(() => { foods = undefined })
  return foods
}
export const foodName = (food: Food | undefined) => food?.[i18n.global.locale.value as 'fr' | 'en'] ?? ''

/** What has a season among these foods, sorted for a month: 1 is January. */
export function inSeason(ids: string[], foods: Map<string, Food>, month: number): { good: string[]; bad: string[] } {
  const known = ids.filter((f) => foods.get(f)?.months)
  const good = known.filter((f) => foods.get(f)!.months!.includes(month))
  return { good, bad: known.filter((f) => !good.includes(f)) }
}
export const thisMonth = () => new Date().getMonth() + 1
export const monthName = () => new Intl.DateTimeFormat(i18n.global.locale.value, { month: 'long' }).format(new Date())

export function duration(minutes: number): string {
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  return h ? `${h} h${m ? ` ${m}` : ''}` : `${m} min`
}

/** Durations named in a step, in seconds: "20 à 25 minutes" gives 20 minutes, "1 h 30" gives 90. */
export function durations(step: string): number[] {
  const found = new Set<number>()
  const amount = String.raw`(\d+(?:[.,]\d+)?)(?:\s*(?:à|a|-|–|ou|to|or)\s*\d+(?:[.,]\d+)?)?`
  const pattern = new RegExp(String.raw`(?<![\d.,])(?:${amount}\s*(?:h|heures?|hours?|hrs?)(?![a-zà-ÿ])(?:\s*(?:et |and )?(\d{1,2})(?!\d)(?:\s*(?:min(?:utes?)?|mn)(?![a-zà-ÿ]))?(?!\s*(?:g|cl|ml|°)))?|${amount}\s*(?:minutes?|mins?|mn)(?![a-zà-ÿ])|${amount}\s*(?:secondes?|seconds?|secs?|s)(?![a-zà-ÿ]))`, 'gi')
  const number = (text: string) => Number(text.replace(',', '.'))
  for (const [, h, hm, m, s] of step.matchAll(pattern)) {
    const seconds = h ? number(h) * 3600 + Number(hm ?? 0) * 60 : m ? number(m) * 60 : number(s!)
    if (seconds > 0 && seconds <= 86_400) found.add(Math.round(seconds))
  }
  return [...found]
}
