import type { CSSProperties } from 'react'
import type { BlockEffects, Element, PhotoFramePreset } from '../types'
import rawCatalog from './photoFrameCatalog.json'

export const defaultEffects: Required<BlockEffects> = { shadow: 'none', frame: 'none', frame_color: '#FFFFFF', border_color: '#CCD3D8', border_width: 1, frame_width: 12, secondary_color: '#A777E3', gradient_angle: 135, offset: 12, rotation: 0, caption: '', caption_color: '#333333' }
export interface PhotoPreset { id: PhotoFramePreset; category: string; name_ru: string; name_en: string; use: string; radius: number; tint: ('border_color' | 'frame_color')[]; effects: Partial<BlockEffects> | null }
export const photoPresets = rawCatalog as PhotoPreset[]
export const shadows = { none: 'none', soft: '0 6px 18px rgba(0,0,0,0.16)', floating: '0 18px 38px rgba(0,0,0,0.22),0 3px 8px rgba(0,0,0,0.10)' }
const filters = { none: 'none', soft: 'drop-shadow(0 6px 9px rgba(0,0,0,0.16))', floating: 'drop-shadow(0 18px 19px rgba(0,0,0,0.22)) drop-shadow(0 3px 4px rgba(0,0,0,0.10))' }
export const imageInnerStyle: CSSProperties = { width: '100%', height: '100%', overflow: 'hidden', borderRadius: 'inherit' }
const px = (value: number) => `${value}px`
const rgba = (color: string, opacity: number) => `rgba(${parseInt(color.slice(1,3),16)},${parseInt(color.slice(3,5),16)},${parseInt(color.slice(5,7),16)},${opacity})`
const polygon = (cut: number) => `polygon(${px(cut)} 0,100% 0,100% calc(100% - ${px(cut)}),calc(100% - ${px(cut)}) 100%,0 100%,0 ${px(cut)})`
export interface FrameLayout { outer: CSSProperties; inner: CSSProperties; layers: { kind: string; style: CSSProperties; back: boolean }[]; caption: string; captionStyle: CSSProperties }

export function presetPatch(element: Element, id: PhotoFramePreset, accent?: string): Partial<Element> {
  const preset = photoPresets.find(p => p.id === id)!
  if (!preset.effects) return { effects: null, radius: 0 }
  const effects: Required<BlockEffects> = { ...defaultEffects, ...preset.effects, caption: element.effects?.caption || '' }
  if (accent) for (const field of preset.tint) effects[field] = accent
  const patch: Partial<Element> = { effects, ...(element.kind === 'image' ? { radius: preset.radius } : {}) }
  if (effects.frame === 'circle') {
    const size = Math.min(element.width, element.height)
    Object.assign(patch, { width: size, height: size, x: element.x + (element.width - size) / 2, y: element.y + (element.height - size) / 2, object_fit: 'cover' })
  }
  return patch
}

