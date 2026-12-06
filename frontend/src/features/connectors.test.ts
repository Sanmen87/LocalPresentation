import { describe, expect, it } from 'vitest'
import type { Element } from '../types'
import { connectorPoints, removeConnected } from './connectors'

const a = { id: 'a', kind: 'shape', x: 100, y: 250, width: 200, height: 100 } as Element
const b = { ...a, id: 'b', x: 600 }
const edge = { id: 'e', kind: 'connector', connector_from: 'a', connector_to: 'b' } as Element
describe('attached connections', () => {
  it('uses the same edge-center routing as standalone exports and follows moved blocks', () => {
    expect(connectorPoints(edge, [a, b])).toBe('300,300 450,300 450,300 600,300')
    expect(connectorPoints(edge, [a, { ...b, y: 400 }])).toBe('300,300 450,300 450,450 600,450')
    expect(connectorPoints(edge, [a, { ...b, x: 100, y: 500 }])).toBe('200,350 200,425 200,425 200,500')
  })
  it('routes an explicitly left-anchored vertical process through the icon spine', () => {
    const top = { ...a, x: 92, y: 200, width: 900, height: 90 } as Element
    const bottom = { ...top, id: 'b', y: 400 } as Element
    expect(connectorPoints({ ...edge, connector_anchor: 'left' }, [top, bottom])).toBe('92,290 92,345 92,345 92,400')
    expect(connectorPoints(edge, [top, bottom])).toBe('542,290 542,345 542,345 542,400')
  })

  it('removes attached arrows when deleting a block and keeps independent blocks', () => {
    expect(removeConnected([a, b, edge], 'a')).toEqual([b])
    expect(removeConnected([a, b, edge], 'e')).toEqual([a, b])
  })
})
