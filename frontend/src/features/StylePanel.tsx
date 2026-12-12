import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../api'
import { Modal } from '../components/Modal'
import { SlideCanvas } from '../components/SlideCanvas'
import { DesignPicker } from './DesignStep'
import { useWorkflowText } from './workflowText'
import type { DesignSelection, DesignTemplate, Presentation } from '../types'

export function StylePanel({ projectId, revision, value, disabled, index, onApply, onError, onPending }: {
  projectId: string; revision: number; value: Presentation; disabled: boolean; index: number;
  onApply: (value: Presentation) => void; onError: (error: string) => void; onPending: (pending: boolean) => void
}) {
  const w = useWorkflowText(); const [selection, setSelection] = useState<DesignSelection>({ style: 'template', include_images: true })
  const [proposal, setProposal] = useState<Presentation | null>(null); const [pending, setPending] = useState(false)
  const templates = useQuery({ queryKey: ['templates'], queryFn: () => api<DesignTemplate[]>('/templates') })
  return <div><h2>{w.style}</h2><p className="inspector-hint">{w.restyleHelp}</p>
    <DesignPicker value={selection} onChange={setSelection} disabled={disabled || pending} templates={templates.data || []} onError={onError} templateOnly/>
    <button className="button primary" disabled={disabled || pending || !selection.template_id} onClick={async () => {
      setPending(true); onPending(true)
      try { setProposal(await api<Presentation>(`/projects/${projectId}/style-preview`, 'POST', { revision, presentation: value, design: selection })) }
      catch (error) { onError((error as Error).message) } finally { setPending(false); onPending(false) }
    }}>{w.restyle}</button>
    <Modal open={!!proposal} onOpenChange={open => { if (!open) setProposal(null) }} title={w.restyle} className="style-preview-modal">
      {proposal && <><div className="style-comparison"><div><h3>{w.before}</h3><SlideCanvas canvas={value} slide={value.slides[index]} theme={value.theme}/></div><div><h3>{w.after}</h3><SlideCanvas canvas={proposal} slide={proposal.slides[index]} theme={proposal.theme}/></div></div><p>{w.restyleHelp}</p><div className="confirm-actions"><button className="button secondary" onClick={() => setProposal(null)}>{w.discard}</button><button className="button primary" disabled={disabled} onClick={() => { onApply(proposal); setProposal(null) }}>{w.apply}</button></div></>}
    </Modal>
  </div>
}
