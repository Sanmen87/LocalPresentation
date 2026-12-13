import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../api'
import { useStudio } from '../store'
import type { DesignTemplate, DesignSelection } from '../types'

export function InstallProfessional({onError,done}:{onError:(message:string)=>void; done?:()=>void}) {
  const ru=useStudio(s=>s.language)==='ru'
  const client=useQueryClient()
  const install=useMutation({mutationFn:()=>api<DesignTemplate[]>('/templates/professional','POST',{}),
    onSuccess:async()=>{await client.invalidateQueries({queryKey:['templates']});done?.()},
    onError:e=>onError(e.message)})
  return <button type="button" className="button secondary small" disabled={install.isPending} onClick={()=>install.mutate()}>
    {install.isPending?'…':ru?'Добавить коллекцию Professional':'Add Professional collection'}
  </button>
}

export function Profile({row}:{row:DesignTemplate}) {
  const p=row.professional
  const ru=useStudio(s=>s.language)==='ru'
  if(!p)return null
  return <details><summary>Professional 2.0 · {ru?'Компоненты и иллюстрации':'Components & artwork'}</summary>
    <p>{p.concept}</p>
    <p>{p.art.medium} · {p.art.lighting} · {p.art.texture} · {p.art.angle}</p>
    {p.recipes.map(r=><div key={r.role}><strong>{r.role}</strong> · {r.layouts.join(' / ')} · {r.treatments.join(' / ')} · {r.role==='media'?r.placement:r.motifs.join(' / ')}</div>)}
  </details>
}

export function selectProfessional(value:DesignSelection,row:DesignTemplate):DesignSelection {
  return {...value,style:'template',template_id:row.id,template_tint:null,template_variant:null,
    composition_engine:'legacy',typography_engine:'legacy',art_direction_engine:'legacy',experimental_design:'legacy',
    deck_director:'legacy',asset_settings:undefined,director_locks:{},layout_choices:{},vision_review:false,
    heading_font:null,body_font:null,typography_scale:1}
}

export function recommend(rows:DesignTemplate[],content:string) {
  const terms:Record<string,RegExp>={
    phase:/нейро|цифров|датчик|вычисл|програм|алгоритм|робот|digital|sensor|compute/gi,
    north:/бизнес|продаж|управлен|проект|бюджет|выручк|компан|пилот|sales|strategy|business/gi,
    atelier:/материал|интерьер|архитектур|ремесл|ювелир|пространств|atelier|interior/gi,
    press:/бренд|творч|плакат|маркетинг|студи|фестивал|постер|brand|creative|workshop/gi,
    'field-notes':/учеб|лекци|исслед|данн|наук|метод|наблюден|research|study|data/gi
  }
  return rows.filter(r=>r.professional).map(row=>{
    const re=terms[row.professional!.key]
    return {row,score:re instanceof RegExp?(content.match(re)?.length||0):0}
  }).sort((a,b)=>b.score-a.score||a.row.name.localeCompare(b.row.name))[0]?.row
}
