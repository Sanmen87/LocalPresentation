import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ImagePlus, Loader2 } from 'lucide-react'
import { api } from '../api'
import { Modal } from '../components/Modal'
import { SlideCanvas } from '../components/SlideCanvas'
import { AssetImage } from '../components/AssetImage'
import { canApplyImage, imageBaseline, imageVariants } from './imageChoices'
import { SavedImagePicker, imageTarget } from './SavedImagePicker'
import { useImageText } from './imageText'
import { useStudio } from '../store'
import type { Element, ImageStatus, ImageTask, Presentation, Slide, ImageProviders, ImageAsset, AssetPurpose } from '../types'

const active = (task: ImageTask) => task.status === 'queued' || task.status === 'running'
const sizes = ['768x448', '1024x576', '768x768', '1024x1024', '1216x832', '832x1216']
type Props = { projectId: string; revision: number; deck: Presentation; slide: Slide; element: Element; disabled: boolean; onPending: (busy: boolean) => void; onError: (message: string) => void; onApply: (patch: Partial<Element>) => void; onFocus: (slideId: string, elementId: string) => void }

export function ImageGenerationPanel({ projectId, revision, deck, slide, element, disabled, onPending, onError, onApply, onFocus }: Props) {
  const t = useImageText(); const client = useQueryClient()
  const ru=useStudio(s=>s.language)==='ru';const [paletteMode,setPaletteMode]=useState('template')
  const [open, setOpen] = useState(false); const [prompt, setPrompt] = useState(''); const [negative, setNegative] = useState('text, watermark, logo, low quality')
  const [libraryOpen, setLibraryOpen] = useState(false); const [libraryTarget, setLibraryTarget] = useState('')
  const [checkpoint, setCheckpoint] = useState(''); const [family, setFamily] = useState('sdxl'); const [mode, setMode] = useState('txt2img')
  const [size, setSize] = useState('1024x576'); const [profile, setProfile] = useState('balanced'); const [steps, setSteps] = useState(20); const [cfg, setCfg] = useState(6); const [seed, setSeed] = useState(''); const [denoise, setDenoise] = useState(.7)
  const [providerId,setProviderId]=useState('sdxl');const qwen=providerId==='qwen-image21-turbo'
  const [research,setResearch]=useState(false);const [purpose,setPurpose]=useState<AssetPurpose>('illustration')
  const catalog=useQuery({queryKey:['image-providers'],queryFn:()=>api<ImageProviders>('/image-providers'),enabled:open,staleTime:5000,retry:false})
  const providerChosen=useRef(false)
  useEffect(()=>{
    const id=catalog.data?.default
    if(!providerChosen.current&&id&&catalog.data?.providers?.some(p=>p.id===id&&p.enabled)){
      setProviderId(id);setSize(id==='sdxl'?'1024x576':'768x768');setMode('txt2img')
    }
  },[catalog.data?.default])
  const sources=useQuery({queryKey:['image-library',projectId],queryFn:()=>api<ImageAsset[]>(`/projects/${projectId}/assets/images`),enabled:open&&qwen&&mode==='reference_edit'})
  const [selected, setSelected] = useState<string | null>(null)
  const [variantCount, setVariantCount] = useState(4)
  const [selectedVariant, setSelectedVariant] = useState(0)
  const [configOpen, setConfigOpen] = useState(true)
  const baseline = useRef<{ id: string; element: string; revision: number } | null>(null)
  const jobs = useQuery({ queryKey: ['image-tasks', projectId], queryFn: () => api<ImageTask[]>(`/projects/${projectId}/image-tasks`), refetchInterval: query => query.state.data?.some(active) ? 1000 : 5000 })
  const status = useQuery({ queryKey: ['image-status'], queryFn: () => api<ImageStatus>('/images/status'), enabled: open, staleTime: 5000, retry: false })
  const busy = jobs.data?.some(active) || false
  const key = `${slide.id}:${element.id}`
  useEffect(() => { setPrompt(element.image_prompt || ''); setMode('txt2img') }, [key, element.image_prompt])
  useEffect(() => { setPurpose(element.image_media?.purpose || 'illustration') }, [key, element.asset_id, element.image_media?.purpose])
  useEffect(() => { if (!checkpoint && status.data?.checkpoints?.length) setCheckpoint(status.data.checkpoints[0]) }, [checkpoint, status.data])
  useEffect(() => { onPending(open || libraryOpen || busy); return () => onPending(false) }, [open, libraryOpen, busy, onPending])
  const task = jobs.data?.find(item => item.id === selected) || jobs.data?.find(active)
  useEffect(() => {
    if (!open || selected) return
    const previous = jobs.data?.find(row => row.id === element.image_generation?.job_id) || jobs.data?.find(row => row.result?.element_id === element.id)
    if (previous) { setSelected(previous.id); setSelectedVariant(Math.max(0, imageVariants(previous).findIndex(item => item.asset.id === element.asset_id))); if (previous.result) setConfigOpen(false) }
  }, [open, selected, jobs.data, element.id, element.asset_id, element.image_generation?.job_id])
  const variants = imageVariants(task)
  const variant = variants[Math.min(selectedVariant, variants.length - 1)]
  const result = task?.result && variant ? { ...task.result, asset: variant.asset, patch: variant.patch } : task?.result
  const candidate = result && result.slide_id === slide.id ? { ...slide, elements: slide.elements.map(el => el.id === result.element_id ? { ...el, ...result.patch } : el) } : null
  const start = useMutation({ mutationFn: () => {
    const reference=sources.data?.find(a=>a.id===element.asset_id)
    const [width, height] = qwen&&mode==='reference_edit'&&reference ? [reference.width,reference.height] : size.split('x').map(Number)
    return api<ImageTask>(`/projects/${projectId}/image-tasks`, 'POST', { revision, presentation:deck,slide_id: slide.id, element, parameters: qwen ? {provider_id:providerId,mode,prompt:prompt.trim(),width,height,seed:seed.trim()?Number(seed):null,variant_count:variantCount,source_asset_id:mode==='reference_edit'?element.asset_id:null,palette_mode:paletteMode,research_acknowledged:research,usage_mode:'research',visual_assignment:{purpose,background:purpose==='illustration'?'scene':'transparent'}} : { prompt_policy:'v1',palette_mode:paletteMode,checkpoint, family, mode, prompt: prompt.trim(), negative_prompt: negative, width, height, profile, steps, cfg, seed: seed.trim() ? Number(seed) : null, denoise, variant_count: variantCount, source_asset_id: mode === 'img2img' ? element.asset_id : null } })
  }, onSuccess: row => { baseline.current = { id: row.id, element: imageBaseline(element), revision }; setSelected(row.id); setSelectedVariant(0); setConfigOpen(false); client.invalidateQueries({ queryKey: ['image-tasks', projectId] }) }, onError: error => onError(error.message) })
  const control = useMutation({ mutationFn: ({ id, action }: { id: string; action: string }) => api<ImageTask>(`/projects/${projectId}/image-tasks/${id}/${action}`, 'POST'), onSuccess: row => { setSelected(row.id); client.invalidateQueries({ queryKey: ['image-tasks', projectId] }) }, onError: error => onError(error.message) })
  function apply() {
    if (!result || !task || !canApplyImage(task, element, slide.id, revision, baseline.current)) return onError(t.stale)
    onApply(result.patch); setOpen(false)
  }
  function show() {
    const previous = jobs.data?.find(row => row.id === element.image_generation?.job_id) || jobs.data?.find(row => row.result?.element_id === element.id)
    setSelected(previous?.id || null)
    setSelectedVariant(Math.max(0, imageVariants(previous).findIndex(item => item.asset.id === element.asset_id)))
    setConfigOpen(!previous?.result)
    setOpen(true)
  }
  const limit = profile === 'conservative' ? 524288 : profile === 'balanced' ? 1048576 : 1572864
  const validSize = (value: string) => value.split('x').map(Number).reduce((a, b) => a * b, 1) <= limit
  const descriptor=catalog.data?.providers?.find(p=>p.id===providerId)
  const caps = qwen?descriptor?.status:status.data
  const reference=sources.data?.find(a=>a.id===element.asset_id)
  const validReference=!!reference&&reference.width%32===0&&reference.height%32===0&&reference.width*reference.height<=1048576&&Math.max(reference.width,reference.height)<=1536&&Math.min(reference.width,reference.height)>=256
  const canStart = element.kind === 'image' && !disabled && !busy && !start.isPending && !!caps?.connected && (qwen?descriptor?.enabled&&research&&(mode!=='reference_edit'||validReference):caps.checkpoints?.includes(checkpoint)) && !!caps.workflows?.length && prompt.trim().length >= 3 && (qwen?(mode==='reference_edit'?validReference:size.split('x').map(Number).reduce((a,b)=>a*b,1)<=1048576):validSize(size)) && (!seed.trim() || Number.isSafeInteger(Number(seed)) && Number(seed) >= 0)
  return <>
    <div className="image-generation-actions">
      {element.kind === 'image' && <button className="button secondary small" disabled={disabled || busy} onClick={() => { setLibraryTarget(imageTarget(revision, slide, element)); setLibraryOpen(true) }}>{ru ? 'Выбрать готовое изображение' : 'Choose saved image'}</button>}
      <button className="button secondary small" disabled={disabled} onClick={show}><ImagePlus size={15}/>{element.kind === 'image' ? t.generate : t.jobs}{busy && <Loader2 className="spin" size={14}/>}</button>
    </div>
    {element.image_generation && element.image_generation.prompt !== element.image_prompt && <p className="form-help image-prompt-notice" role="status">{t.promptChanged}</p>}
    {element.kind === 'image' && <SavedImagePicker open={libraryOpen} onOpenChange={setLibraryOpen} projectId={projectId} revision={revision} deck={deck} slide={slide} element={element} expected={libraryTarget} disabled={disabled || busy} onApply={onApply}/>}
    <Modal open={open} onOpenChange={setOpen} title={t.title} description={t.help} className="image-generation-modal">
      {element.kind === 'image' && <button className="button secondary small" disabled={disabled || busy} onClick={() => { setLibraryTarget(imageTarget(revision, slide, element)); setOpen(false); setLibraryOpen(true) }}>{ru ? 'Выбрать готовое изображение' : 'Choose saved image'}</button>}
      {status.isPending ? <p role="status">{t.loading}</p> : <div className="image-connection"><strong>{caps?.mock ? t.mock : 'ComfyUI'}</strong><button className="text-button" disabled={status.isFetching} onClick={() => { catalog.refetch();api<ImageStatus>('/images/status?refresh=true').then(value => client.setQueryData(['image-status'], value)).catch(error => onError(error.message)) }}>{t.refresh}</button>{caps?.error && <p role="alert">{caps.error}</p>}{status.error && <p role="alert">{status.error.message}</p>}{caps?.gpu?.devices?.map((device, i) => <small key={i}>{device.name} · {(device.vram_free / 1024**3).toFixed(1)} / {(device.vram_total / 1024**3).toFixed(1)} GiB</small>)}{caps?.connected && !caps.checkpoints?.length && <p role="status">{t.noModels}</p>}</div>}
      {element.kind === 'image' && <details className="image-generation-config" open={configOpen} onToggle={event => setConfigOpen(event.currentTarget.open)}><summary>{t.generationSettings}</summary><fieldset className="image-generation-form" disabled={busy || start.isPending || control.isPending || disabled}>
        <label>{t.prompt}<textarea rows={3} minLength={3} maxLength={2000} value={prompt} onChange={event => setPrompt(event.target.value)}/></label>
        <label>{ru?'Генератор изображений':'Image provider'}<select value={providerId} onChange={e=>{providerChosen.current=true;setProviderId(e.target.value);setMode('txt2img');setSize(e.target.value==='sdxl'?'1024x576':'768x768')}}><option value="sdxl">SDXL / SD 1.5</option>{catalog.data?.providers?.filter(p=>p.id!=='sdxl').map(p=><option key={p.id} value={p.id} disabled={!p.enabled}>{p.label}{p.experimental?' · Experimental':''}</option>)}</select></label>
        {catalog.error&&<p role="alert">{catalog.error.message}</p>}
        {qwen ? <><p className="form-help">8 steps · CFG 1 · Euler · Turbo sigmas · CPU VAE</p><p><a href={descriptor?.license.url} target="_blank" rel="noreferrer">Qwen Research License</a> — {ru?'Исследование и оценка. Для коммерческого использования нужна отдельная лицензия.':'Research/evaluation. A separate commercial license is required.'}</p><label className="checkbox-label"><input type="checkbox" checked={research} onChange={e=>setResearch(e.target.checked)}/>{ru?'Использую экспериментальный Qwen для некоммерческого исследования':'Use experimental Qwen for non-commercial research'}</label><label>{ru?'Назначение изображения':'Asset purpose'}<select value={purpose} onChange={e=>setPurpose(e.target.value as AssetPurpose)}>{(['illustration','transparent_cutout','floating_object','hero_object','isolated_concept','foreground_decoration'] as const).map((p,i)=><option key={p} value={p}>{ru?['Иллюстрация со сценой','Объект без фона','Парящий объект','Крупный акцентный объект','Изолированная концепция','Элемент переднего плана'][i]:p.replaceAll('_',' ')}</option>)}</select></label></> : <><div className="property-row"><label>{t.checkpoint}<select value={checkpoint} onChange={event => setCheckpoint(event.target.value)}><option value="">—</option>{caps?.checkpoints?.map(name => <option key={name}>{name}</option>)}</select></label><label>{t.family}<select value={family} onChange={event => setFamily(event.target.value)}><option value="sdxl">SDXL</option><option value="sd15">SD 1.5</option></select></label></div><p className="form-help">{t.familyHelp}</p></>}
        <label>{t.variantCount}<select value={variantCount} onChange={event => setVariantCount(Number(event.target.value))}>{[1,2,3,4].map(count => <option value={count} key={count}>{count}</option>)}</select></label>
        <div className="property-row"><label>{t.mode}<select value={mode} onChange={event => setMode(event.target.value)}><option value="txt2img">{t.txt2img}</option><option value={qwen?"reference_edit":"img2img"} disabled={!element.asset_id}>{qwen?(ru?"Редактирование по референсу":"Reference editing"):t.img2img}</option></select></label><label>{t.size}<select disabled={qwen&&mode==='reference_edit'} value={size} onChange={event => setSize(event.target.value)}>{(qwen?['768x768','1024x1024','768x1024','1024x768']:sizes).map(value => <option key={value} disabled={!qwen&&!validSize(value)} value={value}>{value.replace('x', ' × ')}</option>)}</select></label></div>
        {qwen&&mode==='reference_edit'&&<p className="form-help">{reference?`${reference.width} × ${reference.height}`:(ru?'Загрузка размера референса…':'Loading reference size…')}{reference&&!validReference&&(ru?' — вне проверенного лимита Qwen (до 1 Мп, стороны 256–1536 кратные 32).':' — outside the proven Qwen size budget.')}</p>}
        {!qwen&&<label>{t.profile}<select value={profile} onChange={event => { const next = event.target.value; setProfile(next); if (next === 'conservative') setSize('768x448') }}><option value="conservative">{t.conservative}</option><option value="balanced">{t.balanced}</option><option value="quality">{t.quality}</option></select></label>}
        {mode === 'img2img' && <label>{t.strength} · {denoise}<input type="range" min={.1} max={1} step={.05} value={denoise} onChange={event => setDenoise(Number(event.target.value))}/></label>}
        <details><summary>{t.advanced}</summary>{!qwen&&<><label>{t.negative}<textarea rows={2} maxLength={1500} value={negative} onChange={event => setNegative(event.target.value)}/></label><div className="property-row"><label>{t.steps}<input type="number" min={1} max={60} value={steps} onChange={event => setSteps(Number(event.target.value))}/></label><label>CFG<input type="number" min={1} max={20} step={.5} value={cfg} onChange={event => setCfg(Number(event.target.value))}/></label></div></>}<label>{t.seed}<input type="number" min={0} max={9007199254740991} value={seed} onChange={event => setSeed(event.target.value)}/></label></details>
        <label>{ru?'Цвет и настроение изображения':'Image colors and mood'}<select value={paletteMode} onChange={e=>setPaletteMode(e.target.value)}><option value="template">{ru?'Согласовать с шаблоном':'Match presentation style'}</option><option value="natural">{ru?'Только мой промпт':'Use my prompt only'}</option></select></label>
        {paletteMode==='template'&&<p className="form-help">{ru?'Окружение, свет и акценты подбираются к палитре слайда; естественные цвета предметов сохраняются.':'Surroundings, lighting and accents follow the slide palette; natural subject colors are retained.'} {slide.background||deck.theme.background} · {deck.theme.accent}</p>}
        <button className="button primary" disabled={!canStart} onClick={() => start.mutate()}>{start.isPending ? <Loader2 className="spin" size={16}/> : <ImagePlus size={16}/>} {t.generate}</button>
      </fieldset></details>}
      {task && <section className="image-task-progress" aria-label={t.jobs}><strong>{t[task.status]}</strong><span>{t[task.stage as keyof typeof t] || task.stage} · {task.progress}%</span><progress value={task.progress} max={100}/>{!!task.requested_variants && <span>{t.variants}: {task.completed_variants || 0} / {task.requested_variants}</span>}{task.error && <p role="alert">{task.error}</p>}{(active(task) || task.remote_unconfirmed) && <button className="button secondary small" disabled={control.isPending} onClick={() => control.mutate({ id: task.id, action: 'cancel' })}>{t.cancel}</button>}{['failed', 'interrupted', 'cancelled'].includes(task.status) && <button className="button secondary small" disabled={busy || control.isPending || disabled || task.project_revision !== revision} onClick={() => control.mutate({ id: task.id, action: 'resume' })}>{t.resume}</button>}</section>}
      {variants.length > 1 && <section className="image-choices"><h3>{t.variants}</h3><p className="form-help">{t.variantsHelp}</p><div className="image-variant-grid" aria-label={t.variants}>{variants.map((item, index) => <button type="button" className={`image-variant ${index === selectedVariant ? 'selected' : ''}`} key={item.asset.id} aria-label={`${t.variant} ${item.index}`} aria-pressed={index === selectedVariant} onClick={() => setSelectedVariant(index)}><span className="image-variant-thumbnail"><AssetImage projectId={projectId} element={{ ...task!.result!.baseline_element, asset_id: item.asset.id, object_fit: 'contain', alt: `${t.variant} ${item.index}` }}/></span><strong>{t.variant} {item.index}{element.asset_id === item.asset.id && <em>{t.applied}</em>}</strong><small>{item.asset.width} × {item.asset.height} · seed {item.patch.image_generation?.seed}</small></button>)}</div></section>}
      {result && <section>{result.mock && <p className="mock-inline">{t.mock}</p>}{variants.length > 1 && <div className="image-selected-preview" data-selected-variant={variant?.index}><AssetImage projectId={projectId} element={{ ...result.baseline_element, ...result.patch, object_fit: 'contain', alt: `${t.variant} ${variant?.index}` }}/></div>}<details className="image-slide-preview" open={variants.length <= 1}><summary>{t.slidePreview}</summary><div className="ai-preview-grid"><section><h3>{t.current}</h3><SlideCanvas canvas={deck} slide={slide} theme={deck.theme} projectId={projectId}/></section>{candidate && <section><h3>{t.preview}</h3><SlideCanvas canvas={deck} slide={candidate} theme={deck.theme} projectId={projectId}/></section>}</div></details><p className="form-help">{result.patch.image_generation&&('model_id' in result.patch.image_generation?result.patch.image_generation.model_id:result.patch.image_generation.checkpoint)} · {result.patch.image_generation?.width} × {result.patch.image_generation?.height} · seed {result.patch.image_generation?.seed}</p>{result.slide_id === slide.id && result.element_id === element.id ? <button className="button primary" disabled={!task || !canApplyImage(task, element, slide.id, revision, baseline.current) || disabled || busy} onClick={apply}>{t.apply}</button> : <button className="button secondary" disabled={busy || disabled} onClick={() => onFocus(result.slide_id, result.element_id)}>{t.focus}</button>}</section>}
      <details className="image-task-history" open={!element || element.kind !== 'image'}><summary>{t.history} · {jobs.data?.length || 0}</summary>{jobs.error && <p role="alert">{jobs.error.message}</p>}{!jobs.data?.length && <p>{t.noJobs}</p>}{jobs.data?.map(item => <article key={item.id}><span>{t[item.status]} · {new Date(item.created_at).toLocaleTimeString()} {item.provider === 'mock' && '· MOCK'}</span><button className="text-button" onClick={() => { setSelected(item.id); setSelectedVariant(0) }}>{t.view}</button></article>)}</details>
      {result?.patch.image_generation?.effective_prompt&&<details><summary>{ru?'Фактический промпт генератора':'Effective generator prompt'}</summary><textarea readOnly rows={5} value={result.patch.image_generation.effective_prompt}/></details>}
      <p className="form-help">{t.shared}</p><div className="confirm-actions"><button className="button secondary" onClick={() => setOpen(false)}>{t.close}</button></div>
    </Modal>
  </>
}
