import { useMemo, useRef, useState } from 'react'
import { categoryKeys } from '../features/templateCategories'
import type { TemplateCategory } from '../types'
import { useText } from '../i18n'
import { useStudio } from '../store'
import { backgroundCss, tintBackground } from '../features/backgrounds'
import type { Brief, DesignTemplate, System } from '../types'
import { CanvasPicker } from './CanvasPicker'

export function BriefForm({ initial, onSubmit, pending, submitLabel, templates = [], templateName, system, contentOnly = false, allowCanvasChange = false }: {
  initial?: Brief; onSubmit: (brief: Brief) => void; pending: boolean; submitLabel: string; templates?: DesignTemplate[]; templateName?: string | null; system?: System; contentOnly?: boolean; allowCanvasChange?: boolean
}) {
  const t = useText(); const language = useStudio(state => state.language)
  const [brief, setBrief] = useState<Brief>(initial || { name: '', topic: '', audience: '', slide_count: 6, language, style: 'editorial', design_prompt: '', include_images: true })
  const update = <K extends keyof Brief>(key: K, value: Brief[K]) => setBrief({ ...brief, [key]: value })
  const saved = templates.find(item => item.id === brief.template_id)
  const chooseTemplate = (id: string) => { const chosen = templates.find(item => item.id === id); setBrief({ ...brief, style: 'template', template_id: id, template_tint: id === brief.template_id ? brief.template_tint : null, design_prompt: '', include_images: chosen?.supports_images ?? !!brief.include_images }) }
  const fileInput = useRef<HTMLInputElement>(null)
  const [reading, setReading] = useState(false); const [sourceError, setSourceError] = useState('')
  const material = useMemo(() => (brief.topic.length > 2000 ? brief.topic + '\n\n' : '') + (brief.source_text || ''), [brief.topic, brief.source_text])
  const detected = useMemo(() => { const numbers = [...material.matchAll(/^[ \t]*(?:#{1,4}[ \t]*)?(?:Слайд|Slide)[ \t]+(\d{1,3})[.:)\-–—]/gim)].map(match => Number(match[1])); return numbers.length <= 100 && numbers.every((number, index) => number === index + 1) ? numbers.length : 0 }, [material])
  const estimated = Math.ceil(new TextEncoder().encode(brief.topic + '\n' + (brief.source_text || '')).byteLength / 3)
  const defaultContext = system?.generation_config?.context_default || 8192
  const maxContext = Math.min(system?.provider_status?.max_context_length || 262144, system?.generation_config?.context_app_max || 262144)
  const choices = [...new Set([4096, 8192, 16384, 32768, 65536, 81920, 131072, 262144, ...(brief.context_tokens ? [brief.context_tokens] : [])])].sort((a, b) => a - b).filter(value => value <= maxContext || value === brief.context_tokens)
  async function loadSource(file: File) {
    setSourceError('')
    if (!/\.(txt|md)$/i.test(file.name) || file.size > 2 * 1024 * 1024) return setSourceError(t.sourceFileError)
    setReading(true)
    try {
      const bytes = await file.arrayBuffer(); let text: string
      try { text = new TextDecoder('utf-8', { fatal: true }).decode(bytes) } catch { text = new TextDecoder('windows-1251').decode(bytes) }
      text = text.replace(/^\uFEFF/, '')
      if (text.length > 200000) return setSourceError(t.sourceTooLong)
      setBrief(previous => ({ ...previous, source_text: text }))
    } catch { setSourceError(t.sourceFileError) } finally { setReading(false) }
  }
  return <form className="brief-form" onSubmit={event => { event.preventDefault(); onSubmit(brief) }}>
    <CanvasPicker value={brief.canvas} disabled={!!initial && !allowCanvasChange} onChange={canvas => { const next = { ...brief }; if (canvas) next.canvas = canvas; else delete next.canvas; setBrief(next) }}/>
    <label>{t.name}<input required maxLength={120} value={brief.name} onChange={event => update('name', event.target.value)} placeholder={t.namePlaceholder}/></label>
    <label>{t.topic}<textarea required minLength={3} maxLength={200000} rows={4} value={brief.topic} onChange={event => update('topic', event.target.value)} placeholder={t.topicPlaceholder}/></label>
    <div className="source-material"><div className="source-heading"><strong>{t.sourceText}</strong><button className="button secondary small" type="button" disabled={pending || reading} onClick={() => fileInput.current?.click()}>{reading ? t.loading : t.loadSourceFile}</button></div>
      <input ref={fileInput} type="file" accept=".txt,.md,text/plain,text/markdown" className="image-file-input" aria-label={t.loadSourceFile} onChange={event => { const file = event.target.files?.[0]; event.currentTarget.value = ''; if (file) void loadSource(file) }}/>
      <label className="sr-label" htmlFor="lecture-source">{t.sourceText}</label><textarea id="lecture-source" rows={9} maxLength={200000} value={brief.source_text || ''} placeholder={t.sourcePlaceholder} onChange={event => update('source_text', event.target.value)}/>
      <p className="form-help">{(brief.source_text || '').length.toLocaleString(language)} / 200 000 · {t.characters}. {t.sourceHelp}</p>
      {sourceError && <p className="field-error" role="alert">{sourceError}</p>}
      {detected > 0 && <div className="source-detected"><span>{t.detectedSlides}: {detected}</span><button className="text-button" type="button" disabled={(brief.slide_count_mode || 'exact') === 'exact' && brief.slide_count === detected} onClick={() => setBrief({ ...brief, slide_count: detected, slide_count_mode: 'exact' })}>{t.useDetectedSlides}</button></div>}
    </div>
    <details className="context-settings"><summary>{t.modelContext}: {(brief.context_tokens || defaultContext).toLocaleString(language)} {t.tokens}</summary><label>{t.contextWindow}<select value={brief.context_tokens || ''} onChange={event => update('context_tokens', event.target.value ? Number(event.target.value) : null)}><option value="">{t.contextDefault} ({defaultContext.toLocaleString(language)})</option>{choices.map(value => <option key={value} value={value}>{value === 81920 ? '80k · ' : ''}{value.toLocaleString(language)}</option>)}</select></label><p className="form-help">{t.estimatedInput}: ~{estimated.toLocaleString(language)} {t.tokens}. {t.contextHelp}</p>{system?.provider_status?.max_context_length && <p className="form-help">{t.modelMaximum}: {system.provider_status.max_context_length.toLocaleString(language)}. {t.currentlyLoaded}: {(system.provider_status.loaded_context_length || 0).toLocaleString(language)}</p>}{!!system?.provider_status?.loaded_context_length && (brief.context_tokens || defaultContext) > system.provider_status.loaded_context_length && <p className="form-help">{t.reloadContext}</p>}</details>
    <label>{t.audience}<input required maxLength={200} value={brief.audience} onChange={event => update('audience', event.target.value)} placeholder={t.audiencePlaceholder}/></label>
    <label>{t.countMode}<select value={brief.slide_count_mode || 'exact'} onChange={event => update('slide_count_mode', event.target.value as Brief['slide_count_mode'])}><option value="exact">{t.countExact}</option><option value="target">{t.countTarget}</option><option value="auto">{t.countAuto}</option></select></label>
    {brief.slide_count_mode === 'target' && <label>{t.countTolerance}<input type="number" required min={0} max={20} value={brief.tolerance ?? 3} onChange={event => update('tolerance', Number(event.target.value))}/></label>}
    {brief.slide_count_mode === 'auto' && <div className="form-row"><label>{t.countMinimum}<input type="number" required min={1} max={brief.max_slides ?? 100} value={brief.min_slides ?? 1} onChange={event => update('min_slides', Number(event.target.value))}/></label><label>{t.countMaximum}<input type="number" required min={brief.min_slides ?? 1} max={100} value={brief.max_slides ?? 100} onChange={event => update('max_slides', Number(event.target.value))}/></label></div>}
    <div className="form-row">{brief.slide_count_mode !== 'auto' && <label>{t.count}<input type="number" required min={1} max={100} value={brief.slide_count} onChange={event => update('slide_count', Number(event.target.value))}/></label>}
      <label>{t.contentLanguage}<select value={brief.language} onChange={event => update('language', event.target.value as Brief['language'])}><option value="ru">Русский</option><option value="en">English</option></select></label></div>
    <p className="form-help">{t.slideCountHelp}</p>
    {!contentOnly && <><fieldset><legend>{t.visualStyle}</legend><div className="style-options">{(['editorial', 'midnight', 'botanical', 'custom'] as const).map(style => <label key={style} className={`style-choice ${style} ${brief.style === style ? 'selected' : ''}`}>
      <input type="radio" name="style" value={style} checked={brief.style === style} onChange={() => setBrief({ ...brief, style, template_id: null, ...(brief.template_tint !== undefined ? { template_tint: null } : {}) })}/><span className="style-swatch">Aa<span/></span><span>{t[style]}</span>
    </label>)}</div></fieldset>
    {brief.style === 'custom' && <div><label>{t.designPrompt}<textarea aria-describedby="design-help" required minLength={10} maxLength={3000} rows={4} value={brief.design_prompt || ''} placeholder={t.designPlaceholder} onChange={event => update('design_prompt', event.target.value)}/></label><p id="design-help" className="form-help">{t.designHelp}</p></div>}
    {(templates.length > 0 || brief.style === 'template') && <div className="saved-template-picker"><label className="checkbox-label"><input type="radio" name="style" value="template" checked={brief.style === 'template'} onChange={() => chooseTemplate(brief.template_id || templates[0]?.id || '')}/>{t.template}</label>{brief.style === 'template' && <><label>{t.chooseTemplate}<select required value={brief.template_id || ''} onChange={event => chooseTemplate(event.target.value)}>{brief.template_id && !saved && <option value={brief.template_id}>{templateName || t.projectTemplateSnapshot}</option>}{(Object.keys(categoryKeys) as TemplateCategory[]).map(category => <optgroup key={category} label={t[categoryKeys[category]]}>{templates.filter(item => (item.category || 'personal') === category).map(item => <option key={item.id} value={item.id}>{item.name}{item.source_provider === 'mock' ? ' · MOCK' : ''}</option>)}</optgroup>)}</select></label>{saved && (saved.tint_color || (saved.preview_style === undefined ? saved.theme.background_style : saved.preview_style)?.layers.length) ? <div className="template-color-choice"><label>{t.templateTint}<input type="color" value={brief.template_tint || saved.tint_color || (saved.preview_style || saved.theme.background_style)?.layers[0]?.stops[0]?.color || '#A5D7F5'} onChange={event => update('template_tint', event.target.value)}/></label><button type="button" className="text-button" disabled={!brief.template_tint} onClick={() => update('template_tint', null)}>{t.resetColors}</button><div className="background-preview" aria-label={t.backgroundPreview} style={{ background: backgroundCss(saved.preview_background || saved.theme.background, tintBackground(saved.preview_style === undefined ? saved.theme.background_style : saved.preview_style, brief.template_tint)) }}/></div> : null}<p className="form-help">{t.templateSnapshotHelp}</p></>}</div>}
    <div><label className="checkbox-label"><input type="checkbox" checked={!!brief.include_images} disabled={brief.style === 'template' && !!saved && !saved.supports_images} onChange={event => update('include_images', event.target.checked)}/>{t.includeImages}</label><p className="form-help">{brief.style === 'template' && saved && !saved.supports_images ? t.templateNoImages : t.includeImagesHelp}</p></div>
    </>}
    <button className="button primary form-submit" type="submit" disabled={pending || reading}>{pending ? t.saving : submitLabel}</button>
  </form>
}
