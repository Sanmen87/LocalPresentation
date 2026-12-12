import type { CanvasSpec, Presentation } from '../types'

export type CanvasOwner = Pick<Presentation, 'width' | 'height' | 'canvas'>
export const unitFactor = (unit: CanvasSpec['unit']) => ({ px: 1, mm: 96 / 25.4, pt: 96 / 72 })[unit]

// Persisted width/height are server-validated mirrors. Native editor coordinates
// stay CSS px; this pure adapter converts creation/margin metadata only.
export function canvasGeometry(owner?: CanvasOwner) {
  const width = owner?.width ?? 1280, height = owner?.height ?? 720, spec = owner?.canvas
  const physical = !!spec && (spec.unit !== 'px' || !!spec.physical_size || ['a4', 'a5'].includes(spec.preset || ''))
  const margin = !spec ? 64 : physical ? 12 * 96 / 25.4 : Math.max(16, Math.min(width, height) * .06)
  const f = spec ? unitFactor(spec.unit) : 1
  const margins = spec?.safe_margins ? Object.fromEntries(Object.entries(spec.safe_margins).map(([k, v]) => [k, v * f])) as Record<'left' | 'right' | 'top' | 'bottom', number>
    : { left: margin, right: margin, top: !spec ? 52 : margin, bottom: !spec ? 52 : margin }
  return { width, height, physical, margins, content: { x: margins.left, y: margins.top, width: width - margins.left - margins.right, height: height - margins.top - margins.bottom } }
}

export function canvasPreset(name: string): CanvasSpec | undefined {
  if (name === 'legacy') return undefined
  const sizes: Record<string, [number, number, CanvasSpec['unit'], CanvasSpec['preset']]> = {
    '4:3': [1024, 768, 'px', '4:3'], 'a4-portrait': [210, 297, 'mm', 'a4'], 'a4-landscape': [297, 210, 'mm', 'a4'],
    square: [900, 900, 'px', 'square'], '9:16': [720, 1280, 'px', '9:16'], custom: [900, 1200, 'px', 'custom'],
  }
  const [width, height, unit, preset] = sizes[name]
  return { version: '1.0', width, height, unit, preset, orientation: width === height ? 'square' : width > height ? 'landscape' : 'portrait', raster_dpi: 144, limits: 'bounded-v1' }
}
