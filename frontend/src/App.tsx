import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CheckCircle2, ChevronLeft, Circle, FolderOpen, Layers3, Loader2, LockKeyhole, Moon, Plus, Search, Settings2, ShieldCheck, Sparkles, Square, Sun, Trash2, RotateCcw, BookOpen, X } from 'lucide-react'
import { api, ApiError, authHeaders, download } from './api'
import { useText } from './i18n'
import { useStudio } from './store'
import { BriefForm } from './components/BriefForm'
import { Modal } from './components/Modal'
import { TemplateLibrary } from './features/TemplateLibrary'
import { VisualReport } from './features/VisualReport'
import { GenerationPlan } from './features/GenerationPlan'
import { ReferenceManager } from './features/ReferenceManager'
import { PresentationEditor } from './features/PresentationEditor'
import { ProjectCover } from './components/ProjectCover'
import { GpuTelemetry } from './features/GpuTelemetry'
import './features/workflow.css'
import { TextReview } from './features/TextReview'
import { DesignStep } from './features/DesignStep'
import { useWorkflowText } from './features/workflowText'
import type { Brief, DesignSelection, DesignTemplate, Presentation, Project, Run, System } from './types'

const requestedCount = (brief: Brief) => brief.slide_count_mode === 'auto' ? `${brief.min_slides ?? 1}–${brief.max_slides ?? 100}` : `${brief.slide_count_mode === 'target' ? '≈' : ''}${brief.slide_count}`

const active = (run?: Run) => !!run && ['queued', 'running', 'awaiting_selection'].includes(run.status)

