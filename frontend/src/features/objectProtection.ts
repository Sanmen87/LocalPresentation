import type { Element, ObjectProtection } from '../types'

export const userProtection = (): ObjectProtection => ({ version: '1.0', provenance: 'user', layout: true, style: true, content: true })
const layout = ['x', 'y', 'width', 'height', 'z_index', 'connector_anchor']
const style = ['font_size', 'font_family', 'font_asset_id', 'text_align', 'line_height', 'color', 'fill', 'weight', 'radius', 'stroke_width', 'effects', 'vector', 'icon_badge', 'text_style']
const content = ['text', 'alt', 'asset_id', 'image_prompt', 'image_generation', 'image_media', 'vector', 'icon_id', 'object_fit', 'focal_x', 'focal_y']

export function protectEdit(element: Element, changes: Partial<Element>): ObjectProtection | null | undefined {
  if ('protection' in changes) return changes.protection
  const keys = Object.keys(changes)
  const prior = element.protection || { version: '1.0' as const, provenance: 'unknown' as const, layout: false, style: false, content: false }
  return { ...prior, provenance: 'user',
    layout: prior.layout || keys.some(k => layout.includes(k)),
    style: prior.style || keys.some(k => style.includes(k)),
    content: prior.content || keys.some(k => content.includes(k)) }
}
