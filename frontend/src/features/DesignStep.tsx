import { invalidImageSettings } from './ImageEngineOptions'
import { AssetOptions } from './AssetOptions'
import { DeckDirectorOptions } from './DeckDirectorOptions'
import { ArtDirectionOptions } from './ArtDirectionOptions'
import { TypographyOptions } from './TypographyOptions'
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Check, Search, Sparkles } from 'lucide-react'
import { api } from '../api'
import { FontPicker } from '../components/FontPicker'
import { Modal } from '../components/Modal'
import { TemplatePreview } from './TemplatePreview'
import { categoryKeys } from './templateCategories'
import { useWorkflowText } from './workflowText'
import { useText } from '../i18n'
import { DesignMediaOptions } from './DesignMediaOptions'
import type { DesignSelection, DesignTemplate, FontFamily, LayoutName, Project, TemplateCategory } from '../types'
import { CanvasDesignStep } from './CanvasDesignStep'
import { InstallProfessional, Profile, recommend, selectProfessional } from './Professional'
import { useStudio } from '../store'

export function DesignPicker({ value, onChange, disabled, templates, templateOnly = false }: {
  value: DesignSelection; onChange: (value: DesignSelection) => void; disabled: boolean; templates: DesignTemplate[]; onError: (message: string) => void; templateOnly?: boolean
}) {
  const w = useWorkflowText(); const t = useText()
  const [candidate, setCandidate] = useState<DesignSelection | null>(null)
  const [search, setSearch] = useState(''); const [category, setCategory] = useState<TemplateCategory | 'all' | 'professional'>('all')
  const row = templates.find(r => r.id === candidate?.template_id)
  const query = search.trim().toLocaleLowerCase()
  const available = templateOnly ? templates.filter(row => !row.professional) : templates
  const visible = available.filter(row => (category === 'professional' ? !!row.professional : category === 'all' || (row.category || 'personal') === category)
    && (!query || `${row.name} ${row.description}`.toLocaleLowerCase().includes(query)))
  const presets = (['editorial', 'midnight', 'botanical', 'custom'] as const).filter(style => !templateOnly && category === 'all' && (!query || t[style].toLocaleLowerCase().includes(query)))
  const candidateName = candidate?.style === 'template' ? row?.name : candidate ? t[candidate.style] : ''
  const valid = candidate && (candidate.style === 'template' ? !!row : candidate.style !== 'custom' || (candidate.design_prompt || '').trim().length >= 10)
  function patch(changes: Partial<DesignSelection>) { if (candidate) setCandidate({ ...candidate, ...changes }) }
  function choose(template: DesignTemplate) {
    if(template.professional && value.template_id!==template.id){setCandidate(selectProfessional(value,template));return}
    setCandidate(value.style === 'template' && value.template_id === template.id ? { ...value } : { ...value, style: 'template', template_id: template.id,
      template_tint: null, template_variant: null, layout_choices: {}, include_images: template.supports_images && !!value.include_images })
  }
  const presetCards = presets.map(style => <button type="button" className="design-preview-card" key={style} data-design-id={style} aria-pressed={value.style === style} aria-label={`${w.chooseDesign}: ${t[style]}`} disabled={disabled}
        onClick={() => setCandidate({ ...value, style, template_id: null, template_variant: null, template_tint: null, layout_choices: {} })}>
        {style === 'custom' ? <div className="custom-design-tile"><Sparkles size={26}/><span>LLM</span></div> : <TemplatePreview preset={style} compact selection={value.style === style ? value : { style, include_images: true }}/>}
        <span className="design-card-caption"><strong>{t[style]}</strong>{value.style === style && <Check size={16}/>}</span>
      </button>)
  return <div className={`design-picker ${templateOnly ? 'design-picker-compact' : ''}`}>
    <p className="form-help">{w.galleryHelp}</p>
    <label className="design-gallery-search"><Search size={16}/><span className="sr-label">{w.searchDesigns}</span><input type="search" value={search} onChange={e => setSearch(e.target.value)} placeholder={w.searchDesigns}/></label>
    <div className="design-gallery-topics" role="group" aria-label={t.templateCategory}>
      {available.some(r => r.professional) && <button type="button" aria-pressed={category === 'professional'} onClick={() => setCategory('professional')}>Professional</button>}
      <button type="button" aria-pressed={category === 'all'} onClick={() => setCategory('all')}>{w.allDesigns}</button>
      {(Object.keys(categoryKeys) as TemplateCategory[]).filter(key => available.some(row => (row.category || 'personal') === key)).map(key => <button type="button" key={key} aria-pressed={category === key} onClick={() => setCategory(key)}>{t[categoryKeys[key]]}</button>)}
    </div>
    <div className="design-preview-grid" aria-label={w.chooseDesign}>
      {presetCards.filter(card => card.key === 'custom')}
      {visible.map(template => { const selected = value.style === 'template' && value.template_id === template.id
        return <button type="button" className="design-preview-card" key={template.id} data-design-id={template.id} aria-pressed={selected} aria-label={`${w.chooseDesign}: ${template.name}`} disabled={disabled} onClick={() => choose(template)}>
          <TemplatePreview id={template.id} compact selection={selected ? value : { style: 'template', include_images: true }}/>
          <span className="design-card-caption"><strong>{template.professional?'Professional · ':''}{template.name}{template.source_provider === 'mock' ? ' · MOCK' : ''}</strong>{selected && <Check size={16}/>}</span>
        </button>
      })}
      {presetCards.filter(card => card.key !== 'custom')}
    </div>
    {!visible.length && !presets.length && <p>{w.noDesigns}</p>}
    <Modal open={!!candidate} onOpenChange={open => { if (!open) setCandidate(null) }} title={`${w.designSettings}: ${candidateName || ''}`} className="design-settings-modal">
      {candidate && <div className="design-settings"><div className="design-settings-grid"><div>
        {candidate.style === 'template' && row ? <TemplatePreview id={row.id} selection={candidate}/> : candidate.style !== 'custom' && candidate.style !== 'template' ? <TemplatePreview preset={candidate.style} selection={candidate}/> : <div className="custom-design-explanation"><Sparkles size={36}/><p>{w.customDesignHelp}</p></div>}
      </div><fieldset disabled={disabled}>
        {row?.professional && <Profile row={row}/>}
        {!!row?.variants?.length && <label>{w.palette}<select aria-label={w.palette} value={candidate.template_variant || ''} onChange={e => patch({ template_variant: e.target.value || null, template_tint: null })}><option value="">{w.original}</option>{row.variants.map(v => <option key={v.id} value={v.id}>{v.name}</option>)}</select></label>}
        {candidate.style === 'custom' && <label>{t.designPrompt}<textarea aria-label={t.designPrompt} required minLength={10} maxLength={3000} rows={5} value={candidate.design_prompt || ''} onChange={e => patch({ design_prompt: e.target.value })}/></label>}
        <div className="form-row">{(['heading_font', 'body_font'] as const).map(key => {
          const family = row?.tokens?.typography[key] || row?.theme.font || (candidate.style === 'botanical' ? 'Georgia' : 'Arial')
          return <FontPicker key={key} label={key === 'heading_font' ? w.headingFont : w.bodyFont} value={candidate[key] || ''} disabled={disabled}
            inherit={{ label: `${w.defaultFont} · ${family}`, family: `"${family}", sans-serif` }} onChange={chosen => patch({ [key]: chosen as FontFamily || null })}/>
        })}</div>
        <label>{w.scale}<select aria-label={w.scale} value={candidate.typography_scale || 1} onChange={e => patch({ typography_scale: Number(e.target.value) })}>{[.8, .9, 1, 1.1, 1.2].map(n => <option key={n} value={n}>{Math.round(n * 100)}%</option>)}</select></label>
        {!templateOnly && <><label className="checkbox-label"><input type="checkbox" checked={!!candidate.include_images} disabled={candidate.style === 'template' && !!row && !row.supports_images} onChange={e => patch({ include_images: e.target.checked })}/>{t.includeImages}</label><p className="form-help">{t.includeImagesHelp}</p></>}
      </fieldset></div><div className="confirm-actions"><button type="button" className="button secondary" onClick={() => setCandidate(null)}>{w.discard}</button><button type="button" className="button primary" disabled={disabled || !valid} onClick={() => { onChange(candidate); setCandidate(null) }}>{w.useDesign}</button></div></div>}
    </Modal>
  </div>
}

