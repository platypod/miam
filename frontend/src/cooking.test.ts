import assert from 'node:assert/strict'
import { test } from 'node:test'
import type { Stock } from './changes.ts'
import { used } from './cooking.ts'

const have = (food: string, more: Partial<Stock> = {}): Stock => ({ id: food, name: '', food, place: 'fridge', quantity: null, unit: null, expires_on: null, estimated: true, thawed: false, leftover: false, recipe_id: null, portions: null, ...more })
const line = (food: string, quantity: number | null = null, unit: string | null = null) => ({ status: 'read' as const, food, quantity, quantity_max: null, unit })
const days = (food: string) => ({ creme: 7, oeuf: 21, lardon: 5 } as Record<string, number>)[food] ?? null
const none = new Set<string>()
const brief = (list: ReturnType<typeof used>) => list.map((u) => [u.stock.id, u.finished, u.left])

test('a known amount goes down, in its own unit', () => {
  assert.deepEqual(brief(used([line('farine', 250, 'g')], 2, [have('farine', { quantity: 2, unit: 'kg' })], days, none)), [['farine', false, 1.5]])
  assert.deepEqual(brief(used([line('lait', 50, 'cl')], 2, [have('lait', { quantity: 1, unit: 'l' })], days, none)), [['lait', true, null]])
})
test('without an amount, fresh food is finished and what lasts is not', () => {
  assert.deepEqual(brief(used([line('creme', 20, 'cl'), line('oeuf', 3), line('sel')], 1, [have('creme'), have('oeuf'), have('sel'), have('pomme')], days, none)),
    [['creme', true, null], ['oeuf', false, null], ['sel', false, null]])
})
test('food another planned dish needs is not finished', () => {
  assert.deepEqual(brief(used([line('creme')], 1, [have('creme')], days, new Set(['creme']))), [['creme', false, null]])
})
test('the oldest goes first, and only as far as needed', () => {
  const stock = [have('lardon', { id: 'new', quantity: 200, unit: 'g', expires_on: '2026-01-09' }), have('lardon', { id: 'old', quantity: 100, unit: 'g', expires_on: '2026-01-02' })]
  assert.deepEqual(brief(used([line('lardon', 150, 'g')], 1, stock, days, none)), [['old', true, null], ['new', false, 150]])
  assert.deepEqual(brief(used([line('lardon', 100, 'g')], 1, stock, days, none)), [['old', true, null]])
  assert.deepEqual(brief(used([line('creme')], 1, [have('creme', { id: 'a', expires_on: '2026-01-01' }), have('creme', { id: 'b', expires_on: '2026-01-05' })], days, none)), [['a', true, null], ['b', false, null]])
})
test('amounts that cannot be compared are left to the cook', () => {
  assert.deepEqual(brief(used([line('lardon', 100, 'g')], 1, [have('lardon', { quantity: 2, unit: 'packet' })], days, none)), [['lardon', true, null]])
})
