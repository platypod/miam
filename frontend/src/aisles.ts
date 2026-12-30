import type { Food } from './api'
import type { Amount } from './changes'
import { i18n } from './i18n'
import { foodName, formatNumber } from './recipe'

/** In the usual order of a supermarket: fresh first, frozen last. */
const ORDER = ['produce', 'bakery', 'meat', 'fish', 'dairy', 'grocery', 'canned', 'condiments', 'spices', 'baking', 'drinks', 'alcohol', 'other', 'frozen']
const known = (aisle: string) => (ORDER.includes(aisle) ? aisle : 'other')

export function byAisle<T extends { aisle: string }>(items: T[], name: (i: T) => string): { aisle: string; items: T[] }[] {
  return ORDER.map((aisle) => ({ aisle, items: items.filter((i) => known(i.aisle) === aisle).sort((a, b) => name(a).localeCompare(name(b))) })).filter((a) => a.items.length)
}

export const itemName = (i: { name: string; food: string | null }, foods: Map<string, Food>) => i.name || foodName(foods.get(i.food ?? '')) || (i.food ?? '').replaceAll('-', ' ')

/** "1,5 kg", "3 gousses", "× 2". Kinds that cannot be added up stay side by side. */
export const itemAmounts = (amounts: Amount[]) => amounts.map(({ quantity, unit }) => {
  const number = formatNumber(quantity, unit)
  if (!unit) return number
  if (unit === 'x') return `× ${number}`
  // French counts 1.5 as singular, English as plural.
  const many = i18n.global.locale.value === 'fr' ? quantity >= 2 : quantity > 1
  return `${number} ${i18n.global.t(`amounts.${unit}`, many ? 2 : 1)}`
}).join(' + ')
