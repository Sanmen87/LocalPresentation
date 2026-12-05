import { useQuery } from '@tanstack/react-query'
import { api } from '../api'
import { useStudio } from '../store'
import type { DesignSelection,TypographyProfile } from '../types'

const names={corporate:['Корпоративный','Corporate'],editorial:['Редакционный','Editorial'],educational:['Образовательный','Educational'],technological:['Технологический','Technological'],minimal:['Минимализм','Minimal'],marketing:['Маркетинг','Marketing']}
export function TypographyOptions({value,onChange}:{value:DesignSelection;onChange:(v:DesignSelection)=>void}) {
  const ru=useStudio(s=>s.language)==='ru',enabled=value.typography_engine==='v2'
  const catalog=useQuery({queryKey:['typography-catalog'],queryFn:()=>api<{local_faces:{requested_family:string;family?:string;substitution?:boolean;available:boolean}[]}>('/typography'),enabled})
  return <div><label className="checkbox-label"><input type="checkbox" checked={enabled} onChange={e=>onChange({...value,deck_director:e.target.checked?value.deck_director:'legacy',director_locks:e.target.checked?value.director_locks:{},typography_engine:e.target.checked?'v2':'legacy',art_direction_engine:e.target.checked?value.art_direction_engine:'legacy'})}/>{ru?'Адаптивная типографика и иерархия':'Adaptive typography and hierarchy'}</label>
    <p className="form-help">{ru?'Крупные акценты, размеры по содержимому и встроенные локальные начертания. Текст сохраняется.':'Large focal text, content-sized containers and embedded local faces. Text is preserved.'}</p>
    {enabled&&<><label>{ru?'Типографический профиль':'Typography profile'}<select value={value.typography_profile||'educational'} onChange={e=>onChange({...value,typography_profile:e.target.value as TypographyProfile})}>{Object.entries(names).map(([k,n])=><option key={k} value={k}>{n[ru?0:1]}</option>)}</select></label>
      {catalog.error&&<p role="alert">{catalog.error.message}</p>}
      {!!catalog.data?.local_faces.some(f=>f.substitution||!f.available)&&<details><summary>{ru?'Локальные шрифты экспорта':'Local export fonts'}</summary>{catalog.data.local_faces.map(f=><p key={f.requested_family}>{f.requested_family}: {f.available?f.family:ru?'недоступен — загрузите файл':'unavailable — upload a file'}{f.substitution&&' · '+(ru?'будет явно встроена локальная замена':'explicit embedded local substitute')}</p>)}</details>}
    </>}
  </div>
}
