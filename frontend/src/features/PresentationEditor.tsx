import { useStudio } from '../store'
import iconCatalog from '../iconCatalog.json'
import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import * as Tabs from '@radix-ui/react-tabs'
import { Check, ChevronLeft, ChevronRight, Download, FileText, ImagePlus, Loader2, Maximize2, Redo2, Trash2, Type, Undo2 } from 'lucide-react'
import { api, uploadFont, uploadImage } from '../api'
import { mediaPatch } from './imageMedia'
import { ImageMediaControls } from './ImageMediaControls'
import { blockCost, blockKinds, createBlock } from './blocks'
import type { BlockKind } from './blocks'
import { textFont, useProjectFonts } from './fonts'
import { FontPicker } from '../components/FontPicker'
import { SlideCanvas } from '../components/SlideCanvas'
import { BackgroundEditor } from '../components/BackgroundEditor'
import { effectiveStyle } from './backgrounds'
import { EditorAIActions } from './EditorAIActions'
import { BlockEffectsPanel } from './BlockEffectsPanel'
import { ImageGenerationPanel } from './ImageGenerationPanel'
import { StylePanel } from './StylePanel'
import { useWorkflowText } from './workflowText'
import { LayerControls } from './LayerControls'
import { moveLayer, orderedElements } from './layers'
import { TextStyleControls } from './TextStyleControls'
import { protectEdit, userProtection } from './objectProtection'
import { ObjectProtectionControls } from './ObjectProtectionControls'
import { fontManifest, physicalWeight, withFont, typographySettings } from './typography'
import { removeConnected } from './connectors'
import type { LayerAction } from './layers'
import { useText } from '../i18n'
import type { Element, FontAsset, FontFamily, Presentation } from '../types'
import { canvasGeometry } from './canvas'

interface Props {
  projectId: string; revision: number; value: Presentation; busy: boolean; saving: boolean; dirty: boolean;
  onChange: (value: Presentation) => void; onSave: () => void; onDiscard: () => void;
  onExport: (format: string) => void; exporting: string; pdfAvailable: boolean;
  onError: (message: string) => void; onUploading: (uploading: boolean) => void;
}
const clamp = (n: number, min: number, max: number) => Math.min(max, Math.max(min, n))

