import { useQuery } from '@tanstack/react-query'
import { api } from '../api'
import { useText } from '../i18n'
import type { Run,DeckVisualPlan,DeckQualityReport } from '../types'
import { DeckScenario } from './DeckScenario'
import { AssetReport } from './AssetReport'
import type { AssetPlan,ImageTask } from '../types'
import { photoPresets } from './photoFrameLayout'
import { useStudio } from '../store'

interface Report {
  asset_plan?:AssetPlan|null;asset_jobs?:ImageTask[];project_revision?:number;
  deck_visual_plan?:DeckVisualPlan|null;deck_quality_report?:DeckQualityReport|null;
  typography_version?:string|null;typography_fonts?:{warnings:string[];faces:Record<string,{face:string}>}|null;
  composition_version?: string | null;
  composition_report?: { selected: { layout_family: string }; candidate_count: number; score: number; seconds: number }[];
  provider: string; scenes: { kind: string; reason: string; illustration: boolean; image_frame?: string; image_caption?: string }[];
  qa: null | { vision_enabled?: boolean; mock?: boolean; needs_review?: boolean; adjustments: { element_id: string }[]; overflows: { element_id: string }[];
    design_checks?: { solid_color_issues: {slide_id:string;element_id:string;kind:string;ratio:number;minimum:number}[];shared_coverage_repairs?:number[] };
    slides: { position: number; summary: string; issues: { severity: string; description: string }[] }[] }
}
export function VisualReport({ run }: { run: Run }) {
  const t = useText(); const busy = ['queued', 'running'].includes(run.status)
  const language = useStudio(s => s.language)
  const details = useQuery({ queryKey: ['visual-report', run.id, run.status], queryFn: () => api<Report>(`/runs/${run.id}/visual`), refetchInterval: busy ? 3000 : false })
  const report = details.data, qa = report?.qa
  return <details className="generation-plan visual-report"><summary>{t.visualReport}{qa?.needs_review ? ` · ${t.reviewNeeded}` : ''}{report?.provider === 'mock' ? ' · MOCK' : ''}</summary>
    <p className="form-help">{t.visualReportHelp}</p>{details.error && <p role="alert">{details.error.message}</p>}
    {report?.deck_visual_plan&&<DeckScenario plan={report.deck_visual_plan} quality={report.deck_quality_report}/>}
    {report?.asset_plan&&<AssetReport run={run} plan={report.asset_plan} jobs={report.asset_jobs||[]} revision={report.project_revision!}/>}
    {report?.typography_version&&<><p>Adaptive typography {report.typography_version}</p>{report.typography_fonts?.warnings.map(w=><p key={w} className="form-help">{w}</p>)}</>}
    {report?.composition_version && <><p>Composition Engine {report.composition_version}</p><ol>{report.composition_report?.map((row, i) => <li key={i}>{row.selected.layout_family} · {row.candidate_count} {language === 'ru' ? 'кандидатов' : 'candidates'} · {row.score.toFixed(1)} / 100 · {row.seconds.toFixed(2)} s</li>)}</ol></>}
    {report && <ol>{report.scenes.map((scene, i) => <li key={i}><strong>{scene.kind}{scene.illustration && scene.image_frame && ` · ${photoPresets.find(p => p.id === scene.image_frame)?.[language === 'ru' ? 'name_ru' : 'name_en'] || scene.image_frame}`}</strong><p>{scene.reason}</p>{scene.image_caption && <p>{scene.image_caption}</p>}</li>)}</ol>}
    {qa && <><p>{qa.mock ? `MOCK · ${t.mockNote}` : qa.needs_review ? t.reviewNeeded : qa.vision_enabled ? t.noVisibleIssues : t.geometryOnly}</p><p>{t.textFitted}: {new Set(qa.adjustments.map(a => a.element_id)).size}</p>
      {!!qa.overflows.length && <p role="alert">{qa.overflows.length} × text_overflow</p>}
      {qa.design_checks&&<p>{language==='ru'?'Проверка контраста сплошных поверхностей':'Solid-surface contrast check'}: {qa.design_checks.solid_color_issues.length===0?language==='ru'?'замечаний нет':'no issues':qa.design_checks.solid_color_issues.map(i=>`${i.ratio}:1 < ${i.minimum}:1`).join('; ')}</p>}
      {!!qa.design_checks?.shared_coverage_repairs?.length&&<p>{language==='ru'?'Нераспределённые моделью тезисы сохранены в общем блоке. Проверьте слайды:':'Unassigned source bullets were retained in a shared block. Review slides:'} {qa.design_checks.shared_coverage_repairs.join(', ')}</p>}
      <ol>{qa.slides.map(s => <li key={s.position}><strong>{s.position}. {s.summary}</strong>{s.issues.length > 0 && <ul>{s.issues.map((issue, i) => <li key={i}>{issue.severity}: {issue.description}</li>)}</ul>}</li>)}</ol></>}
  </details>
}
