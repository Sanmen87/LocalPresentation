import { useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api, authHeaders } from '../api'
import { SlideCanvas } from '../components/SlideCanvas'
import { fontAlias } from './fonts'
import { useWorkflowText } from './workflowText'
import type { DesignSelection, Presentation } from '../types'

export function TemplatePreview({ id, preset, compact = false, selection = {} as DesignSelection }: { id?: string; preset?: 'editorial' | 'midnight' | 'botanical'; compact?: boolean; selection?: DesignSelection }) {
  const w = useWorkflowText(); const [index, setIndex] = useState(0)
  const query = useQuery({ queryKey: ['template-preview', id || preset, selection, compact], queryFn: () => api<Presentation>(preset ? `/design-presets/${preset}/preview` : `/templates/${id}/preview${compact?'?compact=true':''}`, 'POST', { design: { ...selection, style: preset || 'template', template_id: preset ? null : id } }), staleTime: 60000, enabled: !!(id || preset) })
  const ids = [...new Set([query.data?.theme.font_asset_id, ...(query.data?.slides.flatMap(s => s.elements.map(e => e.font_asset_id)) || [])].filter((v): v is string => !!v))].sort().join(',')
  const [fontError, setFontError] = useState('')
  useEffect(() => {
    const controller = new AbortController(); const faces: FontFace[] = []; let live = true
    setFontError('')
    if (ids) Promise.all(ids.split(',').map(async fid => {
      const response = await fetch(`/api/templates/${id}/fonts/${fid}`, { headers: authHeaders(), signal: controller.signal })
      if (!response.ok) throw new Error('Font preview unavailable')
      const face = await new FontFace(fontAlias(fid), await response.arrayBuffer(), { weight: '100 900' }).load()
      if (live) { document.fonts.add(face); faces.push(face) }
    })).catch(error => { if (live) setFontError(error.message) })
    return () => { live = false; controller.abort(); faces.forEach(face => document.fonts.delete(face)) }
  }, [id, ids])
  return <div className={`real-template-preview ${compact ? 'compact-template-preview' : ''}`}>{query.data ? <><SlideCanvas canvas={query.data} slide={query.data.slides[compact ? 0 : index]} theme={query.data.theme} label={w.preview}/>{!compact && <div className="preview-pages">{query.data.slides.map((_, i) => <button type="button" key={i} aria-label={`${w.preview} ${i + 1}`} aria-pressed={i === index} onClick={() => setIndex(i)}>{i + 1}</button>)}</div>}</> : query.error ? <span role="alert">{query.error.message}</span> : <span role="status">…</span>}{fontError && <span role="alert">{fontError}</span>}</div>
}
