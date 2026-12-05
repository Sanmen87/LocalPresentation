import { useStudio } from '../store'
import { ArtReferenceControls } from './ArtReferenceControls'
import { useEffect, useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { FileText, ImagePlus, Loader2, Upload } from 'lucide-react'
import { api, authHeaders, ApiError } from '../api'
import { Modal } from '../components/Modal'
import { FontPicker } from '../components/FontPicker'
import { BackgroundEditor } from '../components/BackgroundEditor'
import { useText } from '../i18n'
import { backgroundCss } from './backgrounds'
import { useReferenceText } from './referenceText'
import type { FontFamily, Project, ProjectFile, ReferenceSettings, StyleProfile, System } from '../types'

function FilePreview({ projectId, row, page, onClick }: { projectId: string; row: ProjectFile; page: number; onClick?: () => void }) {
  const [url, setUrl] = useState('')
  useEffect(() => {
    const controller = new AbortController(); let value = ''
    fetch(`/api/projects/${projectId}/files/${row.id}/preview/${page}`, { headers: authHeaders(), signal: controller.signal }).then(async response => {
      if (!response.ok) throw new Error('Preview unavailable')
      const blob = await response.blob(); if (!controller.signal.aborted) { value = URL.createObjectURL(blob); setUrl(value) }
    }).catch(() => setUrl(''))
    return () => { controller.abort(); if (value) URL.revokeObjectURL(value) }
  }, [projectId, row.id, page])
  return url ? <button type="button" className="reference-preview" onClick={onClick}><img src={url} alt={row.name}/></button> : <div className="reference-preview"><FileText/></div>
}

export function ReferenceManager({ open, onClose, project, disabled, system, onPending }: {
  open: boolean; onClose: () => void; project: Project; disabled: boolean; system?: System; onPending: (busy: boolean) => void
}) {
  const t = useText(); const r = useReferenceText(); const client = useQueryClient()
  const [tab, setTab] = useState<'source' | 'reference' | 'profile'>('reference'); const input = useRef<HTMLInputElement>(null)
  const [pending, setPending] = useState(false); const [error, setError] = useState(''); const controller = useRef<AbortController | null>(null)
  const [profile, setProfile] = useState<StyleProfile | null>(project.style_profile || null)
  const [full, setFull] = useState<{ row: ProjectFile; page: number } | null>(null)
  const [removing, setRemoving] = useState<ProjectFile | null>(null)
  const files = useQuery({ queryKey: ['project-files', project.id], queryFn: () => api<ProjectFile[]>(`/projects/${project.id}/files`), enabled: open })
  const signature = JSON.stringify(project.style_profile)
  useEffect(() => { setProfile(project.style_profile || null) }, [signature])
  useEffect(() => () => controller.current?.abort(), [])
  async function refresh() {
    const next = await api<Project>(`/projects/${project.id}`); client.setQueryData(['project', project.id], next)
    client.invalidateQueries({ queryKey: ['projects'] }); await files.refetch(); return next
  }
  async function action(operation: (signal: AbortSignal) => Promise<unknown>) {
    if (pending || disabled) return
    setPending(true); onPending(true); setError(''); controller.current = new AbortController()
    try { await operation(controller.current.signal) } catch (error) { if ((error as Error).name !== 'AbortError') setError((error as Error).message) }
    finally { await refresh().catch(() => {}); setPending(false); onPending(false); controller.current = null }
  }
  async function upload(selected: FileList | File[]) {
    const role = tab === 'source' ? 'source' : 'reference'
    await action(async signal => {
      let revision = project.revision
      for (const file of Array.from(selected)) {
        if (file.size > 10 * 1024 * 1024) throw new Error(`${file.name}: ${r.quota}`)
        const query = new URLSearchParams({ name: file.name.slice(0, 200), revision: String(revision), role })
        const response = await fetch(`/api/projects/${project.id}/files?${query}`, { method: 'POST', headers: { ...authHeaders(), 'Content-Type': file.type || 'application/octet-stream' }, body: file, signal })
        const value = await response.json(); if (!response.ok) throw new ApiError(response.status, `${file.name}: ${typeof value.detail === 'string' ? value.detail : JSON.stringify(value.detail)}`)
        revision = value.project_revision
      }
    })
  }
  function manualProfile() {
    const theme = project.presentation?.theme
    setProfile({ version: '1.0', enabled: true, palette: { background: theme?.background || '#FFFFFF', background_style: theme?.background_style,
      foreground: theme?.foreground || '#20354A', accent: theme?.accent || '#337EB8', surface: theme?.surface || '#E4EDF5', font: theme?.font || 'Arial' },
      typography: '', composition: '', image_style: '', density: 'balanced', avoid: [], apply_palette: true, apply_typography: true, evidence: [], overrides: [] })
  }
  const locked = disabled || pending
  return <Modal open={open} onOpenChange={value => { if (!value) { controller.current?.abort(); onClose() } }} title={r.title} className="reference-manager-modal">
    <div className="reference-tabs" role="tablist">{(['source', 'reference', 'profile'] as const).map(value => <button key={value} role="tab" type="button" aria-selected={value === tab} onClick={() => setTab(value)}>{r[value]}{value !== 'profile' ? ` · ${files.data?.filter(f => f.role === value).length || 0}` : ''}</button>)}</div>
    {disabled && <p role="status">{r.busy}</p>}
    {error && <p role="alert" className="field-error">{error}</p>}
    {pending && <p role="status"><Loader2 className="spin" size={16}/> {t.loading} <button type="button" className="text-button" onClick={() => controller.current?.abort()}>{r.cancelOperation}</button></p>}
    {tab !== 'profile' ? <>
      <div className={`reference-drop ${locked ? 'disabled' : ''}`} onDragOver={event => event.preventDefault()} onDrop={event => { event.preventDefault(); if (!locked) void upload(event.dataTransfer.files) }}>
        <Upload size={24}/><p>{r.drop}</p><p className="form-help">{tab === 'source' ? r.sourceHelp : r.referenceHelp}</p>
        <input ref={input} type="file" multiple accept={tab === 'source' ? '.txt,.md,.pdf,.docx,.pptx' : '.png,.jpg,.jpeg,.webp,.pdf,.svg,.html,.htm,.css,.pptx'} hidden onChange={event => { if (event.target.files) void upload(event.target.files); event.target.value = '' }}/>
        <button type="button" className="button secondary" disabled={locked} onClick={() => input.current?.click()}><ImagePlus size={16}/>{r.upload}</button>
      </div><p className="form-help">{r.quota}</p>
      {files.isPending ? <p>{t.loading}</p> : files.error ? <p role="alert">{files.error.message}</p> : !files.data?.some(row => row.role === tab) ? <p>{r.empty}</p> : <div className="reference-grid">{files.data.filter(row => row.role === tab).map(row => <ReferenceCard key={row.id} row={row} project={project} locked={locked} vision={system?.provider !== 'ollama'}
        act={action} onPreview={page => setFull({ row, page })} onDelete={() => setRemoving(row)}/>)}</div>}
    </> : <>
      <div className="reference-profile-actions"><button className="button secondary" type="button" disabled={locked} onClick={() => action(async signal => setProfile(await api<StyleProfile>(`/projects/${project.id}/style-profile/derive?revision=${project.revision}`, 'POST', undefined, { signal })))}>{r.derive}</button><button type="button" className="text-button" disabled={locked} onClick={manualProfile}>{r.manual}</button></div>
      {!profile ? <p>{r.profileEmpty}</p> : <form className="reference-profile" onSubmit={event => { event.preventDefault(); void action(signal => api(`/projects/${project.id}/style-profile`, 'PUT', { revision: project.revision, profile }, { signal })) }}>
        <p className="form-help">{r.profileHelp}</p><fieldset disabled={locked}>
          <label className="checkbox-label"><input type="checkbox" checked={profile.enabled} onChange={event => setProfile({ ...profile, enabled: event.target.checked })}/>{r.enabled}</label>
          <div className="reference-style-preview" aria-label={r.profilePreview} style={{ background: backgroundCss(profile.palette.background, profile.palette.background_style), color: profile.palette.foreground, fontFamily: profile.palette.font }}><strong>{r.heading}</strong><p>{r.body}</p><span style={{ background: profile.palette.accent }}/></div>
          <label className="checkbox-label"><input type="checkbox" checked={profile.apply_palette} onChange={event => setProfile({ ...profile, apply_palette: event.target.checked })}/>{r.palette}</label>
          <BackgroundEditor color={profile.palette.background} style={profile.palette.background_style} disabled={locked} onChange={(background, background_style) => setProfile({ ...profile, palette: { ...profile.palette, background, background_style } })}/>
          <div className="form-row">{(['foreground', 'accent', 'surface'] as const).map(key => <label key={key}>{r[key]}<input type="color" value={profile.palette[key]} onChange={event => setProfile({ ...profile, palette: { ...profile.palette, [key]: event.target.value } })}/></label>)}</div>
          <label className="checkbox-label"><input type="checkbox" checked={profile.apply_typography} onChange={event => setProfile({ ...profile, apply_typography: event.target.checked })}/>{r.typography}</label>
          <FontPicker label={r.font} value={profile.palette.font} disabled={locked} onChange={chosen => setProfile({ ...profile, palette: { ...profile.palette, font: chosen as FontFamily } })}/>
          {(['typography', 'composition', 'image_style'] as const).map(key => <label key={key}>{key === 'image_style' ? r.imagery : r[key]}<textarea rows={3} maxLength={key === 'composition' ? 700 : 500} value={profile[key]} onChange={event => setProfile({ ...profile, [key]: event.target.value })}/></label>)}
          {profile.art_direction&&<ArtReferenceControls value={profile.art_direction} onChange={art_direction=>setProfile({...profile,art_direction})}/>}<label>{r.density}<select value={profile.density} onChange={event => setProfile({ ...profile, density: event.target.value as StyleProfile['density'] })}>{(['airy', 'balanced', 'dense'] as const).map(density => <option key={density} value={density}>{r[density]}</option>)}</select></label>
          <label>{r.avoid}<textarea value={profile.avoid.join('\n')} onChange={event => setProfile({ ...profile, avoid: event.target.value.split('\n') })}/></label>
          <div className="reference-profile-actions"><button type="submit" className="button primary">{r.saveProfile}</button><button type="button" className="text-button" onClick={() => setProfile(project.style_profile || null)}>{r.discardProfile}</button></div>
        </fieldset><details><summary>{r.evidence} · {profile.evidence.length}</summary>{profile.evidence.length ? profile.evidence.map(item => <p key={item.reference_id}>{item.provider.toUpperCase()} · {item.name} · {r.page} {item.page} · {item.sha256.slice(0, 12)}</p>) : <p>{r.noProvenance}</p>}</details>
      </form>}
    </>}
    <Modal open={!!full} onOpenChange={value => { if (!value) setFull(null) }} title={`${full?.row.name || ''} · ${r.page} ${full?.page || ''}`} className="reference-full-modal">{full && <FilePreview projectId={project.id} row={full.row} page={full.page}/>}</Modal>
    <Modal open={!!removing} onOpenChange={value => { if (!value) setRemoving(null) }} title={r.deleteFile} description={r.deleteHelp}><div className="confirm-actions"><button className="button secondary" type="button" onClick={() => setRemoving(null)}>{t.cancel}</button><button className="button primary" type="button" disabled={locked} onClick={() => removing && action(async signal => { await api(`/projects/${project.id}/files/${removing.id}?revision=${project.revision}`, 'DELETE', undefined, { signal }); setRemoving(null) })}>{r.deleteFile}</button></div></Modal>
  </Modal>
}

function ReferenceCard({ row, project, locked, vision, act, onPreview, onDelete }: {
  row: ProjectFile; project: Project; locked: boolean; vision: boolean; act: (operation: (signal: AbortSignal) => Promise<unknown>) => Promise<void>; onPreview: (page: number) => void; onDelete: () => void
}) {
  const r = useReferenceText(); const [page, setPage] = useState(row.analysis?.page || row.previews[0]?.page || 1)
  const [settings, setSettings] = useState<ReferenceSettings>(row.settings)
  const [positions, setPositions] = useState(row.settings.slides.join(', ')); const [tags, setTags] = useState(row.settings.tags.join(', '))
  const [text, setText] = useState<string | null>(null)
  const [readError, setReadError] = useState('')
  const signature = JSON.stringify(row.settings); useEffect(() => { setSettings(row.settings); setPositions(row.settings.slides.join(', ')); setTags(row.settings.tags.join(', ')) }, [signature])
  const elements = project.presentation?.slides.flatMap((slide, i) => slide.elements.map(element => ({ id: element.id, label: `${i + 1} · ${element.kind} · ${element.text.slice(0, 35) || slide.title}` }))) || []
  async function download() {
    const response = await fetch(`/api/projects/${project.id}/files/${row.id}/download`, { headers: authHeaders() }); if (!response.ok) throw new Error((await response.json()).detail)
    const url = URL.createObjectURL(await response.blob()); const a = document.createElement('a'); a.href = url; a.download = row.name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  return <article className="reference-card" data-file-id={row.id}>
    {row.previews.length > 0 && <><FilePreview projectId={project.id} row={row} page={page} onClick={() => onPreview(page)}/>{row.previews.length > 1 && <label>{r.page}<select value={page} onChange={event => setPage(Number(event.target.value))}>{row.previews.map(p => <option key={p.page} value={p.page}>{p.page} / {row.pages}</option>)}</select></label>}<div className="reference-swatches">{row.previews.find(p => p.page === page)?.palette.map(color => <span key={color} title={color} style={{ background: color }}/>)}</div></>}
    <h3>{row.name}</h3><p className="form-help">{Math.ceil(row.byte_size / 1024)} KiB · {row.text_characters.toLocaleString()} {r.sourceCount}</p>
    {readError && <p role="alert" className="field-error">{readError}</p>}
    {row.warnings.map(warning => <p className="form-help" key={warning}>{warning}</p>)}
    {row.role === 'reference' ? <>
      <p>{row.analysis ? `${row.analysis.provider.toUpperCase()} · ${r.analyzed} · ${r.page} ${row.analysis.page}` : r.notAnalyzed}</p>
      {!vision && <p className="form-help">{r.visionUnavailable}</p>}
      <div className="reference-card-actions"><button type="button" className="button secondary small" disabled={locked || !vision} onClick={() => act(signal => api(`/projects/${project.id}/files/${row.id}/analyze`, 'POST', { revision: project.revision, page }, { signal }))}>{r.analyze}</button><button type="button" className="button secondary small" disabled={locked || !vision} onClick={() => act(signal => api(`/projects/${project.id}/files/${row.id}/analyze`, 'POST', { revision: project.revision, page, art_direction: true }, { signal }))}>{useStudio.getState().language==='ru'?'Художественный анализ':'Art direction'}</button>{row.analysis && <button type="button" className="text-button" disabled={locked || !vision} onClick={() => act(signal => api(`/projects/${project.id}/files/${row.id}/analyze`, 'POST', { revision: project.revision, page, force: true }, { signal }))}>{r.reanalyze}</button>}</div>
      {row.analysis && <details><summary>{r.analyzed}</summary><p>{row.analysis.observation.typography}</p><p>{row.analysis.observation.composition}</p><p>{row.analysis.observation.image_style}</p><p>{row.analysis.observation.caveats}</p></details>}
      <details><summary>{r.influence}</summary><form onSubmit={event => { event.preventDefault(); const updated = { ...settings, tags: tags.split(',').map(s => s.trim()).filter(Boolean), slides: settings.scope === 'slides' ? positions.split(',').map(s => Number(s.trim())).filter(Boolean) : [] }; void act(signal => api(`/projects/${project.id}/files/${row.id}`, 'PUT', { revision: project.revision, settings: updated }, { signal })) }}><fieldset disabled={locked}>
        <label>{r.referenceType}<select value={settings.kind} onChange={event => setSettings({ ...settings, kind: event.target.value as ReferenceSettings['kind'] })}>{(['presentation', 'palette', 'typography', 'layout', 'image', 'brand', 'negative'] as const).map(kind => <option key={kind} value={kind}>{kind === 'image' ? r.imagery : kind === 'layout' ? r.composition : r[kind]}</option>)}</select></label>
        <label>{r.priority}<input type="number" min={0} max={100} value={settings.priority} onChange={event => setSettings({ ...settings, priority: Number(event.target.value) })}/></label>
        <label>{r.scope}<select value={settings.scope} onChange={event => { const scope = event.target.value as ReferenceSettings['scope']; if (scope === 'slides') setPositions('1'); setSettings({ ...settings, scope, slides: scope === 'slides' ? [1] : [], element_slide: null, element_id: scope === 'element' ? elements[0]?.id || null : null }) }}><option value="project">{r.wholeProject}</option><option value="slides">{r.slides}</option><option value="element" disabled={!elements.length}>{r.element}</option></select></label>
        {settings.scope === 'slides' && <label>{r.positions}<input value={positions} onChange={event => setPositions(event.target.value)}/></label>}
        {settings.scope === 'element' && <label>{r.element}<select value={settings.element_id || ''} onChange={event => setSettings({ ...settings, element_id: event.target.value })}>{elements.map(e => <option key={e.id} value={e.id}>{e.label}</option>)}</select></label>}
        <label>{r.tags}<input maxLength={480} value={tags} onChange={event => setTags(event.target.value)}/></label>
        <label>{r.comment}<textarea maxLength={2000} value={settings.comment} onChange={event => setSettings({ ...settings, comment: event.target.value })}/></label>
        {(['use_palette', 'use_typography', 'use_layout', 'use_imagery'] as const).map(key => <label className="checkbox-label" key={key}><input type="checkbox" checked={settings[key]} onChange={event => setSettings({ ...settings, [key]: event.target.checked })}/>{r[key === 'use_palette' ? 'palette' : key === 'use_typography' ? 'typography' : key === 'use_layout' ? 'composition' : 'imagery']}</label>)}
        <button type="submit" className="button secondary small">{r.saveReference}</button>
      </fieldset></form></details>
    </> : <>
      <button type="button" className="button secondary small" disabled={locked || !row.text_characters} onClick={() => act(signal => api(`/projects/${project.id}/files/${row.id}/import-source?revision=${project.revision}`, 'POST', undefined, { signal }))}>{r.importSource}</button>
      <details onToggle={event => { if (event.currentTarget.open && text === null) void api<ProjectFile>(`/projects/${project.id}/files/${row.id}`).then(file => setText(file.text || '')).catch(error => setReadError(error.message)) }}><summary>{r.text}</summary><pre>{text}</pre></details>
    </>}
    <div className="reference-card-actions"><button type="button" className="text-button" onClick={() => void download().catch(error => setReadError(error.message))}>{r.original}</button><button type="button" className="text-button danger-text" disabled={locked} onClick={onDelete}>{r.deleteFile}</button></div>
  </article>
}
