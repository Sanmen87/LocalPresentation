import type { Element, FontAsset, Presentation, TextStyle } from '../types'

export function textSegments(element: Element) {
  const chars=Array.from(element.text), result:{text:string;weight?:number|null;color?:string|null}[]=[]
  let cursor=0
  for(const span of element.text_style?.spans || []) {
    if(span.start<cursor || chars.slice(span.start,span.end).join('')!==span.text) return [{text:element.text}]
    if(span.start>cursor) result.push({text:chars.slice(cursor,span.start).join('')})
    result.push({text:span.text,weight:span.weight,color:span.color});cursor=span.end
  }
  if(cursor<chars.length)result.push({text:chars.slice(cursor).join('')})
  return result
}
export function fontManifest(deck:Presentation):Record<string,FontAsset> {
  try{return JSON.parse(deck.generation.font_manifest || '{}')}catch{return {}}
}
export function typographySettings(deck:Presentation):Record<string,{preferred:number;line_height:number}>|undefined {
  try{
    const roles=JSON.parse(deck.generation.typography_policy||'{}').roles
    if(!roles||typeof roles!=='object')return undefined
    return Object.fromEntries(Object.entries(roles).filter(([,v])=>{const r=v as {preferred:number;line_height:number};return Number.isFinite(r?.preferred)&&r.preferred>=(deck.canvas?8:16)&&r.preferred<=(deck.canvas?200:100)&&Number.isFinite(r.line_height)&&r.line_height>=.8&&r.line_height<=2.5})) as Record<string,{preferred:number;line_height:number}>
  }catch{return undefined}
}
export function physicalWeight(asset:Partial<FontAsset>,wanted:number) {
  const choices=[400,600,700].filter(w=>w>=(asset.weight_min ?? 100)&&w<=(asset.weight_max ?? 900))
  return (choices.sort((a,b)=>Math.abs(a-wanted)-Math.abs(b-wanted))[0] || 400) as Element['weight']
}
export function withFont(deck:Presentation,asset:FontAsset,slideId:string,elementId:string,whole=false) {
  const next=structuredClone(deck),strict=next.generation.typography_version==='2.0'
  if(strict){const manifest=fontManifest(next);manifest[asset.id]={...manifest[asset.id],...asset};next.generation.font_manifest=JSON.stringify(manifest)}
  if(whole)next.theme.font_asset_id=asset.id
  for(const slide of next.slides)for(const e of slide.elements)if(e.kind==='text'&&(whole||slide.id===slideId&&e.id===elementId)) {
    e.font_asset_id=whole&&!strict?null:asset.id;e.font_family=null
    if(strict){e.weight=physicalWeight(asset,e.weight);if(e.text_style)e.text_style.spans=e.text_style.spans.map(s=>({...s,weight:s.weight ? physicalWeight(asset,s.weight) : null}))}
  }
  return next
}
export function markedStyle(element:Element,quote:string,color:string):TextStyle {
  if(!quote || element.text.split(quote).length!==2)throw new Error('Фрагмент должен встречаться в тексте ровно один раз')
  const index=element.text.indexOf(quote),start=Array.from(element.text.slice(0,index)).length
  return {...(element.text_style || {version:'2.0',role:'body',dominant:false}),spans:[{start,end:start+Array.from(quote).length,text:quote,color}]}
}
