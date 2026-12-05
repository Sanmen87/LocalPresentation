import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../api'
import { useText } from '../i18n'
import type { Run } from '../types'

interface PlanDetails {
  provider: string;
  plan: null | { slide_count: number; count_reason: string; slides: { position: number; title: string; message: string; source_ids: string[] }[];
    coverage: { linked_chunks: number; total_chunks: number; omitted: { source_id: string; reason: string }[]; retained_conflicting_ids?: string[] } };
  metrics: { totals: Record<string, number | null>; retry_count: number };
  source_batches: { mode: string }[];
}

export function GenerationPlan({ run }: { run: Run }) {
  const t = useText(); const [open, setOpen] = useState(false)
  const [selectedSource, setSelectedSource] = useState('')
  const busy = ['queued', 'running'].includes(run.status)
  const details = useQuery({ queryKey: ['generation-plan', run.id, busy], queryFn: () => api<PlanDetails>(`/runs/${run.id}/plan`), enabled: open, refetchInterval: busy && open ? 3000 : false })
  const plan = details.data?.plan; const metrics = details.data?.metrics
  const source = useQuery({ queryKey: ['generation-source', run.id, selectedSource], queryFn: () => api<{ text: string }>(`/runs/${run.id}/source/${selectedSource}`), enabled: !!selectedSource && open })
  return <details className="generation-plan" onToggle={event => setOpen(event.currentTarget.open)}>
    <summary>{t.presentationPlan}{run.planned_slide_count ? ` · ${run.planned_slide_count} ${t.slides}` : ''}</summary>
    {details.isPending ? <p>{t.loading}</p> : details.error ? <p role="alert">{details.error.message}</p> : <>
      {plan ? <><p className="form-help">{t.planHelp}</p><p>{t.linkedSource}: {plan.coverage.linked_chunks} / {plan.coverage.total_chunks} · {t.omittedSource}: {plan.coverage.omitted.length}</p>
        {plan.count_reason !== 'exact' && <p>{t.countReason}: {plan.count_reason}</p>}
        {!!plan.coverage.retained_conflicting_ids?.length && <p className="form-help">{t.retainedSourceNote}: {plan.coverage.retained_conflicting_ids.join(', ')}</p>}
        <ol>{plan.slides.map(slide => <li key={slide.position}><strong>{slide.title}</strong><p>{slide.message}</p><small>{t.sourceText}: </small>{slide.source_ids.map(id => <button key={id} type="button" className="text-button source-link" onClick={() => setSelectedSource(id)}>{id}</button>)}</li>)}</ol>
        {selectedSource && <div className="plan-source"><button className="text-button" onClick={() => setSelectedSource('')}>{t.close} · {selectedSource}</button><pre>{source.isPending ? t.loading : source.error ? source.error.message : source.data?.text}</pre></div>}
        {plan.coverage.omitted.length > 0 && <ul>{plan.coverage.omitted.map(item => <li key={item.source_id}>{item.source_id}: {item.reason}</li>)}</ul>}
      </> : <p>{t.planningInProgress} · {run.analyzed_chunks || 0}</p>}
      {metrics && <div className="plan-metrics"><strong>{t.generationMetrics}</strong><p>{t.inputTokens}: {metrics.totals.prompt_tokens?.toLocaleString() ?? '—'} · {t.outputTokens}: {metrics.totals.completion_tokens?.toLocaleString() ?? '—'} · {t.cachedTokens}: {metrics.totals.cached_prompt_tokens?.toLocaleString() ?? '—'} · {t.retries}: {metrics.retry_count}</p><p className="form-help">{t.metricsHelp}</p></div>}
      {details.data?.source_batches.some(item => item.mode === 'semantic_summary') && <p className="form-help">{t.compressedSourceHelp}</p>}
    </>}
  </details>
}
