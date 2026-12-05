import { useState } from 'react'
import { useStudio } from '../store'
import type { BlockEffects, Element, PhotoFramePreset } from '../types'
import { defaultEffects, effectLayout, photoPresets, presetPatch } from './photoFrameLayout'
import { PhotoFrameContent } from '../components/PhotoFrameContent'
import './block-effects.css'

const ru={title:'Оформление блока',category:'Категория рамок',all:'Все варианты',classic:'Классика',accent:'Акценты',people:'Портреты',interface:'Интерфейсы',creative:'Креатив',settings:'Настроить эффект',shadow:'Тень',frame:'Рамка',noShadow:'Без тени',soft:'Мягкая тень',floating:'Парящая карточка',noFrame:'Без рамки',color:'Цвет рамки',secondary:'Второй цвет',stroke:'Цвет обводки',paper:'Цвет подложки',tapeColor:'Цвет скотча',width:'Толщина линии',padding:'Поля рамки',radius:'Скругление углов',rotation:'Наклон фото',caption:'Подпись к фото',captionColor:'Цвет подписи',gradientAngle:'Угол градиента',offset:'Смещение подложки',inset:'Отступ внутрь',cut:'Размер среза',corners:'Длина уголков',tapeOffset:'Выступ скотча',help:'Можно сочетать рамку и тень. Оформление сохранится в презентации и PDF.',sampleCaption:'Подпись'}
const en:typeof ru={title:'Block appearance',category:'Frame category',all:'All styles',classic:'Classic',accent:'Accents',people:'Portraits',interface:'Interfaces',creative:'Creative',settings:'Customize effect',shadow:'Shadow',frame:'Frame',noShadow:'No shadow',soft:'Soft shadow',floating:'Floating card',noFrame:'No frame',color:'Frame color',secondary:'Second color',stroke:'Stroke color',paper:'Backing color',tapeColor:'Tape color',width:'Stroke width',padding:'Frame padding',radius:'Corner radius',rotation:'Photo tilt',caption:'Photo caption',captionColor:'Caption color',gradientAngle:'Gradient angle',offset:'Backing offset',inset:'Inset gap',cut:'Cut size',corners:'Corner length',tapeOffset:'Tape overlap',help:'Combine a frame with a shadow. Effects are preserved in the presentation and PDF.',sampleCaption:'Caption'}

function Sample({ id, caption }: { id: PhotoFramePreset; caption: string }) {
  const base:Element={id:'preview',kind:'image',role:'decoration',x:0,y:0,width:320,height:220,z_index:1,text:'',font_size:28,color:'#202924',fill:'#E4E8DE',weight:400,radius:0,image_prompt:'Preview'}
  const demo={...base,...presetPatch(base,id)}
  if(demo.effects?.frame==='polaroid')demo.effects={...demo.effects,caption}
  return <span className="photo-preset-stage" aria-hidden="true"><span className="photo-preset-scale"><span style={{position:'absolute',left:demo.x,top:demo.y,width:demo.width,height:demo.height,...effectLayout(demo).outer}}><PhotoFrameContent element={demo}><span className="photo-preset-picture"/></PhotoFrameContent></span></span></span>
}

