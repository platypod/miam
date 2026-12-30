import type { Meal } from './changes'
import { addDays, isoDay, today } from './week'

/** The meal people are asking about: this one, or tomorrow's lunch once lunch is over. */
export function nextMeal(day?: unknown, meal?: unknown): { day: string; meal: Meal } {
  const hour = new Date().getHours()
  const which: Meal = meal === 'lunch' || meal === 'dinner' ? meal : hour < 15 ? 'lunch' : 'dinner'
  if (typeof day === 'string' && /^\d{4}-\d\d-\d\d$/.test(day) && day >= today()) return { day, meal: which }
  return { day: which === 'lunch' && hour >= 15 ? addDays(today(), 1) : today(), meal: which }
}

/** When they will eat, written with this phone's time zone. Never in the past. */
export function eatAt({ day, meal }: { day: string; meal: Meal }): string {
  const usual = new Date(`${day}T${meal === 'lunch' ? '12:30' : '20:00'}:00`)
  const at = new Date(Math.max(+usual, day === today() ? Date.now() : 0))
  const offset = -at.getTimezoneOffset()
  const two = (n: number) => String(Math.floor(Math.abs(n))).padStart(2, '0')
  return `${isoDay(at)}T${two(at.getHours())}:${two(at.getMinutes())}:00${offset < 0 ? '-' : '+'}${two(offset / 60)}:${two(Math.abs(offset) % 60)}`
}
