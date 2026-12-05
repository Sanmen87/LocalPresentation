import type { BackgroundStyle, GradientLayer, Slide, Theme } from '../types'

export function backgroundCss(color: string, style?: BackgroundStyle | null): string {
  const layers = (style?.layers || []).map(layer => {
    const stops = layer.stops.map(stop => {
      const channels = [1, 3, 5].map(index => parseInt(stop.color.slice(index, index + 2), 16))
      return `rgba(${channels.join(',')},${stop.opacity}) ${stop.offset * layer.spread / 100}%`
    })
    const position = layer.kind === 'radial' ? `${layer.shape || 'circle'} at ${layer.center_x}% ${layer.center_y}%` : `${layer.angle}deg`
    return `${layer.kind}-gradient(${position},${stops.join(',')})`
  })
  if (style?.pattern) {
    const pattern = style.pattern
    const channels = [1, 3, 5].map(index => parseInt(pattern.color.slice(index, index + 2), 16))
    const ink = `rgba(${channels.join(',')},${pattern.opacity})`
    const tile = ` 0 0/${pattern.spacing}px ${pattern.spacing}px repeat`
    layers.unshift(...(pattern.kind === 'grid' ? [0, 90].map(angle => `linear-gradient(${angle}deg,${ink} ${pattern.thickness}px,transparent ${pattern.thickness}px)${tile}`)
      : [`radial-gradient(circle,${ink} ${pattern.thickness}px,transparent ${pattern.thickness}px)${tile}`]))
  }
  return [...layers, color].join(',')
}
export function effectiveStyle(slide: Slide, theme: Theme) {
  return slide.background_style ?? (slide.background == null ? theme.background_style : null)
}
export function slideBackground(slide: Slide, theme: Theme) { return backgroundCss(slide.background || theme.background, effectiveStyle(slide, theme)) }
export function tintBackground(style: BackgroundStyle | null | undefined, color?: string | null): BackgroundStyle | null {
  if (!style) return null
  if (!color) return style
  return { ...style, pattern: style.pattern ? { ...style.pattern, color } : style.pattern,
    layers: style.layers.map(layer => ({ ...layer, stops: layer.stops.map(stop => {
      const channels = [1, 3, 5].map(index => parseInt(stop.color.slice(index, index + 2), 16))
      const keep = stop.opacity >= .99 && (Math.min(...channels) >= 240 || Math.max(...channels) < 64)
      return { ...stop, color: keep ? stop.color : color }
    }) })) }
}
export function softCorners(color?: string): BackgroundStyle {
  return { layers: [0, 100].map(at => ({ kind: 'radial', center_x: at, center_y: at, angle: 135, spread: 100,
    stops: [{ color: color || '#A5D7F5', opacity: .95, offset: 0 }, { color: color || '#C5E6F9', opacity: .65, offset: 18 },
      { color: color || '#E1F2FC', opacity: .32, offset: 35 }, { color: color || '#FFFFFF', opacity: 0, offset: 58 }] })) }
}
export function newLayer(kind: 'radial' | 'linear' = 'radial'): GradientLayer {
  return { kind, center_x: 50, center_y: 50, angle: 135, spread: 100, stops: [{ color: '#A5D7F5', opacity: 1, offset: 0 }, { color: '#FFFFFF', opacity: 0, offset: 100 }] }
}
