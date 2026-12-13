import { useEffect, useRef, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Bookmark, BookOpen, BriefcaseBusiness, Cpu, Download, Loader2, Palette, Search, Sparkles, Target, Trash2, Upload } from 'lucide-react'
import { api } from '../api'
import { Modal } from '../components/Modal'
import { useText } from '../i18n'
import { useStudio } from '../store'
import { backgroundCss, tintBackground } from './backgrounds'
import { categoryKeys } from './templateCategories'
import { TemplatePreview } from './TemplatePreview'
import { InstallProfessional,Profile } from './Professional'
import { useWorkflowText } from './workflowText'
import type { DesignTemplate, TemplateCategory } from '../types'

const icons = { education: BookOpen, business: BriefcaseBusiness, technology: Cpu, creative: Palette, focus: Target, personal: Bookmark }
const categories = Object.keys(categoryKeys) as TemplateCategory[]

export function TemplateLibrary({ open, onClose, templates, loading, error, onUse, onError, onCreateDesign, allowCustom = true }: {
  open: boolean; onClose: () => void; templates: DesignTemplate[]; loading: boolean; error?: string;
  onUse: (template: DesignTemplate, tint: string | null, variant?: string | null) => void; onError: (message: string) => void; onCreateDesign: () => void;
  allowCustom?: boolean;
}) {
  const t = useText(); const language = useStudio(state => state.language); const client = useQueryClient()
  const w = useWorkflowText()
  const packageInput=useRef<HTMLInputElement>(null)
  const importStyle=useMutation({mutationFn:async(file:File)=>{
    if(file.size>8*1024*1024)throw new Error(t.templatePackageLimit)
    let data:unknown
    try { data=JSON.parse(await file.text()) } catch { throw new Error(t.templatePackageInvalid) }
    return api<DesignTemplate>('/templates/import','POST',data)
  },onSuccess:row=>{client.invalidateQueries({queryKey:['templates']});setSearch('');setGeneration('');setCategory(row.category||'personal')},onError:error=>onError(error.message)})
  const exportStyle=useMutation({mutationFn:async(row:DesignTemplate)=>{
    const data=await api<unknown>(`/templates/${row.id}/package`)
    const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
    const link=document.createElement('a');link.href=url;link.download=`template-${row.id}.lps-template.json`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
  },onError:error=>onError(error.message)})
  const [generation,setGeneration]=useState<'Legacy'|'Professional'|''>('')
  const [variants, setVariants] = useState<Record<string, string>>({})
  const [category, setCategory] = useState<TemplateCategory | 'all' | null>(null)
  const [search, setSearch] = useState(''); const [deleting, setDeleting] = useState<string | null>(null)
  const [tints, setTints] = useState<Record<string, string>>({})
  const [manifest, setManifest] = useState<Record<string, unknown> | null>(null)
  useEffect(() => { if (open) { setCategory(null); setGeneration(''); setSearch(''); setDeleting(null) } }, [open])
  const remove = useMutation({ mutationFn: (row: DesignTemplate) => api<{ cleanup_pending?: boolean }>(`/templates/${row.id}?revision=${row.revision}`, 'DELETE'),
    onSuccess: result => { setDeleting(null); client.invalidateQueries({ queryKey: ['templates'] }); if (result.cleanup_pending) onError(t.cleanupPending) }, onError: error => onError(error.message) })
  const move = useMutation({ mutationFn: ({ row, category }: { row: DesignTemplate; category: TemplateCategory }) => api(`/templates/${row.id}/category`, 'PATCH', { revision: row.revision, category }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['templates'] }), onError: error => onError(error.message) })
  const query = search.trim().toLocaleLowerCase(language)
  const visible = templates.filter(row => (!generation || !!row.professional===(generation==='Professional')) && (query || category === 'all' || (row.category || 'personal') === category)
    && (!query || `${row.name} ${row.description} ${t[categoryKeys[row.category || 'personal']]}`.toLocaleLowerCase(language).includes(query)))
  const home = category === null && !query
  function preview(row: DesignTemplate) { return backgroundCss(row.preview_background || row.theme.background, tintBackground(row.preview_style === undefined ? row.theme.background_style : row.preview_style, tints[row.id])) }
  return <Modal open={open} onOpenChange={value => { if (!value) onClose() }} title={t.templates} className="template-library-modal">
    <div className="template-library-intro"><p>{t.catalogHelp}</p><div style={{display:'flex',gap:8,flexWrap:'wrap'}}><input ref={packageInput} type="file" accept=".json" hidden aria-label={t.importTemplate} onChange={event=>{const file=event.target.files?.[0];event.target.value='';if(file)importStyle.mutate(file)}}/><button type="button" className="button secondary small" disabled={importStyle.isPending} onClick={()=>packageInput.current?.click()}><Upload size={16}/>{t.importTemplate}</button>{allowCustom && <button className="button primary small" onClick={onCreateDesign}><Sparkles size={16}/>{t.createLLMDesign}</button>}</div></div>
    <div className="design-gallery-topics">
      {(['Legacy','Professional'] as const).map(g=><button type="button" key={g} aria-pressed={generation===g} onClick={()=>{setCategory('all');setSearch('');setGeneration(generation===g?'':g)}}>{g}</button>)}
      <InstallProfessional onError={onError} done={()=>{setCategory('all');setGeneration('Professional');setSearch('')}}/>
    </div>
    <label className="template-search"><Search size={16}/><span className="sr-label">{t.searchTemplates}</span><input aria-label={t.searchTemplates} type="search" value={search} onChange={event => { setSearch(event.target.value); setDeleting(null) }} placeholder={t.searchTemplates}/></label>
    {!home && <nav className="template-breadcrumb" aria-label={t.catalogNavigation}><button className="text-button" onClick={() => { setCategory(null); setGeneration(''); setSearch(''); setDeleting(null) }}><ArrowLeft size={14}/>{t.allTopics}</button><span>/</span><strong>{query ? t.searchResults : category === 'all' ? t.allTemplates : t[categoryKeys[category!]]}</strong><span>{visible.length}</span></nav>}
    {loading ? <p role="status">{t.loading}</p> : error ? <p role="alert">{error}</p> : home ? <>
      <div className="template-topic-grid">{categories.map(key => {
        const rows = templates.filter(row => (row.category || 'personal') === key)
        const Icon = icons[key]
        return <button className="template-topic-card" key={key} aria-label={t[categoryKeys[key]]} onClick={() => setCategory(key)}>
          <div className="template-topic-art">{rows.slice(0, 3).map(row => <span key={row.id} style={{ background: preview(row) }}/>)}</div>
          <div><Icon size={20}/><strong>{t[categoryKeys[key]]}</strong><span>{rows.length}</span></div>
          <p>{t[`${key}TopicHelp`]}</p>
        </button>
      })}</div><button className="text-button catalog-show-all" onClick={() => setCategory('all')}>{t.allTemplates} · {templates.length}</button>
    </> : !visible.length ? <p className="inspector-hint">{query ? t.noTemplateResults : t.emptyTemplateTopic}</p> : <div className="template-library-grid">{visible.map(row => <article className="template-library-card" key={row.id} data-template-id={row.id}>
      <TemplatePreview id={row.id} selection={{ style: 'template', template_variant: variants[row.id] || null, template_tint: tints[row.id] || null }}/>
      <div className="template-card-kind">{row.professional?'Professional 2.0':row.catalog_collection === 'curated' ? t.curatedTemplate : row.catalog_collection === 'classic' ? t.classicTemplate : row.builtin_key ? t.baseTemplate : t.savedTemplate}</div><h3>{row.name}</h3>{row.description && <p>{row.description}</p>}{row.font_count > 0 && <small>{row.font_count} {t.templateFonts}</small>}
      <Profile row={row}/>
      <button type="button" className="text-button" aria-label={`${t.exportTemplate}: ${row.name}`} disabled={exportStyle.isPending} onClick={()=>exportStyle.mutate(row)}><Download size={14}/>{t.exportTemplate}</button>
      <label className="template-category-select">{t.templateCategory}<select aria-label={`${t.templateCategory}: ${row.name}`} disabled={move.isPending} value={row.category || 'personal'} onChange={event => move.mutate({ row, category: event.target.value as TemplateCategory })}>{categories.map(key => <option key={key} value={key}>{t[categoryKeys[key]]}</option>)}</select></label>
      {!!row.variants?.length && <label>{w.palette}<select aria-label={`${w.palette}: ${row.name}`} value={variants[row.id] || ''} onChange={e => setVariants({ ...variants, [row.id]: e.target.value })}><option value="">{w.original}</option>{row.variants.map(v => <option key={v.id} value={v.id}>{v.name}</option>)}</select></label>}
      {(row.tint_color || (row.preview_style === undefined ? row.theme.background_style : row.preview_style)?.layers.length) ? <label className="template-tint">{t.templateTint}<input type="color" aria-label={`${t.templateTint}: ${row.name}`} value={tints[row.id] || row.tint_color || (row.preview_style || row.theme.background_style)?.layers[0]?.stops[0]?.color || '#A5D7F5'} onChange={event => setTints({ ...tints, [row.id]: event.target.value })}/><button type="button" className="text-button" disabled={!tints[row.id]} onClick={() => { const next = { ...tints }; delete next[row.id]; setTints(next) }}>{t.resetColors}</button></label> : null}
      {deleting === row.id ? <div className="template-delete-confirm"><p>{t.deleteTemplateHelp}</p><div><button className="text-button" disabled={remove.isPending} onClick={() => setDeleting(null)}>{t.cancel}</button><button className="button secondary small" disabled={remove.isPending} onClick={() => remove.mutate(row)}>{remove.isPending ? <Loader2 className="spin" size={14}/> : <Trash2 size={14}/>} {t.deleteTemplate}</button></div></div> : <div className="template-card-actions"><button className="button primary small" onClick={() => onUse(row, tints[row.id] || null, variants[row.id] || null)}>{t.templateUse}</button><button className="icon-button" aria-label={`${t.deleteTemplate}: ${row.name}`} onClick={() => setDeleting(row.id)}><Trash2 size={16}/></button></div>}
      <button type="button" className="text-button" onClick={() => api<Record<string, unknown>>(`/templates/${row.id}/manifest`).then(setManifest).catch(error => onError(error.message))}>{t.templateManifest}</button>
    </article>)}</div>}
    <Modal open={!!manifest && open} onOpenChange={value => { if (!value) setManifest(null) }} title={t.templateManifest}><pre className="template-manifest">{JSON.stringify(manifest, null, 2)}</pre></Modal>
  </Modal>
}