export function DesignStep({ project, disabled, onStart, onBack, onError }: { project: Project; disabled: boolean; onStart: (design: DesignSelection) => void; onBack: () => void; onError: (message: string) => void }) {
  return project.brief.canvas?<CanvasDesignStep project={project} disabled={disabled} onStart={onStart} onBack={onBack}/>:<LegacyDesignStep project={project} disabled={disabled} onStart={onStart} onBack={onBack} onError={onError}/>
}

function LegacyDesignStep({ project, disabled, onStart, onBack, onError }: { project: Project; disabled: boolean; onStart: (design: DesignSelection) => void; onBack: () => void; onError: (message: string) => void }) {
  const w = useWorkflowText(); const t = useText(); const [selection, setRawSelection] = useState<DesignSelection>({ asset_settings:project.brief.asset_settings,style: project.brief.style, template_id: project.brief.template_id,
    template_variant: project.brief.template_variant, template_tint: project.brief.template_tint, design_prompt: project.brief.design_prompt, include_images: project.brief.include_images,
    heading_font: project.brief.heading_font, body_font: project.brief.body_font, typography_scale: project.brief.typography_scale || 1, layout_choices: {}, composition_engine: project.brief.composition_engine || 'legacy', typography_engine: project.brief.typography_engine || 'legacy', typography_profile: project.brief.typography_profile || 'educational', art_direction_engine: project.brief.art_direction_engine || 'legacy', art_direction_style: project.brief.art_direction_style || 'educational', deck_director:project.brief.deck_director||'legacy',director_locks:project.brief.director_locks||{}, semantic_design: !!project.brief.semantic_design, vision_review: !!project.brief.vision_review,image_policy:project.brief.image_policy||'auto',slide_image_policies:project.brief.slide_image_policies||{} })
  function setSelection(v:DesignSelection){setRawSelection(v.deck_director==='v1'?v:{...v,asset_settings:v.asset_settings?{...v.asset_settings,engine:'legacy'}:undefined})}
  const templates = useQuery({ queryKey: ['templates'], queryFn: () => api<DesignTemplate[]>('/templates') })
  const row = templates.data?.find(r => r.id === selection.template_id)
  const valid = selection.style === 'template' ? !!row && !(row.professional && project.presentation) : selection.style !== 'custom' || (selection.design_prompt || '').trim().length >= 10
  const ru=useStudio(s=>s.language)==='ru'
  const available=(templates.data||[]).filter(r=>!project.presentation||!r.professional)
  const auto=recommend(available,[project.brief.topic,...project.storyboard!.outline.slides.map(s=>s.title)].join(' '))
  return <section className="design-step"><h2>{w.design}</h2><p>{w.designHelp}</p>{templates.error && <p role="alert">{templates.error.message}</p>}
    {!disabled && !project.presentation && (auto?<button type="button" className="button secondary small" onClick={()=>setSelection(selectProfessional(selection,auto))}>{ru?'Автоподбор по теме':'Match topic'} · {auto.name}</button>:<InstallProfessional onError={onError}/>)}
    {row?.professional&&<p><strong>{row.name}</strong> · {row.professional.concept}</p>}
    {row?.professional&&project.presentation&&<p role="alert">{ru?'Для сохранности правок Professional доступен только при первом оформлении. Выберите другой стиль.':'Professional is available on first design only to protect existing edits. Choose another style.'}</p>}
    <DesignPicker value={selection} onChange={setSelection} disabled={disabled} templates={available} onError={onError}/>
    {(selection.semantic_design||row?.professional)&&<fieldset disabled={disabled}><DesignMediaOptions value={selection} onChange={setSelection} slides={project.storyboard!.outline.slides} professional={!!row?.professional}/></fieldset>}
    {row?.professional?<fieldset disabled={disabled}>
      <label className="checkbox-label"><input type="checkbox" checked={!!selection.semantic_design} onChange={e=>setSelection({...selection,semantic_design:e.target.checked,vision_review:false})}/>{ru?'Выбирать рецепты через локальную модель':'Plan with the local model'}</label>
      <p className="form-help">{ru?'Без модели используется авторская последовательность. В MOCK действует тот же режим. Изображения создаются отдельно.':'The authored plan is used offline and in MOCK. Images are generated separately.'}</p>
      {selection.semantic_design&&<label className="checkbox-label"><input type="checkbox" checked={!!selection.vision_review} onChange={e=>setSelection({...selection,vision_review:e.target.checked})}/>{t.visionReview}</label>}
    </fieldset>:<fieldset disabled={disabled} className="semantic-design-options"><label className="checkbox-label"><input type="checkbox" checked={!!selection.semantic_design} onChange={e => setSelection({ ...selection, semantic_design: e.target.checked, composition_engine: e.target.checked ? selection.composition_engine : 'legacy', deck_director:e.target.checked?selection.deck_director:'legacy',director_locks:e.target.checked?selection.director_locks:{},art_direction_engine:e.target.checked?selection.art_direction_engine:'legacy', typography_engine: e.target.checked ? selection.typography_engine : 'legacy', vision_review: false, layout_choices: {} })}/>{t.semanticDesign}</label><p className="form-help">{t.semanticDesignHelp}</p>{selection.semantic_design && <><label className="checkbox-label"><input type="checkbox" checked={selection.composition_engine === 'v2'} onChange={e => setSelection({ ...selection, composition_engine: e.target.checked ? 'v2' : 'legacy', deck_director:e.target.checked?selection.deck_director:'legacy',director_locks:e.target.checked?selection.director_locks:{},art_direction_engine:e.target.checked?selection.art_direction_engine:'legacy', typography_engine: e.target.checked ? selection.typography_engine : 'legacy' })}/>{t.compositionEngine}</label><p className="form-help">{t.compositionEngineHelp}</p>{selection.composition_engine==='v2'&&<TypographyOptions value={selection} onChange={setSelection}/>}{selection.composition_engine==='v2'&&selection.typography_engine==='v2'&&<ArtDirectionOptions value={selection} onChange={setSelection}/>}{selection.art_direction_engine==='v1'&&selection.typography_engine==='v2'&&selection.composition_engine==='v2'&&<DeckDirectorOptions value={selection} onChange={setSelection} slides={project.storyboard!.outline.slides}/>} {selection.deck_director==='v1'&&<AssetOptions value={selection} onChange={setSelection}/>}<label className="checkbox-label"><input type="checkbox" checked={!!selection.vision_review} onChange={e => setSelection({ ...selection, vision_review: e.target.checked })}/>{t.visionReview}</label><p className="form-help">{t.visionReviewHelp}</p></>}</fieldset>}
    {!row?.professional && !selection.semantic_design && selection.style === 'template' && row && <details className="layout-choices"><summary>{w.layout}</summary>{project.storyboard!.outline.slides.map((s, i) => <label key={i}>{i + 1}. {s.title}<select disabled={disabled} value={selection.layout_choices?.[i + 1] || ''} onChange={e => { const choices = { ...selection.layout_choices }; if (e.target.value) choices[i + 1] = e.target.value as LayoutName; else delete choices[i + 1]; setSelection({ ...selection, layout_choices: choices }) }}><option value="">{w.automatic}</option>{row.layouts?.map(name => <option key={name} value={name}>{w[name]}</option>)}</select></label>)}</details>}
    <div className="workflow-actions"><button className="button secondary" disabled={disabled} onClick={onBack}>{w.backText}</button><button className="button primary" disabled={disabled || !valid || invalidImageSettings(selection.asset_settings)} onClick={() => onStart(selection)}>{w.create}</button></div>
  </section>
}
