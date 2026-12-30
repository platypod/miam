import type { Ingredient } from './api'
import type { Stock } from './changes'

/** What a cooked recipe did to the stock: a proposal the cook corrects, never a certainty. */
export interface Used { stock: Stock; finished: boolean; left: number | null }

const BASE: Record<string, [string, number]> = { mg: ['g', 0.001], g: ['g', 1], kg: ['g', 1000], ml: ['ml', 1], cl: ['ml', 10], dl: ['ml', 100], l: ['ml', 1000] }
const base = (unit: string | null): [string, number] => BASE[unit ?? ''] ?? [unit ?? '', 1]
/** Foods bought for one or two meals. Butter, eggs or flour outlast a recipe. */
const QUICK = 10

export function used(lines: Pick<Ingredient, 'status' | 'food' | 'unit' | 'quantity' | 'quantity_max'>[], factor: number, stock: Stock[], days: (food: string) => number | null | undefined, neededLater: Set<string>): Used[] {
  const out: Used[] = []
  for (const food of new Set(lines.filter((l) => l.status !== 'heading' && l.food).map((l) => l.food!))) {
    const needs = new Map<string, number>()
    for (const l of lines) if (l.food === food && l.quantity) {
      const [unit, scale] = base(l.unit)
      needs.set(unit, (needs.get(unit) ?? 0) + (l.quantity_max ?? l.quantity) * scale * factor)
    }
    let guessed = false
    // The oldest first, as anyone would.
    for (const s of stock.filter((x) => x.food === food && !x.leftover).sort((a, b) => (a.expires_on ?? '9').localeCompare(b.expires_on ?? '9'))) {
      const [unit, scale] = base(s.unit)
      const need = needs.get(unit)
      if (s.quantity !== null && need !== undefined) {
        const taken = Math.min(need, s.quantity * scale)
        needs.set(unit, need - taken)
        const left = s.quantity - taken / scale
        const finished = left <= s.quantity * 0.05
        if (taken > 0) out.push({ stock: s, finished, left: finished ? null : Math.round(left * 100) / 100 })
      } else {
        const short = days(food)
        out.push({ stock: s, finished: !guessed && typeof short === 'number' && short <= QUICK && !neededLater.has(food), left: null })
        guessed = true
      }
    }
  }
  return out
}
