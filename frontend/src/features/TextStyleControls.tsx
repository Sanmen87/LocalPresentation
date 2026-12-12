import { useState } from 'react'
import { useStudio } from '../store'
import { markedStyle } from './typography'
import type { Element,TypographyRole } from '../types'

const roles:TypographyRole[]=['display','hero_statement','cover_title','slide_title','section_title','card_title','lead','body_large','body','supporting_text','caption','eyebrow','quote','metric','call_to_action','footer']
const labels=['Крупный акцент','Главный тезис','Название презентации','Заголовок слайда','Заголовок раздела','Заголовок карточки','Вводный текст','Крупный основной текст','Основной текст','Пояснение','Подпись','Надзаголовок','Цитата','Цифра','Призыв к действию','Колонтитул']
export function TextStyleControls({element,accent,onChange,onError,settings,minimum=16,maximum=100}:{element:Element;accent:string;onChange:(patch:Partial<Element>)=>void;onError:(message:string)=>void;settings?:Record<string,{preferred:number;line_height:number}>;minimum?:number;maximum?:number}) {
  const ru=useStudio(s=>s.language)==='ru',[quote,setQuote]=useState('')
  const style=element.text_style||{version:'2.0' as const,role:'body' as const,dominant:false,spans:[]}
  return <><label>{ru?'Назначение текста':'Text role'}<select value={style.role} onChange={e=>{const role=e.target.value as TypographyRole,rule=settings?.[role];onChange({text_style:{...style,role},...(rule?{font_size:Math.max(minimum,Math.min(maximum,rule.preferred)),line_height:rule.line_height}:{})})}}>{roles.map((r,i)=><option key={r} value={r}>{ru?labels[i]:r.replaceAll('_',' ')}</option>)}</select></label>
    <label className="checkbox-label"><input type="checkbox" checked={style.dominant} onChange={e=>onChange({text_style:{...style,dominant:e.target.checked}})}/>{ru?'Главный текстовый акцент':'Dominant text'}</label>
    <label>{ru?'Фрагмент для выделения':'Highlight existing text'}<input value={quote} onChange={e=>setQuote(e.target.value)}/></label>
    <button className="button secondary" type="button" disabled={!quote} onClick={()=>{try{onChange({text_style:markedStyle(element,quote,accent)})}catch(e){onError((e as Error).message)}}}>{ru?'Выделить фрагмент':'Highlight fragment'}</button>
    {!!style.spans.length&&<button className="text-button" type="button" onClick={()=>onChange({text_style:{...style,spans:[]}})}>{ru?'Убрать выделение':'Clear highlight'}</button>}
  </>
}
