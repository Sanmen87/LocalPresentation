import catalog from '../iconCatalog.json'
import type { Element } from '../types'
export function NativeIcon({element}:{element:Element}) {
  const paths=element.icon_id ? catalog[element.icon_id as keyof typeof catalog] : []
  return <svg viewBox="0 0 24 24" width="100%" height="100%" aria-label={element.alt || element.icon_id || 'Icon'} fill="none" stroke={element.color} strokeWidth={element.stroke_width} strokeLinecap="round" strokeLinejoin="round">{element.icon_badge&&<circle cx={12} cy={12} r={11}/>}<g transform={element.icon_badge?'translate(4 4) scale(.66)':undefined}>{paths.map((d,i)=><path key={i} d={d}/>)}</g></svg>
}