export function App() {
  const t = useText(); const studio = useStudio(); const client = useQueryClient()
  const [libraryOpen, setLibraryOpen] = useState(false); const [createPreset, setCreatePreset] = useState<Brief | undefined>()
  const templates = useQuery({ queryKey: ['templates'], queryFn: () => api<DesignTemplate[]>('/templates') })
  const [creating, setCreating] = useState(false); const [error, setError] = useState('')
  const [trash, setTrash] = useState(false); const [deleting, setDeleting] = useState<Project | null>(null)
  const [search, setSearch] = useState(''); const [token, setToken] = useState('')
  const projects = useQuery({ queryKey: ['projects', trash], queryFn: () => api<Project[]>(`/projects?trashed=${trash}`) })
  const activeCount = trash ? client.getQueryData<Project[]>(['projects', false])?.length : projects.data?.length
  const remove = useMutation({ mutationFn: (project: Project) => api<{ cleanup_pending?: boolean }>(`/projects/${project.id}${project.deleted_at ? '/permanent' : ''}?revision=${project.revision}`, 'DELETE'),
    onSuccess: result => { setDeleting(null); client.invalidateQueries({ queryKey: ['projects'] }); if (result.cleanup_pending) setError(t.cleanupPending) }, onError: err => setError(err.message),
  })
  const restore = useMutation({ mutationFn: (project: Project) => api(`/projects/${project.id}/restore?revision=${project.revision}`, 'POST'),
    onSuccess: () => client.invalidateQueries({ queryKey: ['projects'] }), onError: err => setError(err.message),
  })
  function navigate(trashed: boolean) { studio.selectProject(null); if (!useStudio.getState().projectId) { setTrash(trashed); setSearch('') } }
  const system = useQuery({ queryKey: ['system'], queryFn: () => api<System>('/system'), refetchInterval: 10000 })
  const create = useMutation({ mutationFn: (brief: Brief) => api<Project>('/projects', 'POST', brief),
    onSuccess: project => { setCreating(false); setCreatePreset(undefined); studio.selectProject(project.id); client.invalidateQueries({ queryKey: ['projects'] }) },
    onError: err => setError(err.message),
  })
  const demo = useMutation({ mutationFn: async () => {
    const project = await api<Project>('/projects', 'POST', { name: t.demoName, topic: t.demoTopic, audience: t.demoAudience, slide_count: 6, language: studio.language, style: 'editorial' })
    studio.selectProject(project.id)
    await api(`/projects/${project.id}/storyboard/generate`, 'POST', { revision: project.revision })
    return project
  }, onSuccess: project => { client.invalidateQueries({ queryKey: ['projects'] }); client.invalidateQueries({ queryKey: ['runs', project.id] }) }, onError: err => setError(err.message) })
  useEffect(() => { document.documentElement.dataset.theme = studio.theme; document.documentElement.lang = studio.language }, [studio.theme, studio.language])
  const date = (value: string) => new Date(value).toLocaleDateString(studio.language, { day: 'numeric', month: 'short' })
  const unauthorized = [projects.error, system.error].some(err => err instanceof ApiError && err.status === 401)
  const visible = projects.data?.filter(project => `${project.brief.name} ${project.brief.topic}`.toLowerCase().includes(search.toLowerCase()))

  return <div className={`app-shell ${studio.projectId ? 'project-open' : ''}`}>
    <aside className="sidebar">
      <button className="brand" onClick={() => navigate(false)} aria-label="Local Presentation Studio"><span className="brand-mark"><span/><span/><span/></span><span>Presentation<span className="brand-subtitle">STUDIO · LOCAL</span></span></button>
      <p className="nav-caption">{t.workspace}</p>
      <button className={`nav-item ${!studio.projectId && !trash ? 'active' : ''}`} onClick={() => navigate(false)}><FolderOpen size={19}/>{t.projects}<span className="nav-count">{activeCount ?? 0}</span></button>
      <button className={`nav-item ${!studio.projectId && trash ? 'active' : ''}`} onClick={() => navigate(true)}><Trash2 size={19}/>{t.trash}</button>
      <button className="nav-item" onClick={() => setLibraryOpen(true)}><BookOpen size={19}/>{t.templates}</button>
      <button className="sidebar-create" onClick={() => setCreating(true)}><Plus size={18}/>{t.newProject}</button>
      <div className="sidebar-bottom"><div className="privacy-mini"><ShieldCheck size={18}/><span>{t.local}</span></div><div className="sidebar-tools">
        <span className="version">v0.1.0</span><button className="text-button language-button" onClick={studio.toggleLanguage} aria-label={t.language}>{studio.language.toUpperCase()}</button><button className="icon-button" onClick={studio.toggleTheme} aria-label={t.theme}>{studio.theme === 'light' ? <Moon size={18}/> : <Sun size={18}/>}</button>
      </div></div>
    </aside>
    <main className="main-shell">
      <header className="topbar"><div className="breadcrumb"><span>{t.dashboard}</span><span className="breadcrumb-divider">/</span><span>{studio.projectId ? t.workspace : trash ? t.trash : t.projects}</span></div>
        <span className={`mode-badge ${system.data?.mock ? 'mock' : ''}`}><span className="status-dot"/>{system.data?.mock ? 'MOCK' : system.data?.provider === 'lmstudio' ? 'LM STUDIO' : system.data?.provider === 'ollama' ? 'OLLAMA' : 'LOCAL'}<span className="mode-label">{system.data?.mock ? (studio.language === 'ru' ? 'деморежим' : 'demo mode') : system.data?.provider_status?.connected === false ? t.providerOffline : 'on-device'}</span></span>
      </header>
      {unauthorized ? <div className="auth-panel"><LockKeyhole size={32}/><h1>{t.tokenTitle}</h1><p>{t.tokenText}</p><form onSubmit={event => { event.preventDefault(); sessionStorage.setItem('lps-token', token); client.resetQueries(); }}><label>{t.token}<input type="password" required value={token} onChange={event => setToken(event.target.value)}/></label><button className="button primary">{t.connect}</button></form></div> :
      studio.projectId ? <Workspace key={studio.projectId} projectId={studio.projectId} system={system.data} onError={setError}/> :
      <div className="dashboard">
        {!trash && <section className="welcome"><div className="welcome-copy"><div className="eyebrow"><span/>{t.subtitle}</div><h1>{t.heading}</h1><p>{t.intro}</p><div className="welcome-actions"><button className="button primary" onClick={() => setCreating(true)}><Plus size={18}/>{t.create}</button><button className="button quiet" onClick={() => demo.mutate()} disabled={demo.isPending}>{demo.isPending ? <Loader2 className="spin" size={17}/> : <Layers3 size={18}/>} {t.demo}</button></div></div>
          <div className="hero-art" aria-hidden="true"><div className="art-slide art-back"><span/><span/><span/></div><div className="art-slide art-front"><div className="art-label">LOCAL IDEAS, BIG IMPACT.</div><div className="art-title">Make room<br/>for your ideas.</div><div className="art-pill"/><div className="art-orbit"/><div className="art-footer">PRESENTATION STUDIO</div></div><div className="art-chip"><Sparkles size={16}/> Made on your device</div></div>
        </section>}
        <div className="dashboard-columns"><section className="projects-section"><div className="section-heading"><h2>{trash ? t.trash : t.recent}<span>{projects.data?.length || 0}</span></h2><label className="search-box"><Search size={17}/><input aria-label={t.search} placeholder={t.search} value={search} onChange={event => setSearch(event.target.value)}/></label></div>
          {projects.isPending ? <div className="loading"><Loader2 className="spin"/>{t.loading}</div> : projects.isError ? <div className="error-panel" role="alert"><p>{projects.error.message}</p><button className="button secondary" onClick={() => projects.refetch()}>{t.retry}</button></div> :
          visible?.length ? <div className="project-grid">{visible.map(project => <article key={project.id} className="project-card"><button className="project-open-button" disabled={trash} onClick={() => studio.selectProject(project.id)}>
            <ProjectCover project={project}/>
            <div className="project-card-info"><h3>{project.brief.name}</h3><div><span>{project.has_presentation ? `${project.slide_count} ${t.slides}` : t.draft}</span><span>{t.edited} {date(project.updated_at)}</span></div></div>
          </button><div className="project-card-actions">{trash ? <><button className="text-button" disabled={restore.isPending} onClick={() => restore.mutate(project)}><RotateCcw size={15}/>{t.restore}</button><button className="text-button danger-text" aria-label={`${t.deleteForever}: ${project.brief.name}`} onClick={() => setDeleting(project)}><Trash2 size={15}/>{t.deleteForever}</button></> : <button className="text-button" onClick={() => setDeleting(project)} aria-label={`${t.deleteProject}: ${project.brief.name}`}><Trash2 size={15}/>{t.deleteProject}</button>}</div></article>)}</div> : <div className="empty-projects"><div className="empty-icon"><Layers3 size={28}/></div><h3>{search ? t.noResults : trash ? t.trashEmpty : t.emptyTitle}</h3>{!search && !trash && <><p>{t.emptyText}</p><button className="button secondary" onClick={() => setCreating(true)}><Plus size={16}/>{t.newProject}</button></>}</div>}
          {trash && <p className="inspector-hint">{t.trashNote}</p>}<div className="roadmap-note"><Layers3 size={20}/><div><strong>{t.roadmap}</strong><p>{t.roadmapText}</p></div><span>{t.phaseLabel}</span></div>
        </section><aside className="dashboard-right"><section className="resource-card"><div className="resource-heading"><div><h2>{t.resources}</h2><p>{t.resourcesNote}</p></div><span className="local-chip">LOCAL</span></div>
          {system.data ? <><div className="resource-line"><span>{t.ram}</span><strong>{(system.data.ram_used_bytes / 2 ** 30).toFixed(1)} / {(system.data.ram_total_bytes / 2 ** 30).toFixed(0)} GB</strong></div><div className="meter"><span style={{ width: `${system.data.ram_percent}%` }}/></div><div className="resource-line cpu-line"><span>{t.cpu}</span><strong>{Math.round(system.data.cpu_percent)}%</strong></div><div className="meter"><span style={{ width: `${system.data.cpu_percent}%` }}/></div><div className="provider-detail"><span className="status-dot"/><div><strong>{system.data.mock ? t.mock : system.data.provider === 'lmstudio' ? t.lmstudio : t.ollama}</strong><p>{system.data.mock ? t.mockNote : system.data.model || t.noModel}</p>{system.data.provider_status?.vision && <p>{t.visionReady}</p>}{system.data.provider_status?.error && <p role="status">{system.data.provider_status.error}</p>}</div></div></> : <p className="muted">{system.error?.message || t.loading}</p>}
        {system.data && <GpuTelemetry value={system.data}/>}</section><section className="privacy-card"><div className="privacy-art"><LockKeyhole size={27}/></div><h3>{t.privacyTitle}</h3><p>{t.privacyText}</p><span>LOCAL BY DESIGN</span></section></aside></div>
        <footer className="dashboard-footer"><span>Local Presentation Studio</span><span>{t.phase}</span></footer>
      </div>}
    </main>
    <Modal open={!!deleting} onOpenChange={open => { if (!open && !remove.isPending) setDeleting(null) }} title={`${deleting?.deleted_at ? t.permanentTitle : t.deleteProject}: ${deleting?.brief.name || ''}`} description={deleting?.deleted_at ? t.permanentDescription : t.trashDescription}><div className="confirm-actions"><button className="button secondary" disabled={remove.isPending} onClick={() => setDeleting(null)}>{t.cancel}</button><button className="button primary" disabled={remove.isPending} onClick={() => deleting && remove.mutate(deleting)}>{remove.isPending && <Loader2 className="spin" size={16}/>} {deleting?.deleted_at ? t.deleteForever : t.moveToTrash}</button></div></Modal>
    <TemplateLibrary open={libraryOpen} onClose={() => setLibraryOpen(false)} templates={templates.data || []} loading={templates.isPending} error={templates.error?.message} onError={setError} onCreateDesign={() => { setLibraryOpen(false); setCreatePreset({ name: '', topic: '', audience: '', slide_count: 6, language: studio.language, style: 'editorial', design_prompt: '', include_images: true }); setCreating(true) }} onUse={(template, tint, variant) => { setLibraryOpen(false); setCreatePreset({ name: '', topic: '', audience: '', slide_count: 6, language: studio.language, style: 'template', template_id: template.id, template_tint: tint, template_variant: variant, include_images: template.supports_images }); setCreating(true) }}/><Modal open={creating} onOpenChange={open => { setCreating(open); if (!open) setCreatePreset(undefined) }} title={t.newPresentation}><BriefForm contentOnly allowCanvasChange system={system.data} initial={createPreset} templates={templates.data || []} onSubmit={brief => create.mutate(brief)} pending={create.isPending} submitLabel={t.create}/></Modal>
    {error && <div className="toast" role="alert"><div><strong>{t.error}</strong><p>{error}</p></div><button className="icon-button" aria-label={t.close} onClick={() => setError('')}><X size={18}/></button></div>}
  </div>
}

