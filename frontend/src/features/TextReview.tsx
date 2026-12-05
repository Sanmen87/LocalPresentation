import { useEffect, useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { api } from '../api'
import { Modal } from '../components/Modal'
import { useWorkflowText } from './workflowText'
import type { Outline, OutlineSlide, Project } from '../types'

export function TextReview({ project, disabled, onApproved, onDirty, onPending, onError }: {
  project: Project; disabled: boolean; onApproved: () => void; onDirty: (value: boolean) => void; onPending: (value: boolean) => void; onError: (message: string) => void
}) {
  const w = useWorkflowText(); const client = useQueryClient()
  const [outline, setOutline] = useState<Outline>(structuredClone(project.storyboard!.outline))
  const [rewrites, setRewrites] = useState<Record<number, string>>({})
  const [selected, setSelected] = useState(0); const [instruction, setInstruction] = useState('')
  const [pending, setPending] = useState(false)
  const [proposal, setProposal] = useState<{ slide: OutlineSlide; provider: string; mock: boolean; source_mode: string } | null>(null)
  const controller = useRef<AbortController | null>(null)
  const dirty = JSON.stringify(outline) !== JSON.stringify(project.storyboard!.outline)
  useEffect(() => { setOutline(structuredClone(project.storyboard!.outline)); setRewrites({}); setProposal(null) }, [project.revision])
  useEffect(() => { onDirty(dirty); return () => onDirty(false) }, [dirty, onDirty])
  useEffect(() => () => { controller.current?.abort(); onPending(false) }, [onPending])
  const index = Math.min(selected, outline.slides.length - 1); const slide = outline.slides[index]
  const locked = disabled || pending
  const valid = outline.slides.every(s => s.title.trim() && s.purpose.trim() && s.bullets.length >= 1 && s.bullets.length <= 3 && s.bullets.every(b => b.trim() && b.length <= 160))
  function patch(changes: Partial<OutlineSlide>) { const next = structuredClone(outline); Object.assign(next.slides[index], changes); setOutline(next) }
  async function act(operation: (signal: AbortSignal) => Promise<void>) {
    setPending(true); onPending(true); controller.current = new AbortController()
    try { await operation(controller.current.signal) } catch (error) { if ((error as Error).name !== 'AbortError') onError((error as Error).message) }
    finally { setPending(false); onPending(false); controller.current = null }
  }
  async function save(approve = false) {
    await act(async signal => {
      const next = await api<Project>(`/projects/${project.id}/storyboard${approve ? '/approve' : ''}`, approve ? 'POST' : 'PUT', { revision: project.revision, outline, rewrite_providers: rewrites }, { signal })
      client.setQueryData(['project', project.id], next); client.invalidateQueries({ queryKey: ['projects'] })
      if (approve) onApproved()
    })
  }
  return <section className="text-review">
    <div className="workflow-heading"><div><h2>{w.text}</h2><p>{w.textHelp}</p></div><span className={dirty ? 'unsaved' : 'save-state'}>{dirty ? w.unsaved : w.saved}</span></div>
    {(project.storyboard!.provider === 'mock' || Object.values(project.storyboard!.rewritten).includes('mock') || Object.values(rewrites).includes('mock')) && <p className="mock-banner">MOCK · {w.text}</p>}
    <div className="text-review-grid"><nav className="text-slide-list" aria-label={w.text}>{outline.slides.map((s, i) => <button key={i} disabled={pending} className={i === index ? 'selected' : ''} onClick={() => { setSelected(i); setProposal(null) }}><small>{String(i + 1).padStart(2, '0')}</small><span>{s.title || w.title}</span></button>)}</nav>
      <div className="text-slide-form"><h3>{index + 1} / {outline.slides.length}</h3><fieldset disabled={locked}>
        <label>{w.title}<input required maxLength={120} value={slide.title} onChange={e => patch({ title: e.target.value })}/></label>
        <label>{w.purpose}<input required maxLength={300} value={slide.purpose} onChange={e => patch({ purpose: e.target.value })}/></label>
        <label>{w.bullets}<textarea aria-label={w.bullets} rows={7} value={slide.bullets.join('\n')} onChange={e => patch({ bullets: e.target.value.split('\n') })}/></label><p className={valid ? 'form-help' : 'field-error'}>{w.textLimits}</p>
        <label>{w.notes}<textarea aria-label={w.notes} rows={5} maxLength={2000} value={slide.notes} onChange={e => patch({ notes: e.target.value })}/></label>
        <details><summary>{w.imagePrompt}</summary><label><span className="sr-label">{w.imagePrompt}</span><textarea rows={4} maxLength={2000} value={slide.image_prompt} onChange={e => patch({ image_prompt: e.target.value })}/></label></details>
        <div className="text-rewrite"><label>{w.instruction}<textarea rows={2} maxLength={2000} value={instruction} onChange={e => setInstruction(e.target.value)}/></label><p className="form-help">{w.rewriteHelp}</p>
          <button type="button" className="button secondary" disabled={!valid || instruction.trim().length < 3} onClick={() => act(async signal => setProposal(await api(`/projects/${project.id}/storyboard/rewrite`, 'POST', { revision: project.revision, outline, position: index + 1, instruction }, { signal })))}>{w.rewrite}</button></div>
      </fieldset></div></div>
    <div className="workflow-actions">{pending && <button className="text-button" onClick={() => controller.current?.abort()}>{w.cancel}</button>}<button className="button secondary" disabled={locked || !dirty || !valid} onClick={() => save()}>{w.save}</button><button className="button primary" disabled={locked || !valid} onClick={() => save(true)}>{w.next}</button></div>
    <Modal open={!!proposal} onOpenChange={open => { if (!open) setProposal(null) }} title={w.proposal}>
      {proposal && <><p>{proposal.mock ? 'MOCK · ' : ''}{proposal.slide.title}</p><ul>{proposal.slide.bullets.map((b, i) => <li key={i}>{b}</li>)}</ul><p>{proposal.slide.notes}</p>{proposal.source_mode === 'semantic_summary' && <p>{w.compressed}</p>}
      <div className="confirm-actions"><button className="button secondary" onClick={() => setProposal(null)}>{w.discard}</button><button className="button primary" onClick={() => { patch(proposal.slide); setRewrites({ ...rewrites, [index + 1]: proposal.provider }); setProposal(null) }}>{w.apply}</button></div></>}
    </Modal>
  </section>
}
