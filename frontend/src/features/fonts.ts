import { fontManifest } from './typography'
import { useEffect, useState } from 'react'
import { fetchFont } from '../api'
import type { Element, FontFamily, Presentation, Theme } from '../types'

export const builtInFonts: FontFamily[] = ['Arial', 'Georgia', 'Verdana', 'Tahoma', 'Trebuchet MS', 'Courier New']
export const fontAlias = (id: string) => `lps-font-${id.replaceAll('-', '')}`
export function textFont(theme: Theme, element?: Element) {
  const family = element?.font_asset_id ? fontAlias(element.font_asset_id) : element?.font_family || (theme.font_asset_id ? fontAlias(theme.font_asset_id) : theme.font)
  return `"${family}", sans-serif`
}
export function useProjectFonts(projectId: string, deck: Presentation, onError: (message: string) => void) {
  const ids = [...new Set([deck.theme.font_asset_id, ...deck.slides.flatMap(slide => slide.elements.map(el => el.font_asset_id))].filter((id): id is string => !!id))].sort().join(',')
  const descriptors = JSON.stringify(Object.fromEntries(Object.entries(fontManifest(deck)).map(([id,f]) => [id, f.weight_min && f.weight_max ? (f.weight_min===f.weight_max ? `${f.weight_min}` : `${f.weight_min} ${f.weight_max}`) : '100 900'])))
  const [loading, setLoading] = useState(false)
  useEffect(() => {
    if (!ids) return
    let active = true
    const faces: FontFace[] = []
    setLoading(true)
    Promise.all(ids.split(',').map(async id => {
      const content = await fetchFont(projectId, id)
      const face = await new FontFace(fontAlias(id), content, { weight: JSON.parse(descriptors)[id] || '100 900' }).load()
      if (active) { document.fonts.add(face); faces.push(face) }
    })).catch(error => { if (active) onError(error.message) }).finally(() => { if (active) setLoading(false) })
    return () => { active = false; faces.forEach(face => document.fonts.delete(face)) }
  }, [projectId, ids, descriptors, onError])
  return loading
}