function Workspace({ projectId, system, onError }: { projectId: string; system?: System; onError: (message: string) => void }) {
  const t = useText(); const client = useQueryClient(); const home = useStudio(state => state.selectProject)
  const setUnsaved = useStudio(state => state.setUnsaved)
  const w = useWorkflowText()
  const [step, setStep] = useState<'text' | 'design' | 'slides' | null>(null)
  const [reviewDirty, setReviewDirty] = useState(false)
  const [settings, setSettings] = useState(false); const [confirmGenerate, setConfirmGenerate] = useState(false)
  const [filesOpen, setFilesOpen] = useState(false)
  const [draft, setDraft] = useState<Presentation | null>(null); const [dirty, setDirty] = useState(false)
  const [exporting, setExporting] = useState('')
  const [assetPending, setAssetPending] = useState(false)
  const templates = useQuery({ queryKey: ['templates'], queryFn: () => api<DesignTemplate[]>('/templates') })
  const project = useQuery({ queryKey: ['project', projectId], queryFn: () => api<Project>(`/projects/${projectId}`) })
  const runs = useQuery({ queryKey: ['runs', projectId], queryFn: () => api<Run[]>(`/projects/${projectId}/runs`), refetchInterval: query => active(query.state.data?.[0]) ? 1500 : false })
  const currentRun = runs.data?.[0]; const busy = active(currentRun)
  const generationStages: Run['stage'][] = currentRun?.workflow === 'text' ? ['outline'] : currentRun?.workflow === 'design' ? project.data?.brief.style === 'custom' ? currentRun.has_visual ? ['design', 'visual', 'compose', 'qa', 'render'] : ['design', 'compose', 'render'] : currentRun.has_visual ? ['visual', 'compose', 'qa', 'render'] : ['compose', 'render'] : project.data?.brief.style === 'custom' ? ['outline', 'design', 'compose', 'render'] : ['outline', 'compose', 'render']
  if (currentRun?.has_planning && currentRun.workflow !== 'design') generationStages.unshift('plan')
  if (currentRun?.has_composition) generationStages.splice(generationStages.indexOf('compose'), 0, 'composition')
  if (currentRun?.has_visual_assets) generationStages.splice(generationStages.indexOf('qa'),0,'asset_plan','assets','media_compose')
  if (currentRun?.has_deck_director) generationStages.splice(generationStages.indexOf('visual'),0,'deck_visual')
  const phase = step || (project.data?.storyboard ? project.data.storyboard.status === 'designed' ? 'slides' : project.data.storyboard.status === 'approved' ? 'design' : 'text' : project.data?.presentation ? 'slides' : 'text')
  useEffect(() => {
    setUnsaved(dirty || reviewDirty)
    const warn = (event: BeforeUnloadEvent) => { event.preventDefault(); event.returnValue = '' }
    if (dirty || reviewDirty) window.addEventListener('beforeunload', warn)
    return () => { window.removeEventListener('beforeunload', warn); setUnsaved(false) }
  }, [dirty, reviewDirty, setUnsaved])
  const refresh = () => { client.invalidateQueries({ queryKey: ['project', projectId] }); client.invalidateQueries({ queryKey: ['runs', projectId] }); client.invalidateQueries({ queryKey: ['projects'] }) }
  useEffect(() => { if (project.data) { setDraft(project.data.presentation ? structuredClone(project.data.presentation) : null); setDirty(false) } }, [project.data?.revision, project.data?.id])
  useEffect(() => { if (currentRun?.status === 'completed') { client.invalidateQueries({ queryKey: ['project', projectId] }); client.invalidateQueries({ queryKey: ['projects'] }) } }, [currentRun?.id, currentRun?.status, client, projectId])
  useEffect(() => {
    if (!currentRun || !active(currentRun)) return
    const controller = new AbortController()
    async function listen() {
      const response = await fetch(`/api/runs/${currentRun!.id}/events`, { headers: authHeaders(), signal: controller.signal })
      if (!response.ok || !response.body) return
      const reader = response.body.getReader(); const decoder = new TextDecoder(); let buffer = ''
      while (true) {
        const { done, value } = await reader.read(); if (done) break
        buffer += decoder.decode(value, { stream: true })
        let boundary: number
        while ((boundary = buffer.indexOf('\n\n')) >= 0) {
          const block = buffer.slice(0, boundary); buffer = buffer.slice(boundary + 2)
          const line = block.split('\n').find(line => line.startsWith('data: '))
          if (line) { const run = JSON.parse(line.slice(6)) as Run; client.setQueryData<Run[]>(['runs', projectId], previous => previous?.map(item => item.id === run.id ? run : item) || [run]) }
        }
      }
    }
    listen().catch(() => { /* Polling retains progress if the stream disconnects. */ })
    return () => controller.abort()
  }, [currentRun?.id, busy, client, projectId])
  const generate = useMutation({ mutationFn: () => api<Run>(`/projects/${projectId}/storyboard/generate`, 'POST', { revision: project.data!.revision }), onSuccess: run => { setStep('text'); setConfirmGenerate(false); client.setQueryData<Run[]>(['runs', projectId], previous => [run, ...(previous || [])]); refresh() }, onError: err => onError(err.message) })
  const startDesign = useMutation({ mutationFn: (design: DesignSelection) => api<Run>(`/projects/${projectId}/design`, 'POST', { revision: project.data!.revision, design }), onSuccess: run => { setStep('design'); client.setQueryData<Run[]>(['runs', projectId], previous => [run, ...(previous || [])]); refresh() }, onError: err => onError(err.message) })
  useEffect(() => { if (currentRun?.status === 'completed' && currentRun.workflow === 'design') setStep('slides') }, [currentRun?.id, currentRun?.status])
  const save = useMutation({ mutationFn: () => api<Project>(`/projects/${projectId}/presentation`, 'PUT', { revision: project.data!.revision, presentation: draft }), onSuccess: result => { client.setQueryData(['project', projectId], result); setDirty(false); client.invalidateQueries({ queryKey: ['projects'] }) }, onError: err => onError(err.message) })
  const briefSave = useMutation({ mutationFn: (brief: Brief) => api<Project>(`/projects/${projectId}/brief`, 'PUT', { ...brief, revision: project.data!.revision }), onSuccess: result => { client.setQueryData(['project', projectId], result); setSettings(false); refresh() }, onError: err => onError(err.message) })
  const runAction = useMutation({ mutationFn: ({ id, action }: { id: string; action: string }) => api(`/runs/${id}/${action}`, 'POST'), onSuccess: refresh, onError: err => onError(err.message) })
  async function doExport(format: string) { setExporting(format); try { await download(projectId, format) } catch (err) { onError((err as Error).message) } finally { setExporting('') } }
  if (project.isPending) return <div className="loading"><Loader2 className="spin"/>{t.loading}</div>
  if (project.isError) return <div className="error-panel"><h2>{t.missing}</h2><p>{project.error.message}</p><button className="button secondary" onClick={() => home(null)}>{t.back}</button></div>
  return <div className="workspace">
    <section className="project-header"><div><button className="back-link" onClick={() => home(null)}><ChevronLeft size={16}/>{t.back}</button><h1>{project.data!.brief.name}</h1><p className={dirty ? 'unsaved' : 'save-state'}>{dirty ? <Circle size={12}/> : <CheckCircle2 size={14}/>} {dirty ? t.unsaved : t.saved}</p></div><div className="project-actions">
      <button className="button secondary" onClick={() => setSettings(true)} disabled={busy || dirty || reviewDirty || assetPending}><Settings2 size={16}/>{t.settings}</button>
      <button className="button secondary" onClick={() => setFilesOpen(true)} disabled={dirty || reviewDirty || assetPending}><BookOpen size={16}/>{t.filesAndReferences}</button>
      <button className="button primary" onClick={() => draft || project.data!.storyboard ? setConfirmGenerate(true) : generate.mutate()} disabled={busy || dirty || reviewDirty || assetPending || generate.isPending}>{busy ? <Loader2 className="spin" size={16}/> : <Sparkles size={16}/>} {busy ? t.generating : draft || project.data!.storyboard ? w.regenerateText : w.generateText}</button>
    </div></section>
    <nav className="workflow-steps" aria-label={w.slides}>{(['text', 'design', 'slides'] as const).map((s, i) => <button key={s} aria-current={phase === s ? 'step' : undefined} disabled={busy || dirty || reviewDirty || assetPending || (s === 'design' && (!project.data!.storyboard || project.data!.storyboard.status === 'draft')) || (s === 'slides' && !draft)} onClick={() => setStep(s)}><span>{i + 1}</span>{w[s]}</button>)}</nav>
    {system?.mock && <div className="mock-banner"><span>MOCK</span><p>{t.mockNote}</p></div>}
    {system?.release_warning && <div className="error-panel" role="status">{system.release_warning}</div>}
    {runs.error && <div className="error-panel" role="alert">{runs.error.message}<button className="text-button" onClick={() => runs.refetch()}>{t.retry}</button></div>}
    {currentRun && <section className={`pipeline-bar status-${currentRun.status}`} aria-live="polite"><div className="pipeline-title"><span>{t.pipeline}</span><strong>{t[currentRun.status]} {busy ? `${currentRun.progress}%` : ''}</strong>{busy && currentRun.stage === 'outline' && <span>{t.completedSlides}: {currentRun.completed_slides || 0} / {currentRun.planned_slide_count || project.data!.brief.slide_count}</span>}</div><div className="pipeline-stages">{generationStages.map((stage, index) => {
      const done = currentRun.status === 'completed' || currentRun.progress >= Math.floor((index + 1) / generationStages.length * 100)
      return <div key={stage} className={done ? 'done' : currentRun.stage === stage && busy ? 'current' : ''}>{done ? <CheckCircle2 size={16}/> : currentRun.stage === stage && busy ? <Loader2 className="spin" size={16}/> : <Circle size={16}/>}<span>{t[stage]}</span></div>
    })}</div><div className="pipeline-controls">{busy ? <button className="text-button" disabled={runAction.isPending} onClick={() => runAction.mutate({ id: currentRun.id, action: 'cancel' })}><Square size={13}/>{t.stop}</button> : ['failed', 'cancelled', 'interrupted'].includes(currentRun.status) && <button className="button secondary small" disabled={runAction.isPending} onClick={() => runAction.mutate({ id: currentRun.id, action: 'resume' })}>{t.resume}</button>}</div>{currentRun.error && <p className="pipeline-error" role="alert">{currentRun.error}</p>}</section>}
    {currentRun?.has_visual && <VisualReport key={`visual-${currentRun.id}`} run={currentRun}/>}
    {currentRun?.has_planning && <GenerationPlan key={`plan-${currentRun.id}`} run={currentRun}/>}
    {phase === 'text' && project.data!.storyboard ? <TextReview project={project.data!} disabled={busy} onApproved={() => setStep('design')} onDirty={setReviewDirty} onPending={setAssetPending} onError={onError}/> : phase === 'design' && project.data!.storyboard ? <DesignStep key={`design-${project.data!.storyboard.source_run_id}`} project={project.data!} disabled={busy || startDesign.isPending || assetPending} onStart={design => startDesign.mutate(design)} onBack={() => setStep('text')} onError={onError}/> : phase === 'slides' && draft ? <PresentationEditor projectId={projectId} revision={project.data!.revision} value={draft} busy={busy} saving={save.isPending} dirty={dirty}
      onChange={next => { setDraft(next); setDirty(JSON.stringify(next) !== JSON.stringify(project.data!.presentation)) }}
      onSave={() => save.mutate()} onDiscard={() => { setDraft(structuredClone(project.data!.presentation)); setDirty(false) }}
      onExport={doExport} exporting={exporting} pdfAvailable={!!system?.pdf_available} onError={onError} onUploading={setAssetPending}/> : <section className="start-generation"><div className="empty-icon"><Layers3 size={32}/></div><h2>{w.text}</h2><p>{w.textHelp}</p><blockquote>{project.data!.brief.topic}</blockquote><div className="brief-facts"><span>{requestedCount(project.data!.brief)} {t.slides}</span><span>{project.data!.brief.audience}</span></div><button className="button primary" disabled={busy || generate.isPending} onClick={() => generate.mutate()}><Sparkles size={17}/>{busy ? t.generating : w.generateText}</button></section>}
    {!!runs.data?.length && <details className="run-history"><summary>{t.history}<span>{runs.data.length}</span></summary>{runs.data.map(run => <div key={run.id}><span>{new Date(run.created_at).toLocaleString()}</span><span>{run.provider.toUpperCase()}</span><span>{t[run.status]}</span><code>{run.id.slice(0, 8)}</code></div>)}</details>}
    <Modal open={settings} onOpenChange={setSettings} title={t.settings}><BriefForm contentOnly system={system} initial={project.data!.brief} templates={templates.data || []} templateName={project.data!.template_name} onSubmit={brief => briefSave.mutate(brief)} pending={briefSave.isPending} submitLabel={t.save}/></Modal>
    <ReferenceManager open={filesOpen} onClose={() => setFilesOpen(false)} project={project.data!} disabled={busy || dirty} system={system} onPending={setAssetPending}/>
    <Modal open={confirmGenerate} onOpenChange={setConfirmGenerate} title={w.regenerateText} description={w.replaceTextHelp}><div className="confirm-actions"><button className="button secondary" onClick={() => setConfirmGenerate(false)}>{t.cancel}</button><button className="button primary" onClick={() => generate.mutate()} disabled={generate.isPending}>{w.regenerateText}</button></div></Modal>
  </div>
}
