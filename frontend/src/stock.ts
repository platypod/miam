import type { Food } from './api'
import { itemAmounts, itemName } from './aisles'
import type { Stock } from './changes'
import { addDays, today } from './week'

export const LEFTOVER_DAYS = 3
export const FREEZER_DAYS = 90
export const isLate = (s: Stock) => !!s.expires_on && s.expires_on < today()
/** To eat within two days. What is frozen can wait. */
export const isSoon = (s: Stock) => !!s.expires_on && s.place !== 'freezer' && !isLate(s) && s.expires_on <= addDays(today(), 2)
/** Never offer more days for these: looks and smell do not tell. */
export const isRisky = (s: Stock, foods: Map<string, Food>) => s.leftover || ['meat', 'fish'].includes(foods.get(s.food ?? '')?.aisle ?? '')
export const stockName = (s: Stock, foods: Map<string, Food>) => itemName(s, foods)
export const stockAmount = (s: Stock) => (s.quantity ? itemAmounts([{ quantity: s.quantity, unit: s.unit }]) : '')