export function PhotoFramesPanel({element,disabled,onChange,accent}:{element:Element;disabled:boolean;onChange:(patch:Partial<Element>)=>void;accent?:string}) {
  const language=useStudio(s=>s.language),t=language==='ru'?ru:en
  const [category,setCategory]=useState('all')
  if(element.kind!=='image'&&element.kind!=='shape')return null
  const image=element.kind==='image',effect:Required<BlockEffects>={...defaultEffects,...element.effects}
  const selected=effect.frame!=='none'?effect.frame:effect.shadow
  const available=photoPresets.filter(p=>image||['none','soft','floating','line'].includes(p.id))
  const shown=available.filter(p=>!image||category==='all'||p.category===category)
  const hasStroke=['line','matte','offset','inset','circle','browser','corners','leaf'].includes(effect.frame)
  const hasPadding=['photo','polaroid','matte','gradient','circle','corners','cut','tape','stack'].includes(effect.frame)
  const strokePrimary=['line','matte','gradient','inset','circle','corners','cut','leaf'].includes(effect.frame)
  const hasOffset=['offset','inset','corners','cut','tape'].includes(effect.frame)
  function patch(values:Partial<BlockEffects>){onChange({effects:{...effect,...values}})}
  function numeric(name:keyof BlockEffects,raw:string,min:number,max:number,round=true){let value=Math.max(min,Math.min(max,Number(raw)||0));value=round?Math.round(value):Math.round(value*100)/100;patch({[name]:value})}
  function color(label:string,name:'frame_color'|'border_color'|'secondary_color'|'caption_color'){return <label>{label}<input type="color" disabled={disabled} value={effect[name]} onChange={event=>patch({[name]:event.target.value})}/></label>}
  return <section className="block-effects"><h3>{t.title}</h3>{image&&<label className="photo-frame-category">{t.category}<select value={category} onChange={event=>setCategory(event.target.value)}><option value="all">{t.all}</option>{(['classic','accent','people','interface','creative'] as const).map(key=><option key={key} value={key}>{t[key]}</option>)}</select></label>}
    <div className="effect-preset-grid" aria-label={t.title}>{shown.map(p=><button type="button" className={`effect-preset ${selected===p.id?'selected':''}`} disabled={disabled} key={p.id} aria-pressed={selected===p.id} onClick={()=>onChange(presetPatch(element,p.id,accent))}><Sample id={p.id} caption={t.sampleCaption}/><span>{language==='ru'?p.name_ru:p.name_en}</span></button>)}</div>
    <p className="form-help">{t.help}</p><details><summary>{t.settings}</summary>
      <label>{t.shadow}<select disabled={disabled} value={effect.shadow} onChange={event=>patch({shadow:event.target.value as BlockEffects['shadow']})}><option value="none">{t.noShadow}</option><option value="soft">{t.soft}</option><option value="floating">{t.floating}</option></select></label>
      <label>{t.frame}<select disabled={disabled} value={effect.frame} onChange={event=>onChange(presetPatch(element,event.target.value as PhotoFramePreset,accent))}><option value="none">{t.noFrame}</option>{available.filter(p=>p.effects?.frame&&p.id!=='none').map(p=><option value={p.id} key={p.id}>{language==='ru'?p.name_ru:p.name_en}</option>)}</select></label>
      {effect.frame!=='none'&&color(t.color,strokePrimary?'border_color':'frame_color')}
      {effect.frame==='gradient'&&<>{color(t.secondary,'secondary_color')}<label>{t.gradientAngle}<input type="number" min={0} max={360} step={15} value={effect.gradient_angle} disabled={disabled} onChange={event=>numeric('gradient_angle',event.target.value,0,360)}/></label></>}
      {effect.frame==='offset'&&color(t.stroke,'border_color')}{effect.frame==='matte'&&color(t.paper,'frame_color')}{effect.frame==='circle'&&color(t.paper,'frame_color')}{effect.frame==='tape'&&color(t.tapeColor,'secondary_color')}
      {(hasStroke||hasPadding)&&<div className="property-row">{hasStroke&&<label>{t.width}<input type="number" min={0} max={12} value={effect.border_width} disabled={disabled} onChange={event=>numeric('border_width',event.target.value,0,12)}/></label>}{hasPadding&&<label>{t.padding}<input type="number" min={1} max={40} value={effect.frame_width} disabled={disabled} onChange={event=>numeric('frame_width',event.target.value,1,40)}/></label>}</div>}
      {hasOffset&&<label>{effect.frame==='corners'?t.corners:effect.frame==='cut'?t.cut:effect.frame==='inset'?t.inset:effect.frame==='tape'?t.tapeOffset:t.offset}<input type="number" min={2} max={24} value={effect.offset} disabled={disabled} onChange={event=>numeric('offset',event.target.value,2,24)}/></label>}
      {effect.frame!=='circle'&&<label>{t.radius}<input type="number" min={0} max={400} value={element.radius} disabled={disabled} onChange={event=>onChange({effects:{...effect},radius:Math.max(0,Math.min(400,Math.round(Number(event.target.value)||0)))})}/></label>}
      {image&&<label>{t.rotation}<input type="number" min={-8} max={8} step={.5} value={effect.rotation} disabled={disabled} onChange={event=>numeric('rotation',event.target.value,-8,8,false)}/></label>}
      {image&&effect.frame==='polaroid'&&<><label>{t.caption}<input maxLength={60} value={effect.caption} disabled={disabled} onChange={event=>patch({caption:event.target.value})}/></label>{color(t.captionColor,'caption_color')}</>}
    </details></section>
}
