import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { STAPLE_FOODS, suggested } from './usual.ts'

const all = [{ name: '12 œufs', food: 'oeuf' }, { name: 'Lessive', food: null }, { name: '1 l de lait', food: 'lait' }]
const names = (list: { name: string }[]) => list.map((s) => s.name)

test('what is on the list is not suggested again', () => {
  assert.deepEqual(names(suggested(all, [{ name: '6 oeufs', food: 'oeuf' }, { name: 'lessive', food: null }], '')), ['1 l de lait'])
})
test('typing narrows the suggestions, whatever the accents and the plural', () => {
  assert.deepEqual(names(suggested(all, [], 'oeufs')), ['12 œufs'])
  assert.deepEqual(names(suggested(all, [], 'xyz')), [])
})
test('every common food exists', () => {
  const slug = (s: string) => s.toLowerCase().replaceAll('œ', 'oe').normalize('NFD').replace(/\p{M}/gu, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
  const known = new Set(readFileSync(new URL('../../src/data/foods.csv', import.meta.url), 'utf8').split('\n').map((l) => slug(l.split(';')[0]!)))
  assert.deepEqual(STAPLE_FOODS.filter((f) => !known.has(f)), [])
})