export function effectLayout(el: Element): FrameLayout {
  const result: FrameLayout = { outer: {}, inner: { ...imageInnerStyle }, layers: [], caption: '', captionStyle: {} }
  if (el.kind !== 'image' && el.kind !== 'shape') return result
  if (!el.effects) { if (el.kind === 'shape') result.outer.borderRadius = el.radius; return result }
  const effect: Required<BlockEffects> = { ...defaultEffects, ...el.effects }
  const outer = result.outer, inner = result.inner, frame = effect.frame, w = el.width, h = el.height
  const pad = Math.min(effect.frame_width, w * .12, h * .12), border = Math.min(effect.border_width, w * .08, h * .08), offset = Math.min(effect.offset, w * .2, h * .2)
  outer.borderRadius = el.radius; outer.boxShadow = shadows[effect.shadow]
  if (effect.rotation) outer.transform = `rotate(${effect.rotation}deg)`
  const layer = (kind: string, style: CSSProperties, back = false) => result.layers.push({ kind, style: { position: 'absolute', pointerEvents: 'none', ...style }, back })
  if (['line','offset','circle','leaf'].includes(frame)) outer.border = `${px(border)} solid ${effect.border_color}`
  if (['photo','polaroid','matte','gradient','tape','stack'].includes(frame)) {
    let bottom = frame === 'polaroid' ? Math.min(h * .26, pad * 2.8) : pad
    if (frame === 'polaroid' && effect.caption) {
      bottom = Math.min(h * .4, Math.max(bottom, pad + 44.8))
      const available = Math.max(1,w - 2 * pad), area = Math.max(1,bottom - pad * .4); let font = 14
      while (font > 8 && Math.ceil(Array.from(effect.caption).length * font / available) * font * 1.15 > area) font--
      result.caption = effect.caption
      result.captionStyle = { position: 'absolute', left: pad, right: pad, top: h - bottom, height: area, display: 'flex', alignItems: 'center', justifyContent: 'center', textAlign: 'center', fontSize: font, lineHeight: '1.15', color: effect.caption_color, whiteSpace: 'normal', overflow: 'hidden', overflowWrap: 'anywhere', pointerEvents: 'none', zIndex: 3 }
    }
    outer.padding = `${px(pad)} ${px(pad)} ${px(bottom)}`; outer.background = effect.frame_color
  }
  if (frame === 'matte') { outer.border = `${px(border)} solid ${effect.border_color}`; inner.border = `1px solid ${rgba(effect.border_color,.35)}` }
  else if (frame === 'offset') { const hard = `${px(offset)} ${px(offset)} 0 ${effect.frame_color}`; outer.boxShadow = effect.shadow === 'none' ? hard : shadows[effect.shadow] + ',' + hard }
  else if (frame === 'gradient') { outer.background = `linear-gradient(${effect.gradient_angle}deg,${effect.border_color},${effect.secondary_color})`; inner.borderRadius = Math.max(0,el.radius - pad) }
  else if (frame === 'inset') layer('inset', { inset: offset, border: `${px(border)} solid ${rgba(effect.border_color,.8)}`, borderRadius: Math.max(0,el.radius - offset), zIndex: 2 })
  else if (frame === 'circle') { outer.padding = px(pad); outer.background = effect.frame_color; outer.borderRadius = inner.borderRadius = '50%' }
  else if (frame === 'browser') {
    const header = Math.min(28,h * .18), dot = Math.min(8,header * .3,w / 14)
    outer.padding = `${px(header)} 0 0`; outer.background = effect.frame_color; outer.border = `${px(border)} solid ${effect.border_color}`
    inner.borderRadius = `0 0 ${px(Math.max(0,el.radius - border))} ${px(Math.max(0,el.radius - border))}`
    for (const [i,color] of ['#FF5F56','#FFBD2E','#27C93F'].entries()) layer('browser-dot', { top: (header - dot) / 2, left: Math.min(14,w * .08) + i * dot * 1.75, width: dot, height: dot, borderRadius: '50%', background: color, zIndex: 2 })
  } else if (frame === 'corners') {
    const size = Math.min(effect.offset,w * .28,h * .28), thickness = Math.min(border,size * .3)
    const directions = ['right','bottom','left','bottom','right','top','left','top']
    outer.padding = px(pad); outer.backgroundImage = directions.map(d => `linear-gradient(to ${d},${effect.border_color} ${px(thickness)},transparent ${px(thickness)})`).join(',')
    outer.backgroundPosition = '0 0,0 0,100% 0,100% 0,0 100%,0 100%,100% 100%,100% 100%'; outer.backgroundRepeat = 'no-repeat'; outer.backgroundSize = `${px(size)} ${px(size)}`
  } else if (frame === 'cut') {
    outer.padding = px(pad); outer.boxShadow = 'none'; outer.filter = filters[effect.shadow]
    layer('cut-surface', { inset: 0, background: effect.border_color, clipPath: polygon(offset), zIndex: 0 }, true)
    Object.assign(inner, { position: 'relative', zIndex: 1, clipPath: polygon(Math.max(0,offset - pad * .5)), borderRadius: 0 })
  } else if (frame === 'tape') {
    outer.overflow = 'visible'; const width = Math.min(90,w * .45), height = Math.min(24,h * .15)
    layer('tape', { top: -Math.min(offset,height * .5), left: (w - width) / 2, width, height, transform: 'rotate(-3deg)', background: rgba(effect.secondary_color,.75), boxShadow: '0 1px 3px rgba(0,0,0,0.1)', zIndex: 2 })
  } else if (frame === 'leaf') { outer.borderRadius = `${px(el.radius)} 0 ${px(el.radius)} 0`; inner.borderRadius = `${px(Math.max(0,el.radius - border))} 0 ${px(Math.max(0,el.radius - border))} 0` }
  else if (frame === 'stack') {
    Object.assign(outer, { overflow: 'visible', isolation: 'isolate', background: 'transparent', padding: px(pad + border) })
    for (const [angle,zIndex] of [[-4,-2],[3,-1]]) layer('stack-back', { inset: 0, background: effect.frame_color, border: `${px(border)} solid ${effect.border_color}`, borderRadius: el.radius, transform: `rotate(${angle}deg)`, zIndex }, true)
    layer('stack-front', { inset: 0, background: effect.frame_color, border: `${px(border)} solid ${effect.border_color}`, borderRadius: el.radius, zIndex: 0 }, true)
    Object.assign(inner, { position: 'relative', zIndex: 1 })
  }
  return result
}
export function effectStyles(el: Element): CSSProperties { return effectLayout(el).outer }
