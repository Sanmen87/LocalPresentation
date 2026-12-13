import { useStudio } from '../store'
import type { DesignSelection,OutlineSlide } from '../types'
export function DesignMediaOptions({value,onChange,slides,professional=false}:{value:DesignSelection;onChange:(v:DesignSelection)=>void;slides:OutlineSlide[];professional?:boolean}) {
  const ru=useStudio(s=>s.language)==='ru'
  const labels={auto:ru?'По смыслу':'By meaning',required:ru?'Изображение обязательно':'Image required',off:ru?'Без изображения':'No image'}
  return <section><label>{ru?'Изображения в смысловом дизайне':'Images in semantic design'}<select value={!value.include_images?'off':value.image_policy||'auto'} onChange={e=>onChange({...value,include_images:e.target.value!=='off',image_policy:e.target.value as 'auto'|'required'|'off'})}>{Object.entries(labels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
    <p className="form-help">{professional
      ? ru?'Обязательное изображение получит приоритет перед схемой или сравнением. Для схем оставьте выбор по смыслу.':'A required image takes priority over a diagram or comparison. Use automatic selection for diagrams.'
      : ru?'Фотоблоки можно сочетать с карточками, сравнением и схемой. Изображения создаются отдельно.':'Image slots can accompany cards, comparisons and diagrams. Images are created separately.'}</p>
    <details><summary>{ru?'Настроить изображения по слайдам':'Images per slide'}</summary>{slides.map((slide,i)=><label key={i}>{i+1}. {slide.title}<select disabled={!value.include_images||value.image_policy==='off'} value={value.slide_image_policies?.[i+1]||''} onChange={e=>{const policies={...value.slide_image_policies};if(e.target.value)policies[i+1]=e.target.value as 'auto'|'required'|'off';else delete policies[i+1];onChange({...value,slide_image_policies:policies})}}><option value="">{ru?'Как в презентации':'Presentation setting'}</option>{Object.entries(labels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>)}</details>
  </section>
}
