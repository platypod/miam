import assert from 'node:assert/strict'
import { test } from 'node:test'
import { play, shuffled, sliceAt, stopAt } from './pick.ts'

test('the wheel stops on the slice that was drawn', () => {
  for (const slices of [2, 3, 7, 10]) for (let index = 0; index < slices; index++) for (const luck of [0, 0.5, 0.999]) for (const from of [0, 1234.5]) {
    const angle = stopAt(index, slices, from, () => luck)
    assert.equal(sliceAt(angle, slices), index)
    assert.ok(angle >= from + 1800)
  }
})
test('a tournament ends with one of them, after one duel less than there are', () => {
  let line = ['a', 'b', 'c', 'd', 'e']
  let duels = 0
  while (line.length > 1) { line = play(line, line[1] === 'c' || line[1] === 'e' ? 1 : 0); duels++ }
  assert.equal(duels, 4)
  assert.equal(line.length, 1)
})
test('shuffling loses nobody, and every order comes out', () => {
  const seen = new Set(Array.from({ length: 500 }, () => shuffled([1, 2, 3]).join('')))
  assert.equal(seen.size, 6)
})
