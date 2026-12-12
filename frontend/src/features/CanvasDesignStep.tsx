import { useState } from 'react'
import type { Project,DesignSelection,FontFamily } from '../types'
import { FontPicker } from '../components/FontPicker'
import { useStudio } from '../store'

export function CanvasDesignStep({project,disabled,onStart,onBack}:{project:Project;disabled:boolean;onStart:(design:DesignSelection)=>void;onBack:()=>void}){
  const ru=useStudio(s=>s.language)==='ru'
  const [style,setStyle]=useState<'editorial'|'midnight'|'botanical'>(['editorial','midnight','botanical'].includes(project.brief.style)?project.brief.style as 'editorial'|'midnight'|'botanical':'editorial')
  const [heading,setHeading]=useState<FontFamily|null>(project.brief.heading_font||null),[body,setBody]=useState<FontFamily|null>(project.brief.body_font||null)
  const [images,setImages]=useState(!!project.brief.include_images),[design,setDesign]=useState(project.brief.experimental_design||'legacy')
  return <section className="design-step"><h2>{ru?'Оформление страниц':'Page design'}</h2>
    <p>{ru?'Текст останется на выбранной странице. Если он не поместится, потребуется правка текста или другой формат.':'Text stays on its page. If it cannot fit, revise the text or choose another format.'}</p>
    <fieldset disabled={disabled}><label>{ru?'Палитра':'Palette'}<select value={style} onChange={e=>setStyle(e.target.value as typeof style)}><option value="editorial">{ru?'Светлая':'Light'}</option><option value="midnight">{ru?'Тёмная':'Dark'}</option><option value="botanical">{ru?'Ботаника':'Botanical'}</option></select></label>
      <FontPicker label={ru?'Шрифт заголовков':'Heading font'} value={heading||''} inherit={{label:ru?'По умолчанию':'Default',family:'Arial'}} onChange={v=>setHeading(v as FontFamily||null)}/>
      <FontPicker label={ru?'Шрифт текста':'Body font'} value={body||''} inherit={{label:ru?'По умолчанию':'Default',family:'Arial'}} onChange={v=>setBody(v as FontFamily||null)}/>
      <label className="checkbox-label"><input type="checkbox" checked={images} onChange={e=>setImages(e.target.checked)}/>{ru?'Добавить места для иллюстраций':'Add illustration slots'}</label>
      <label>{ru?'Композиция страниц':'Page composition'}<select value={design} onChange={e=>setDesign(e.target.value as typeof design)}><option value="legacy">Classic</option><option value="kimi-editorial-v1">Editorial</option><option value="kimi-rich-v1">Rich · {ru?'эксперимент':'experiment'}</option></select></label>
    </fieldset><div className="workflow-actions"><button className="button secondary" disabled={disabled} onClick={onBack}>{ru?'К тексту':'Back to text'}</button><button className="button primary" disabled={disabled} onClick={()=>onStart({style,heading_font:heading,body_font:body,include_images:images,semantic_design:false,composition_engine:'v2',typography_engine:'v2',art_direction_engine:'legacy',experimental_design:design,deck_director:'legacy'})}>{ru?'Создать страницы':'Create pages'}</button></div>
  </section>
}