export function PresentationEditor(props: Props) {
  const { projectId, revision, value, busy, saving, dirty, onChange, onSave, onDiscard, onExport, exporting, pdfAvailable, onError, onUploading } = props
  const t = useText()
  const canvas = canvasGeometry(value)
  const ru=useStudio(s=>s.language)==='ru'
  const w = useWorkflowText()
  const client = useQueryClient()
  const [tab, setTab] = useState('properties')
  const [zoom,setZoom]=useState(1)
  const [backgroundScope, setBackgroundScope] = useState('theme')
  const [aiPending, setAiPending] = useState(false)
  const [imagePending, setImagePending] = useState(false)
  const [imageInstruction, setImageInstruction] = useState('')
  const [fontNotice,setFontNotice]=useState('')
  const fonts = useQuery({ queryKey: ['fonts', projectId], queryFn: () => api<FontAsset[]>(`/projects/${projectId}/assets/fonts`) })
  const fontLoading = useProjectFonts(projectId, value, onError)
  const fontInput = useRef<HTMLInputElement>(null)
  const [selected, setSelected] = useState(0)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [past, setPast] = useState<Presentation[]>([])
  const [future, setFuture] = useState<Presentation[]>([])
  const preview = useRef<HTMLDivElement>(null)
  const fileInput = useRef<HTMLInputElement>(null)
  const imageTarget = useRef<string | null>(null)
  const index = Math.min(selected, value.slides.length - 1)
  const slide = value.slides[index]
  const element = slide.elements.find(el => el.id === selectedId) || slide.elements.find(el => el.role === 'title' && el.kind === 'text') || slide.elements[0]
  useEffect(() => { setImageInstruction('') }, [projectId, element.id])
  useEffect(() => { setPast([]); setFuture([]) }, [revision, projectId])
  function record() { setPast(previous => [...previous.slice(-39), structuredClone(value)]); setFuture([]) }
  function commit(next: Presentation, remember = true) {
    if (JSON.stringify(next) === JSON.stringify(value)) return
    if (remember) record()
    onChange(next)
  }
  function patch(id: string, updates: Partial<Element>, remember = true) {
    const next = structuredClone(value); const target = next.slides[index].elements.find(el => el.id === id)
    if (!target) return
    const protection = protectEdit(target, updates)
    Object.assign(target, updates, { protection })
    if (updates.text!==undefined && target.text_style && !updates.text_style) target.text_style.spans=[]
    if (target.kind === 'text' && target.role === 'title' && target.text.trim()) next.slides[index].title = target.text
    commit(next, remember)
  }
  function remove(id: string) {
    if (slide.elements.length <= 1) return
    const next = structuredClone(value); next.slides[index].elements = removeConnected(next.slides[index].elements, id)
    setSelectedId(null); commit(next)
  }
  function undo() {
    const previous = past.at(-1); if (!previous) return
    setPast(past.slice(0, -1)); setFuture([structuredClone(value), ...future].slice(0, 40)); onChange(previous)
  }
  function redo() {
    const next = future[0]; if (!next) return
    setFuture(future.slice(1)); setPast([...past, structuredClone(value)].slice(-40)); onChange(next)
  }
  function freshElement(kind: Element['kind']): Element {
    return { id: crypto.randomUUID(), kind, protection: userProtection(), role: kind === 'text' ? 'body' : 'decoration', x: value.canvas ? canvas.content.x : 72, y: Math.min(280,canvas.height-130), width: Math.min(600,canvas.content.width), height: Math.min(120,canvas.content.height), z_index: 10,
      text: kind === 'text' ? t.newText : '', font_size: canvas.physical ? 15 : 28, color: value.theme.foreground, fill: value.theme.surface, weight: 400, radius: 0 }
  }
  function addText() {
    if (slide.elements.length >= 30) return onError(t.elementLimit)
    const next = structuredClone(value); const added = freshElement('text')
    next.slides[index].elements.push(added); setSelectedId(added.id); setTab('properties'); commit(next)
  }
  function addImageBlock() {
    if (slide.elements.length >= 30) return onError(t.elementLimit)
    const next = structuredClone(value)
    const added = { ...freshElement('image'), x: value.canvas ? canvas.content.x : 800, y: Math.min(280,canvas.height-200), width: Math.min(400,canvas.content.width), height: Math.min(300,canvas.height-Math.min(280,canvas.height-200)-canvas.margins.bottom), image_prompt: t.newImagePrompt, alt: slide.title }
    next.slides[index].elements.push(added); setSelectedId(added.id); setTab('properties'); commit(next)
  }
  const prompt = useMutation({
    mutationFn: ({ slideId, elementId }: { slideId: string; elementId: string }) => {
      const source = value.slides.find(item => item.id === slideId)!
      const image = source.elements.find(item => item.id === elementId)!
      return api<{ prompt: string; mock: boolean }>(`/projects/${projectId}/image-prompt`, 'POST', {
        revision, presentation: value, slide_id: source.id, slide_title: source.title, slide_text: source.elements.filter(item => item.kind === 'text').map(item => item.text).join('\n').slice(0, 2000), previous_prompt: image.image_prompt || '', instruction: imageInstruction,
      })
    },
    onSuccess: (result, target) => {
      const next = structuredClone(value); const targetSlide = next.slides.find(item => item.id === target.slideId)
      const image = targetSlide?.elements.find(item => item.id === target.elementId)
      if (image?.kind === 'image') { image.image_prompt = result.prompt; commit(next) }
    }, onError: error => onError(error.message),
  })
  const blockLabels = { heading: t.blockHeading, paragraph: t.paragraph, list: t.list, quote: t.quote, stat: t.stat, columns: t.columns, cards: t.cards, divider: t.divider, rectangle: t.rectangle }
  function addBlock(kind: BlockKind) {
    if (slide.elements.length + blockCost(kind) > 30) return onError(t.elementLimit)
    const added = createBlock(kind, value.theme, blockLabels, t.newText,value)
    for (const item of added) item.protection = userProtection()
    if(value.generation.typography_version==='2.0'){
      const faces=Object.values(fontManifest(value))
      for(const e of added)if(e.kind==='text'){
        const face=faces.find(f=>physicalWeight(f,e.weight)===e.weight)||faces[0]
        if(face){e.font_asset_id=face.id;e.font_family=null;e.weight=physicalWeight(face,e.weight);e.text_style={version:'2.0',role:e.weight>=600?'card_title':'body',dominant:false,spans:[]}}
      }
    }
    const next = structuredClone(value); next.slides[index].elements.push(...added)
    if (kind === 'rectangle' || kind === 'divider') next.slides[index].elements = moveLayer(next.slides[index].elements, added[0].id, 'under-text')
    setSelectedId((added.find(el => el.kind === 'text') || added[0]).id); setTab('properties'); commit(next)
  }
  function applyFont(id: string, wholeDeck = false, info?:FontAsset) {
    const asset=info||fonts.data?.find(f=>f.id===id)||fontManifest(value)[id]
    if(value.generation.typography_version==='2.0'&&asset){
      const next = withFont(value,asset,slide.id,element.id,wholeDeck)
      for (const item of next.slides) for (const target of item.elements) if (target.kind==='text' && (wholeDeck || item.id===slide.id && target.id===element.id)) target.protection=protectEdit(target,{font_asset_id:target.font_asset_id})
      commit(next);setTab('properties');return
    }
    if (wholeDeck) {
      const next = structuredClone(value); next.theme.font_asset_id = id
      for (const item of next.slides) for (const el of item.elements) if (el.kind === 'text') { el.font_asset_id = null; el.font_family = null; el.protection=protectEdit(el,{font_asset_id:null}) }
      commit(next)
    } else if (element.kind === 'text') { patch(element.id, { font_asset_id: id, font_family: null }); setTab('properties') }
  }
  const fontUpload = useMutation({ mutationFn: (file: File) => uploadFont(projectId, revision, file),
    onSuccess: asset => { client.setQueryData<FontAsset[]>(['fonts', projectId], previous => [...(previous || []), asset]); if (element.kind === 'text') applyFont(asset.id,false,asset) },
    onError: error => onError(error.message),
  })
  const resolveFont=useMutation({mutationFn:({family,weight}:{family:FontFamily;weight:Element['weight']})=>api<FontAsset>(`/projects/${projectId}/assets/fonts/resolve`,'POST',{revision,family,weight}),
    onSuccess:asset=>{client.invalidateQueries({queryKey:['fonts',projectId]});applyFont(asset.id,false,asset);setFontNotice(asset.substitution?`${asset.requested_family} → ${asset.face||asset.family}`:'')},onError:err=>onError(err.message)})
  function selectFont(chosen:string){
    if(chosen.startsWith('asset:')){applyFont(chosen.slice(6));return}
    if(value.generation.typography_version==='2.0'){
      if(!chosen&&value.theme.font_asset_id){applyFont(value.theme.font_asset_id);return}
      resolveFont.mutate({family:(chosen||value.theme.font) as FontFamily,weight:element.weight});return
    }
    patch(element.id,{font_asset_id:null,font_family:chosen as FontFamily||null})
  }
  function selectWeight(weight:Element['weight']){
    if(value.generation.typography_version==='2.0'){
      const meta=fontManifest(value)[element.font_asset_id||'']||fonts.data?.find(f=>f.id===element.font_asset_id)
      if(meta&&physicalWeight(meta,weight)!==weight){
        if(meta.requested_family){resolveFont.mutate({family:meta.requested_family,weight});return}
        onError('Requested weight is absent in this font. Select or upload the matching physical face.');return
      }
    }
    patch(element.id,{weight})
  }
  const upload = useMutation({
    mutationFn: async ({ file, targetId, slideId }: { file: File; targetId: string | null; slideId: string }) => ({ asset: await uploadImage(projectId, revision, file), targetId, slideId }),
    onSuccess: ({ asset, targetId, slideId }) => {
      const next = structuredClone(value); const targetIndex = next.slides.findIndex(item => item.id === slideId)
      if (targetIndex < 0) return
      const target = targetId ? next.slides[targetIndex].elements.find(el => el.id === targetId) : undefined
      let id: string
      if (target) { target.asset_id = asset.id; target.alt = asset.name; target.image_generation = null; target.ai = null; Object.assign(target,mediaPatch(asset,target)); target.protection=protectEdit(target,{asset_id:asset.id}); id = target.id }
      else {
        const added = { ...freshElement('image'), ...mediaPatch(asset), x: value.canvas ? canvas.content.x : 858, y: Math.min(300,canvas.height-200), width: Math.min(350,canvas.content.width), height: Math.round(clamp(Math.min(350,canvas.content.width) * asset.height / asset.width, 80, Math.min(300,canvas.height-Math.min(300,canvas.height-200)-canvas.margins.bottom))), asset_id: asset.id, alt: asset.name, object_fit: asset.alpha?.has_transparency ? 'contain' as const : 'cover' as const, focal_x: 50, focal_y: 50 }
        next.slides[targetIndex].elements.push(added); id = added.id
      }
      setSelected(targetIndex); setSelectedId(id); setTab('properties'); commit(next)
    }, onError: error => onError(error.message),
  })
  useEffect(() => { onUploading(upload.isPending || fontUpload.isPending || resolveFont.isPending || prompt.isPending || aiPending || imagePending); return () => onUploading(false) }, [upload.isPending, fontUpload.isPending, resolveFont.isPending, prompt.isPending, aiPending, imagePending, onUploading])
  const disabled = busy || saving || upload.isPending || fontUpload.isPending || fontLoading || resolveFont.isPending || prompt.isPending || aiPending || imagePending
  useEffect(() => {
    function key(event: globalThis.KeyboardEvent) {
      if (disabled || !(event.ctrlKey || event.metaKey) || (event.target instanceof HTMLElement && (event.target.closest('input,textarea,select') || event.target.isContentEditable))) return
      if (event.key.toLowerCase() === 'z') { event.preventDefault(); event.shiftKey ? redo() : undo() }
      if (event.key.toLowerCase() === 'y') { event.preventDefault(); redo() }
    }
    window.addEventListener('keydown', key); return () => window.removeEventListener('keydown', key)
  })
  function chooseImage(targetId: string | null) { imageTarget.current = targetId; fileInput.current?.click() }
  function geometry(key: 'x' | 'y' | 'width' | 'height', raw: string) {
    const n = Number(raw); if (!Number.isFinite(n)) return
    if ((key === 'width' || key === 'height') && element.effects?.frame === 'circle') {
      const size = clamp(value.canvas ? n : Math.round(n), 1, Math.min(canvas.width - element.x, canvas.height - element.y))
      patch(element.id, { width: size, height: size }); return
    }
    const max = key === 'x' ? canvas.width - element.width : key === 'y' ? canvas.height - element.height : key === 'width' ? canvas.width - element.x : canvas.height - element.y
    patch(element.id, { [key]: clamp(value.canvas ? n : Math.round(n), key === 'width' || key === 'height' ? 1 : 0, max) })
  }
  function layer(action: LayerAction) {
    const next = structuredClone(value)
    next.slides[index].elements = moveLayer(next.slides[index].elements, element.id, action)
    const target = next.slides[index].elements.find(item => item.id === element.id)!
    target.protection = protectEdit(target, { z_index: target.z_index })
    commit(next)
  }
  const changeSlide = (next: number) => { setSelected(next); setSelectedId(null) }
  const valid = value.slides.every(item => item.elements.every(el => el.kind === 'text' ? !!el.text.trim() : el.kind === 'image' ? !!el.asset_id || !!el.image_prompt?.trim() : true))
  return <div className="editor-grid">
    <input ref={fontInput} type="file" accept=".ttf,.otf,.woff,.woff2" className="image-file-input" aria-label={t.uploadFont} disabled={disabled}
      onChange={event => { const file = event.target.files?.[0]; event.currentTarget.value = ''; if (file) fontUpload.mutate(file) }}/>
    <input ref={fileInput} type="file" accept="image/png,image/jpeg,image/webp" className="image-file-input" aria-label={t.addImage} disabled={disabled}
      onChange={event => { const file = event.target.files?.[0]; event.currentTarget.value = ''; if (file) upload.mutate({ file, targetId: imageTarget.current, slideId: slide.id }) }}/>
    <aside className="slides-panel"><div className="panel-heading"><h2>{t.storyboard}</h2><span>{value.slides.length}</span></div><div className="slide-list">{value.slides.map((item, n) => <button key={item.id} className={`slide-thumb ${index === n ? 'selected' : ''}`} onClick={() => changeSlide(n)} aria-label={`${t.slide} ${n + 1}: ${item.title}`} aria-pressed={index === n}>
      <span className="thumb-index">{String(n + 1).padStart(2, '0')}</span><div><SlideCanvas canvas={value} slide={item} theme={value.theme} projectId={projectId}/><span className="thumb-title">{item.title}</span></div>
    </button>)}</div></aside>
    <section className="canvas-panel"><div className="canvas-toolbar editor-toolbar"><div className="insert-actions"><button className="button primary small" disabled={disabled} onClick={() => setTab('blocks')}>{t.addBlock}</button><button className="button secondary small" disabled={disabled || slide.elements.length >= 30} onClick={addText}><Type size={15}/>{t.addText}</button><button className="button secondary small" disabled={disabled || slide.elements.length >= 30} onClick={() => chooseImage(null)}>{upload.isPending ? <Loader2 className="spin" size={15}/> : <ImagePlus size={15}/>} {t.addImage}</button></div><div>
      <button className="icon-button" aria-label={t.undo} disabled={disabled || !past.length} onClick={undo}><Undo2 size={17}/></button><button className="icon-button" aria-label={t.redo} disabled={disabled || !future.length} onClick={redo}><Redo2 size={17}/></button><button className="icon-button" aria-label={t.fullScreen} onClick={() => preview.current?.requestFullscreen().catch(error => onError(error.message))}><Maximize2 size={16}/></button></div></div>
      <label className="canvas-zoom">{ru?'\u041c\u0430\u0441\u0448\u0442\u0430\u0431':'Zoom'}<select aria-label="Canvas zoom" value={zoom} onChange={event=>setZoom(Number(event.target.value))}>{[.5,.75,1,1.25,1.5].map(n=><option key={n} value={n}>{n===1?(ru?'\u041f\u043e \u0448\u0438\u0440\u0438\u043d\u0435':'Fit width'):`${n*100}%`}</option>)}</select></label>
      <LayerControls elements={slide.elements} selectedId={element.id} disabled={disabled} onMove={layer} onLayers={() => setTab('layers')}/>
      <ImageGenerationPanel projectId={projectId} revision={revision} deck={value} slide={slide} element={element} disabled={busy || saving || upload.isPending || fontUpload.isPending || fontLoading || resolveFont.isPending || prompt.isPending || aiPending} onPending={setImagePending} onError={onError} onApply={updates => patch(element.id, updates)} onFocus={(slideId, elementId) => { const i = value.slides.findIndex(s => s.id === slideId); if (i >= 0) { setSelected(i); setSelectedId(elementId) } }}/>
      <EditorAIActions projectId={projectId} revision={revision} deck={value} slide={slide} elementId={element.id} disabled={disabled} onError={onError} onPending={setAiPending} onApply={(candidate, targetId) => {
        const next = structuredClone(value); const target = next.slides.find(item => item.id === candidate.id)
        if (!target) return
        if (targetId) { const changed = candidate.elements.find(item => item.id === targetId); if (!changed) return; target.elements = target.elements.map(item => item.id === targetId ? changed : item); target.title = candidate.title }
        else next.slides[next.slides.findIndex(item => item.id === candidate.id)] = candidate
        commit(next)
      }}/><div className="canvas-stage" ref={preview}><SlideCanvas canvas={value} zoom={zoom} slide={slide} theme={value.theme} projectId={projectId} interactive={!disabled} selectedId={element.id} onSelect={id => { setSelectedId(id); setTab('properties') }} onBeginChange={record} onElementChange={patch} onDelete={remove}/></div>
      <p className="editor-help" role="status">{fontLoading || fontUpload.isPending ? t.fontLoading : upload.isPending ? t.uploadingImage : t.canvasHelp}</p>
      <div className="canvas-pagination"><button className="icon-button" aria-label="Previous slide" disabled={index === 0} onClick={() => changeSlide(index - 1)}><ChevronLeft size={18}/></button><span>{index + 1} / {value.slides.length}</span><button className="icon-button" aria-label="Next slide" disabled={index >= value.slides.length - 1} onClick={() => changeSlide(index + 1)}><ChevronRight size={18}/></button></div>
      <div className="export-panel"><div><Download size={18}/><strong>{t.download}</strong></div><div className="export-buttons"><button className="button secondary small" disabled={dirty || !!exporting || upload.isPending} onClick={() => onExport('html')}>HTML</button><button className="button secondary small" disabled={dirty || !!exporting || upload.isPending} onClick={() => onExport('json')}>JSON</button><button className="button primary small" disabled={dirty || !!exporting || !pdfAvailable || upload.isPending} title={!pdfAvailable ? t.noPdf : t.pdf} onClick={() => onExport('pdf')}>{exporting === 'pdf' ? <Loader2 className="spin" size={15}/> : <FileText size={15}/>}PDF</button></div></div>
      {exporting && <p className="export-note" role="status">{t.exportBusy}</p>}{!pdfAvailable && <p className="export-note">{t.noPdf}</p>}<p className="canvas-note">{t.factNote}</p>
    </section>
    <Tabs.Root value={tab} onValueChange={setTab} className="properties-panel editor-inspector" orientation="horizontal">
      <Tabs.List className="inspector-tabs" aria-label={t.editor}>
        <Tabs.Trigger value="blocks">{t.blocks}</Tabs.Trigger><Tabs.Trigger value="properties">{t.properties}</Tabs.Trigger><Tabs.Trigger value="layers">{w.layers}</Tabs.Trigger><Tabs.Trigger value="fonts">{t.fonts}</Tabs.Trigger><Tabs.Trigger value="background">{t.backgroundTab}</Tabs.Trigger>{!value.canvas && <Tabs.Trigger value="style">{w.style}</Tabs.Trigger>}
      </Tabs.List>
      <Tabs.Content value="layers" className="inspector-content"><h2>{w.layers}</h2><p className="inspector-hint">{w.layersHelp}</p>
        <ol className="object-layer-list" aria-label={w.layers}>{orderedElements(slide.elements).reverse().map((el, i) => <li key={el.id}>
          <button type="button" className={element.id === el.id ? 'selected' : ''} aria-pressed={element.id === el.id} disabled={disabled} data-layer-id={el.id} onClick={() => setSelectedId(el.id)}>
            <span className={`layer-kind layer-kind-${el.kind}`}>{el.kind === 'connector' ? '↗' : el.kind === 'shape' ? '▧' : el.kind === 'image' ? '▣' : 'T'}</span>
            <span><strong>{el.kind === 'connector' ? t.connection : el.kind === 'shape' ? t.shape : el.kind === 'image' ? t.image : el.role === 'title' ? t.title : t.text}</strong><small>{(el.alt || el.text || `${w.layerNumber} ${slide.elements.length - i}`).slice(0, 70)}</small></span>
          </button></li>)}</ol><button type="button" className="button secondary small" disabled={disabled} onClick={() => setTab('properties')}>{t.elementProperties}</button>
      </Tabs.Content>
      <Tabs.Content value="style" className="inspector-content">{!value.canvas && <StylePanel projectId={projectId} revision={revision} value={value} disabled={disabled} index={index} onApply={commit} onError={onError} onPending={setAiPending}/>}</Tabs.Content>
      <Tabs.Content value="blocks" className="inspector-content"><h2>{t.addBlock}</h2><p className="inspector-hint">{t.blockHint}</p><div className="block-catalog">
        {blockKinds.map(kind => <button key={kind} className="block-card" disabled={disabled || slide.elements.length + blockCost(kind) > 30} onClick={() => addBlock(kind)}><span className={`block-preview block-${kind}`} aria-hidden="true">{kind === 'heading' ? 'Aa' : kind === 'stat' ? '75%' : kind === 'quote' ? '“”' : <><i/><i/><i/></>}</span><span>{blockLabels[kind]}</span></button>)}
        <button className="block-card" disabled={disabled || slide.elements.length >= 30} onClick={addImageBlock}><span className="block-preview"><ImagePlus size={28}/></span><span>{t.imageBlock}</span></button>
      </div><p className="inspector-hint">{slide.elements.length} / 30</p><button className="text-button" onClick={() => setTab('background')}>{t.backgroundTab}</button></Tabs.Content>
      <Tabs.Content value="background" className="inspector-content"><h2>{t.backgroundTab}</h2>
        <label>{t.backgroundScope}<select value={backgroundScope} onChange={event => setBackgroundScope(event.target.value)}><option value="theme">{t.themeBackground}</option><option value="slide">{t.currentSlideBackground}</option></select></label>
        <BackgroundEditor disabled={disabled} color={backgroundScope === 'theme' ? value.theme.background : slide.background || value.theme.background}
          style={backgroundScope === 'theme' ? value.theme.background_style : effectiveStyle(slide, value.theme)}
          onChange={(color, style) => { const next = structuredClone(value); if (backgroundScope === 'theme') { next.theme.background = color; next.theme.background_style = style } else { next.slides[index].background = color; next.slides[index].background_style = style } commit(next) }}/>
        {backgroundScope === 'slide' && <button className="text-button" disabled={disabled || (slide.background == null && slide.background_style == null)} onClick={() => { const next = structuredClone(value); next.slides[index].background = null; next.slides[index].background_style = null; commit(next) }}>{t.inheritTheme}</button>}
      </Tabs.Content>
      <Tabs.Content value="fonts" className="inspector-content"><h2>{t.fonts}</h2><p className="inspector-hint">{t.fontHelp}</p><button className="button secondary" disabled={disabled} onClick={() => fontInput.current?.click()}>{fontUpload.isPending ? <Loader2 className="spin" size={16}/> : <Type size={16}/>} {t.uploadFont}</button>
        {fonts.isPending ? <p role="status">{t.loading}</p> : fonts.isError ? <p role="alert">{fonts.error.message}</p> : !fonts.data?.length ? <p className="inspector-hint">{t.fontEmpty}</p> : <div className="font-library">{fonts.data.map(font => <article key={font.id}><strong>{font.face||font.family}</strong><small>{font.name}</small><div><button className="text-button" disabled={disabled || element.kind !== 'text'} onClick={() => applyFont(font.id)}>{t.applyToText}</button><button className="text-button" disabled={disabled} onClick={() => applyFont(font.id, true)}>{t.applyToDeck}</button></div></article>)}</div>}
      </Tabs.Content>
      <Tabs.Content value="properties"><div className="panel-heading"><h2>{t.elementProperties}</h2><span>{String(index + 1).padStart(2, '0')}</span></div><fieldset disabled={disabled} className="slide-fields element-fields">
      <label>{t.selectedElement}<select value={element.id} onChange={event => setSelectedId(event.target.value)}>{slide.elements.map(el => <option key={el.id} value={el.id}>{el.kind === 'image' ? t.image : el.kind === 'shape' ? t.shape : el.role === 'title' ? t.title : t.text} · {(el.alt || el.text).slice(0, 32)}</option>)}</select></label>
      {element.kind === 'text' && <><label>{element.role === 'title' ? t.title : t.text}<textarea id="element-text" rows={4} maxLength={element.role === 'title' ? 120 : 600} value={element.text} onChange={event => patch(element.id, { text: event.target.value })}/></label>
        <FontPicker label={t.fontFamily} value={element.font_asset_id ? `asset:${element.font_asset_id}` : element.font_family || ''} disabled={disabled}
          inherit={{ label: t.themeFont, family: textFont(value.theme) }} fonts={fonts.data || []} projectId={projectId} sampleText={element.text}
          onChange={selectFont}/>
        <p className="form-help" role="status">{fontNotice}</p><div className="property-row"><label>{t.fontSize}<input type="number" min={value.canvas ? 8 : 16} max={value.canvas ? 200 : 100} value={element.font_size} onChange={event => patch(element.id, { font_size: clamp(Number(event.target.value) || 16, value.canvas ? 8 : 16, value.canvas ? 200 : 100) })}/></label><label>{t.textColor}<input type="color" value={element.color} onChange={event => patch(element.id, { color: event.target.value })}/></label></div>
        {value.generation.typography_version==='2.0'&&<TextStyleControls minimum={value.canvas?8:16} maximum={value.canvas?200:100} settings={typographySettings(value)} key={element.id} element={element} accent={value.theme.accent} onChange={updates=>patch(element.id,updates)} onError={onError}/>}<label>{t.fontWeight}<select value={element.weight} onChange={event => selectWeight(Number(event.target.value) as Element['weight'])}><option value={400}>{t.regular}</option><option value={600}>600</option><option value={700}>{t.bold}</option></select></label>
        <div className="property-row"><label>{t.alignment}<select value={element.text_align || 'left'} onChange={event => patch(element.id, { text_align: event.target.value as Element['text_align'] })}><option value="left">{t.alignLeft}</option><option value="center">{t.alignCenter}</option><option value="right">{t.alignRight}</option></select></label><label>{t.lineHeight}<input type="number" min={0.8} max={2.5} step={0.05} value={element.line_height ?? (element.role === 'title' ? 1.12 : 1.22)} onChange={event => patch(element.id, { line_height: clamp(Number(event.target.value) || 1.22, 0.8, 2.5) })}/></label></div></>}
      {element.kind === 'icon' && <><label className="checkbox-label"><input type="checkbox" checked={!!element.icon_badge} onChange={e=>patch(element.id,{icon_badge:e.target.checked})}/>{useStudio.getState().language==='ru'?'Круглая метка':'Badge'}</label><label>{useStudio.getState().language==='ru'?'Иконка':'Icon'}<select value={element.icon_id || 'check'} onChange={e=>patch(element.id,{icon_id:e.target.value})}>{Object.keys(iconCatalog).map(id=><option key={id} value={id}>{id}</option>)}</select></label><label>{t.connectionColor}<input type="color" value={element.color} onChange={e=>patch(element.id,{color:e.target.value})}/></label><label>{t.strokeWidth}<input type="number" min={1} max={12} value={element.stroke_width || 2} onChange={e=>patch(element.id,{stroke_width:clamp(Number(e.target.value)||2,1,12)})}/></label></>}
      {element.kind === 'shape' && !element.vector && element.shape_purpose && <label>{useStudio.getState().language==='ru'?'Заливка группы':'Group background'}<select value={element.container_style||'panel'} onChange={e=>patch(element.id,{container_style:e.target.value as 'panel'|'plain'})}><option value="panel">{useStudio.getState().language==='ru'?'Панель':'Panel'}</option><option value="plain">{useStudio.getState().language==='ru'?'Без заливки':'Plain'}</option></select></label>}
      {element.kind === 'shape' && <label>{t.fillColor}<input type="color" value={element.fill} onChange={event => patch(element.id, { fill: event.target.value })}/></label>}
      {element.kind === 'connector' && <><p className="form-help">{t.connectionHelp}</p>{(['connector_from', 'connector_to'] as const).map(key => <label key={key}>{key === 'connector_from' ? t.connectionFrom : t.connectionTo}<select value={element[key] || ''} onChange={e => patch(element.id, { [key]: e.target.value })}>{slide.elements.filter(e => e.kind !== 'connector' && e.id !== element[key === 'connector_from' ? 'connector_to' : 'connector_from']).map((e, i) => <option key={e.id} value={e.id}>{e.text.slice(0, 40) || `${t.shape} ${i + 1}`}</option>)}</select></label>)}<label>{t.connectionColor}<input type="color" value={element.color} onChange={e => patch(element.id, { color: e.target.value })}/></label><label>{t.strokeWidth}<input type="number" min={1} max={12} value={element.stroke_width || 3} onChange={e => patch(element.id, { stroke_width: clamp(Number(e.target.value) || 1, 1, 12) })}/></label></>}
      {element.kind === 'image' && <><ImageMediaControls element={element} onChange={updates=>patch(element.id,updates)}/><label>{t.imagePrompt}<textarea rows={5} maxLength={2000} value={element.image_prompt || ''} onChange={event => patch(element.id, { image_prompt: event.target.value })}/></label>
        <label>{useStudio.getState().language==='ru'?'Задача для картинки (необязательно)':'Image purpose (optional)'}<input maxLength={2000} value={imageInstruction} placeholder={useStudio.getState().language==='ru'?'Какую мысль должна объяснить иллюстрация?':'Which idea should the illustration explain?'} onChange={e=>setImageInstruction(e.target.value)}/></label>
        <p className="form-help">{t.promptHelp}</p><div className="prompt-actions"><button className="button secondary small" onClick={() => prompt.mutate({ slideId: slide.id, elementId: element.id })}>{prompt.isPending ? <Loader2 className="spin" size={15}/> : <Type size={15}/>} {prompt.isPending ? t.generatingPrompt : t.generatePrompt}</button><button className="text-button" disabled={!element.image_prompt?.trim()} onClick={() => navigator.clipboard.writeText(element.image_prompt || '').catch(error => onError(error.message))}>{t.copyPrompt}</button></div><button className="button secondary" onClick={() => chooseImage(element.id)}><ImagePlus size={16}/>{t.replaceImage}</button><p className="image-help">{t.imageHelp}</p><label>{t.imageAlt}<input maxLength={300} value={element.alt || ''} onChange={event => patch(element.id, { alt: event.target.value })}/></label>
        <label>{t.imageFit}<select value={element.object_fit || 'cover'} onChange={event => patch(element.id, { object_fit: event.target.value as 'cover' | 'contain' })}><option value="cover">{t.fitCover}</option><option value="contain">{t.fitContain}</option></select></label>
        {(element.object_fit || 'cover') === 'cover' && <><label>{t.focalX}<input type="range" min={0} max={100} value={element.focal_x ?? 50} onChange={event => patch(element.id, { focal_x: Number(event.target.value) })}/></label><label>{t.focalY}<input type="range" min={0} max={100} value={element.focal_y ?? 50} onChange={event => patch(element.id, { focal_y: Number(event.target.value) })}/></label></>}
      </>}
      {element.vector ? <>
        <label>{ru ? 'Непрозрачность' : 'Opacity'}<input type="range" min={0.05} max={1} step={0.05} value={element.vector.opacity}
          onChange={event => element.vector && patch(element.id, {vector: {...element.vector, opacity: Number(event.target.value)}})}/></label>
        {element.vector.mode === 'line' && <label>{t.strokeWidth}<input type="range" min={1} max={12} value={element.stroke_width}
          onChange={event => patch(element.id, {stroke_width: Number(event.target.value)})}/></label>}
      </> : <BlockEffectsPanel element={element} accent={value.theme.accent} disabled={disabled} onChange={updates => patch(element.id, updates)}/>}
      <ObjectProtectionControls element={element} onChange={updates => patch(element.id, updates)}/>
      {element.kind !== 'connector' && <fieldset className="geometry-fields"><legend>{t.positionSize}</legend><div className="property-row"><label>X<input type="number" step={value.canvas ? "any" : 1} min={0} max={canvas.width - element.width} value={element.x} onChange={event => geometry('x', event.target.value)}/></label><label>Y<input type="number" step={value.canvas ? "any" : 1} min={0} max={canvas.height - element.height} value={element.y} onChange={event => geometry('y', event.target.value)}/></label></div><div className="property-row"><label>{t.width}<input type="number" step={value.canvas ? "any" : 1} min={1} max={canvas.width - element.x} value={element.width} onChange={event => geometry('width', event.target.value)}/></label><label>{t.height}<input type="number" step={value.canvas ? "any" : 1} min={1} max={canvas.height - element.y} value={element.height} onChange={event => geometry('height', event.target.value)}/></label></div></fieldset>}
      <button className="button secondary delete-element" disabled={slide.elements.length <= 1} onClick={() => remove(element.id)}><Trash2 size={15}/>{t.deleteElement}</button>
      <label>{t.notes}<textarea rows={4} maxLength={2000} value={slide.notes} onChange={event => { const next = structuredClone(value); next.slides[index].notes = event.target.value; commit(next) }}/></label>
    </fieldset></Tabs.Content><div className="save-actions"><button className="button primary" disabled={!dirty || disabled || !valid} onClick={onSave}>{saving ? <Loader2 className="spin" size={15}/> : <Check size={15}/>} {t.save}</button>{dirty && <button className="text-button" disabled={disabled} onClick={() => { setPast([]); setFuture([]); onDiscard() }}>{t.discard}</button>}</div></Tabs.Root>
  </div>
}
