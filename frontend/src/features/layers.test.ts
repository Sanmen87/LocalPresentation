import { expect, it } from 'vitest'
import { moveLayer, orderedElements } from './layers'
import type { Element } from '../types'

const element = (id: string, z_index: number, kind: Element['kind'] = 'text'): Element => ({ id, kind, z_index, role: 'body', text: id, x: 0, y: 0, width: 100, height: 100, font_size: 28, weight: 400, color: '#000000', fill: '#FFFFFF', radius: 0 })
const ids = (elements: Element[]) => orderedElements(elements).map(e => e.id)

it('moves one step through tied layers and keeps all 30 positions within IR bounds', () => {
  const elements = Array.from({ length: 30 }, (_, i) => element(String(i), 20))
  const moved = moveLayer(elements, '27', 'forward')
  expect(ids(moved)).toEqual([...Array.from({ length: 27 }, (_, i) => String(i)), '28', '27', '29'])
  expect(moved.every(e => e.z_index >= 0 && e.z_index <= 20)).toBe(true)
  expect(ids(moveLayer(moved, '27', 'front')).at(-1)).toBe('27')
  expect(ids(moveLayer(moved, '27', 'back'))[0]).toBe('27')
  expect(elements.every(e => e.z_index === 20)).toBe(true)
})

it('puts a shape below all text while retaining existing background and other-object order', () => {
  const elements = [element('background', 0, 'shape'), element('title', 1), element('body', 1), element('photo', 5, 'image'), element('new-shape', 8, 'shape')]
  const moved = moveLayer(elements, 'new-shape', 'under-text')
  expect(ids(moved)).toEqual(['background', 'new-shape', 'title', 'body', 'photo'])
  for (const before of elements) {
    const after = moved.find(e => e.id === before.id)!
    expect({ ...after, z_index: before.z_index }).toEqual(before)
  }
})

it('does not create edits when a boundary or nonexistent target is requested', () => {
  const elements = [element('a', 0), element('b', 1)]
  expect(moveLayer(elements, 'a', 'backward')).toBe(elements)
  expect(moveLayer(elements, 'b', 'front')).toBe(elements)
  expect(moveLayer(elements, 'unknown', 'back')).toBe(elements)
})
