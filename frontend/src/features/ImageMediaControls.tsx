import type { Element,ImageMedia } from '../types'
import { mediaKinds } from './imageMedia'
import { useStudio } from '../store'

export function ImageMediaControls({element,onChange}:{element:Element;onChange:(patch:Partial<Element>)=>void}) {
  const ru=useStudio(s=>s.language)==='ru'
  const media:ImageMedia=element.image_media||{version:'1.0',kind:'rectangular',purpose:'illustration',alpha:null,overlap_policy:'no_visible_text_overlap'}
  const alpha=media.alpha
  return <><label>{ru?'Роль изображения в композиции':'Composition media role'}<select value={media.kind} onChange={e=>onChange({image_media:{...media,kind:e.target.value as ImageMedia['kind']},...(e.target.value==='isolated_object'?{object_fit:'contain' as const}: {})})}>{mediaKinds.map((v,i)=><option key={v} value={v}>{ru?['Прямоугольная иллюстрация','Поддерживающая иллюстрация','Изображение до края','Изолированный объект','Фоновое изображение'][i]:v.replaceAll('_',' ')}</option>)}</select></label>
    {alpha&&<p className="form-help">{ru?'Прозрачные пиксели':'Transparent pixels'}: {alpha.transparent_pixels.toLocaleString()} · {ru?'Видимая область':'Visible area'}: {(alpha.visible_fraction*100).toFixed(1)}%. {ru?'Проверка наложений использует пиксели исходного PNG.':'Overlap checking uses original PNG pixels.'}</p>}
    {media.kind==='background'&&<label className="checkbox-label"><input type="checkbox" checked={media.overlap_policy==='explicit_background'} onChange={e=>onChange({image_media:{...media,overlap_policy:e.target.checked?'explicit_background':'no_visible_text_overlap'}})}/>{ru?'Разрешить текст поверх этого фона (проверю контраст вручную)':'Allow text over this background (review contrast manually)'}</label>}
  </>
}
