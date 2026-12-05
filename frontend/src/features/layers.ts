import type { Element } from '../types'

export type LayerAction = 'front' | 'back' | 'forward' | 'backward' | 'under-text'

// CSS and the stable server sort both paint equal z-index values in array order.
export function orderedElements(elements: Element[]) {
  return elements.map((element, index) => ({ element, index }))
    .sort((a, b) => a.element.z_index - b.element.z_index || a.index - b.index).map(item => item.element)
}

export function moveLayer(elements: Element[], id: string, action: LayerAction): Element[] {
  const ordered = orderedElements(elements)
  const index = ordered.findIndex(e => e.id === id)
  if (index < 0) return elements
  const rest = ordered.filter(e => e.id !== id)
  const firstText = rest.findIndex(e => e.kind === 'text')
  const target = action === 'front' ? rest.length : action === 'back' ? 0
    : action === 'forward' ? Math.min(rest.length, index + 1)
    : action === 'backward' ? Math.max(0, index - 1)
    : firstText < 0 ? index : firstText
  if (target === index) return elements
  rest.splice(target, 0, ordered[index])
  // IR supports 30 elements and z-index 0–20. Stable ties retain all 30 positions.
  return rest.map((element, position) => ({ ...element, z_index: Math.min(position, 20) }))
}
