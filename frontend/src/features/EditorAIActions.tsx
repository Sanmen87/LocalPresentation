import { useEffect, useRef, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { BookmarkPlus, Loader2, Sparkles } from 'lucide-react'
import { api } from '../api'
import { Modal } from '../components/Modal'
import { SlideCanvas } from '../components/SlideCanvas'
import { categoryKeys } from './templateCategories'
import type { TemplateCategory } from '../types'
import { useText } from '../i18n'
import { useStudio } from '../store'
import type { DesignTemplate, Presentation, Slide } from '../types'

interface Props {
  projectId: string; revision: number; deck: Presentation; slide: Slide; elementId: string; disabled: boolean;
  onApply: (slide: Slide, elementId: string | null) => void; onError: (message: string) => void; onPending: (busy: boolean) => void;
}
interface Variant { slide: Slide; element_id: string | null; mock: boolean; provider: string; tool_trace?: {tool:string;error:boolean;summary:string}[] }

export function EditorAIActions({ projectId, revision, deck, slide, elementId, disabled, onApply, onError, onPending }: Props) {
  return deck.canvas?null:<LegacyEditorAIActions projectId={projectId} revision={revision} deck={deck} slide={slide} elementId={elementId} disabled={disabled} onApply={onApply} onError={onError} onPending={onPending}/>
}

function LegacyEditorAIActions({ projectId, revision, deck, slide, elementId, disabled, onApply, onError, onPending }: Props) {
  const t = useText(); const client = useQueryClient()
  const ru=useStudio(s=>s.language)==='ru';const [useTools,setUseTools]=useState(true)
  const toolLabels:Record<string,string>=ru?{get_slide:'Чтение слайда',add_image_block:'Добавление фотоблока',set_layout:'Перекомпоновка',set_photo_frame:'Оформление фото',render_preview:'Проверка превью',finish_proposal:'Подготовка предложения'}:{get_slide:'Read slide',add_image_block:'Add image slot',set_layout:'Recompose',set_photo_frame:'Frame photo',render_preview:'Inspect preview',finish_proposal:'Prepare proposal'}
  const [mode, setMode] = useState<'slide' | 'block' | null>(null)
  const [instruction, setInstruction] = useState('')
  const [variant, setVariant] = useState<Variant | null>(null)
  const [savingStyle, setSavingStyle] = useState(false)
  const [name, setName] = useState(''); const [description, setDescription] = useState('')
  const [category, setCategory] = useState<TemplateCategory>('personal')
  const [contentId, setContentId] = useState(slide.id)
  const [savedNotice, setSavedNotice] = useState(false)
  const request = useRef<{ id: number; controller: AbortController | null; baseline: string; revision: number }>({ id: 0, controller: null, baseline: '', revision })
  const regenerate = useMutation({
    mutationFn: ({ requestId, signal }: { requestId: number; signal: AbortSignal }) => api<Variant>(`/projects/${projectId}/regenerate`, 'POST', {
      revision, presentation: deck, slide_id: slide.id, element_id: mode === 'block' ? elementId : null, instruction,method:mode==='slide'&&useTools?'tools':'rewrite',
    }, { signal }).then(result => ({ result, requestId })),
    onSuccess: ({ result, requestId }) => { if (request.current.id === requestId) setVariant(result) },
    onError: error => { if (error.name !== 'AbortError' && !request.current.controller?.signal.aborted) onError(error.message) },
  })
  const save = useMutation({ mutationFn: () => api<DesignTemplate>(`/projects/${projectId}/templates`, 'POST', {
    revision, presentation: deck, name, description, category, content_slide_id: contentId,
  }), onSuccess: () => { setSavingStyle(false); setSavedNotice(true); client.invalidateQueries({ queryKey: ['templates'] }) }, onError: error => onError(error.message) })
  useEffect(() => { onPending(!!mode || savingStyle || save.isPending); return () => onPending(false) }, [mode, savingStyle, save.isPending, onPending])
  useEffect(() => () => { request.current.id++; request.current.controller?.abort() }, [])
  function close() {
    request.current.id++; request.current.controller?.abort(); regenerate.reset(); setMode(null); setVariant(null)
  }
  function generate() {
    request.current.controller?.abort()
    const controller = new AbortController(); const requestId = ++request.current.id
    request.current = { id: requestId, controller, baseline: JSON.stringify(deck), revision }
    setVariant(null); regenerate.mutate({ requestId, signal: controller.signal })
  }
  function apply() {
    if (!variant) return
    if (revision !== request.current.revision || JSON.stringify(deck) !== request.current.baseline) { setVariant(null); return onError(t.aiStale) }
    onApply(variant.slide, variant.element_id); close()
  }
  const selected = slide.elements.find(el => el.id === elementId)
  return <>
    <div className="ai-actions"><div><button className="button secondary small" disabled={disabled} onClick={() => { setInstruction(''); setVariant(null); setMode('slide') }}><Sparkles size={15}/>{t.regenerateSlide}</button><button className="button secondary small" disabled={disabled} onClick={() => { setInstruction(''); setVariant(null); setMode('block') }}><Sparkles size={15}/>{t.regenerateBlock}</button></div><button className="text-button" disabled={disabled} onClick={() => { setName(deck.generation.design_name || deck.generation.template_name || t.templateStyleDefault); setDescription(''); setContentId(slide.id === deck.slides[0].id || slide.id === deck.slides.at(-1)?.id ? deck.slides[Math.min(1, deck.slides.length - 1)].id : slide.id); setSavingStyle(true); setSavedNotice(false) }}><BookmarkPlus size={16}/>{t.saveStyle}</button></div>
    {savedNotice && <p className="form-help" role="status">{t.templateSaved}</p>}
    <Modal open={!!mode} onOpenChange={open => { if (!open) close() }} title={mode === 'block' ? t.regenerateBlock : t.regenerateSlide} description={mode === 'block' ? t.aiScopeBlock : t.aiScopeSlide} className="regenerate-modal">
      {mode === 'block' && selected?.kind === 'image' && <p className="form-help">{t.aiImageScope}</p>}
      {mode==='slide'&&<label>{ru?'Режим редактирования':'Editing mode'}<select disabled={regenerate.isPending} value={useTools?'tools':'rewrite'} onChange={e=>{setUseTools(e.target.value==='tools');setVariant(null)}}><option value="tools">{ru?'Компоновка и изображения — сохранить текст':'Layout and images — preserve text'}</option><option value="rewrite">{ru?'Переписать содержание слайда':'Rewrite slide content'}</option></select></label>}
      <label>{t.aiInstruction}<textarea autoFocus rows={3} minLength={3} maxLength={2000} value={instruction} disabled={regenerate.isPending} placeholder={t.aiInstructionPlaceholder} onChange={event => setInstruction(event.target.value)}/></label>
      <div className="ai-preview-grid"><section><h3>{t.currentVersion}</h3><SlideCanvas canvas={deck} slide={slide} theme={deck.theme} projectId={projectId}/></section>{variant && <section><h3>{t.proposedVersion}{variant.mock && <span className="mock-inline">MOCK</span>}</h3><SlideCanvas canvas={deck} slide={variant.slide} theme={deck.theme} projectId={projectId}/></section>}</div>
      {variant && <p className="form-help">{t.aiApplyHelp}</p>}
      {!!variant?.tool_trace?.length&&<details><summary>{ru?'Шаги редактирования':'Editing steps'}</summary><ol>{variant.tool_trace.map((step,i)=><li key={i}>{toolLabels[step.tool]||step.tool}{step.error?ru?' — исправление аргументов':' — argument correction':''}</li>)}</ol></details>}
      <div className="confirm-actions"><button className="button secondary" onClick={close}>{variant ? t.discardVariant : t.cancel}</button><button className="button secondary" disabled={instruction.trim().length < 3 || regenerate.isPending} onClick={generate}>{regenerate.isPending ? <Loader2 className="spin" size={16}/> : <Sparkles size={16}/>} {regenerate.isPending ? t.aiGenerating : t.aiGenerate}</button>{variant && <button className="button primary" onClick={apply}>{t.applyVariant}</button>}</div>
    </Modal>
    <Modal open={savingStyle} onOpenChange={open => { if (!save.isPending) setSavingStyle(open) }} title={t.saveStyle} description={t.templateSaveHelp}>
      <form className="brief-form" onSubmit={event => { event.preventDefault(); save.mutate() }}><label>{t.templateName}<input required maxLength={120} value={name} onChange={event => setName(event.target.value)}/></label><label>{t.templateDescription}<textarea rows={2} maxLength={1000} value={description} onChange={event => setDescription(event.target.value)}/></label><label>{t.templateCategory}<select value={category} onChange={event => setCategory(event.target.value as TemplateCategory)}>{(Object.keys(categoryKeys) as TemplateCategory[]).map(key => <option key={key} value={key}>{t[categoryKeys[key]]}</option>)}</select></label><label>{t.templateContentSlide}<select value={contentId} onChange={event => setContentId(event.target.value)}>{deck.slides.map((item, index) => <option key={item.id} value={item.id}>{index + 1}. {item.title}</option>)}</select></label><button className="button primary" disabled={save.isPending || !name.trim()}>{save.isPending ? <Loader2 className="spin" size={16}/> : <BookmarkPlus size={16}/>} {t.save}</button></form>
    </Modal>
  </>
}
