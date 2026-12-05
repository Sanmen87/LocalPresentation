import type { DesignSelection } from '../types'
import { useStudio } from '../store'
const styles={editorial:'Редакционный',corporate:'Корпоративный',technical:'Технический',educational:'Образовательный',minimal:'Минимализм',marketing:'Маркетинг'} as const
export function ArtDirectionOptions({value,onChange}:{value:DesignSelection;onChange:(v:DesignSelection)=>void}) {
 const ru=useStudio(s=>s.language)==='ru'
 return <div><label className="checkbox-label"><input type="checkbox" checked={value.art_direction_engine==='v1'} onChange={e=>onChange({...value,deck_director:e.target.checked?value.deck_director:'legacy',director_locks:e.target.checked?value.director_locks:{},art_direction_engine:e.target.checked?'v1':'legacy'})}/>{ru?'Художественное направление':'Art direction'}</label><p className="form-help">{ru?'Разные способы представления процессов, сравнений и тезисов. Выбранные цвета и шрифты сохраняются.':'Visual grammar for processes, comparisons and statements; selected colors and fonts are retained.'}</p>{value.art_direction_engine==='v1'&&<label>{ru?'Художественный стиль':'Artistic style'}<select value={value.art_direction_style||'educational'} onChange={e=>onChange({...value,art_direction_style:e.target.value as DesignSelection['art_direction_style']})}>{Object.entries(styles).map(([k,v])=><option key={k} value={k}>{ru?v:k}</option>)}</select></label>}</div>
}
