import type { Element, Theme } from '../types'
import { canvasGeometry } from './canvas'
import type { CanvasOwner } from './canvas'

// Every preset produces ordinary IR elements. No alternate HTML document is stored.
export const blockKinds = ['heading', 'paragraph', 'list', 'quote', 'stat', 'columns', 'cards', 'divider', 'rectangle'] as const
export type BlockKind = typeof blockKinds[number]
export const blockCost = (kind: BlockKind) => kind === 'cards' ? 6 : kind === 'columns' || kind === 'quote' || kind === 'stat' ? 2 : 1

export function createBlock(kind: BlockKind, theme: Theme, labels: Record<BlockKind, string>, body: string, owner?: CanvasOwner): Element[] {
  if (owner?.canvas) return createPageBlock(kind,theme,labels,body,owner)
  const text = (value: string, x = 72, y = 280, width = 600, height = 120, font_size = 28): Element => ({
    id: crypto.randomUUID(), kind: 'text', role: 'body', x, y, width, height, z_index: 10, text: value,
    font_size, color: theme.foreground, fill: theme.surface, weight: 400, radius: 0,
  })
  const shape = (x: number, y: number, width: number, height: number, fill = theme.surface): Element => ({
    ...text('', x, y, width, height), kind: 'shape', role: 'decoration', z_index: 8, fill, radius: 16,
  })
  switch (kind) {
    case 'heading': return [{ ...text(labels.heading, 72, 240, 1100, 90, 48), weight: 700 }]
    case 'paragraph': return [text(body)]
    case 'list': return [text(`• ${body}\n• ${labels.paragraph}\n• ${labels.heading}`, 72, 280, 1000, 200)]
    case 'quote': return [shape(72, 260, 8, 160, theme.accent), { ...text(`“${body}”`, 110, 270, 1000, 150, 36), weight: 600 }]
    case 'stat': return [{ ...text('75%', 72, 250, 400, 130, 88), color: theme.accent, weight: 700 }, text(body, 72, 400, 600, 90)]
    case 'columns': return [text(body, 72, 280, 530, 220), text(body, 660, 280, 530, 220)]
    case 'cards': return [0, 1, 2].flatMap(i => [shape(72 + i * 384, 280, 360, 240), text(body, 96 + i * 384, 310, 312, 170)])
    case 'divider': return [{ ...shape(72, 350, 1100, 4, theme.accent), radius: 0 }]
    case 'rectangle': return [shape(72, 280, 400, 220)]
  }
}

function createPageBlock(kind: BlockKind,theme:Theme,labels:Record<BlockKind,string>,body:string,owner:CanvasOwner):Element[]{
  const c=canvasGeometry(owner),x=c.content.x,y=c.content.y+c.content.height*.24,w=c.content.width
  const height=Math.min(260,c.content.height*.42),size=c.physical?15:24,gap=c.physical?16:24
  const text=(content:string,tx=x,ty=y,tw=w,th=height,font_size=size):Element=>({id:crypto.randomUUID(),kind:'text',role:'body',text:content,x:tx,y:ty,width:tw,height:th,font_size,color:theme.foreground,fill:theme.surface,weight:400,radius:0,z_index:10})
  const shape=(tx:number,ty:number,tw:number,th:number,fill=theme.surface):Element=>({...text('',tx,ty,tw,th),kind:'shape',role:'decoration',fill,radius:8,z_index:8})
  if(kind==='heading')return[{...text(labels.heading,x,y,w,Math.min(90,height),c.physical?32:44),weight:700}]
  if(kind==='divider')return[shape(x,y,w,3,theme.accent)]
  if(kind==='rectangle')return[shape(x,y,Math.min(400,w),height)]
  if(kind==='list')return[text(`• ${body}\n• ${labels.paragraph}\n• ${labels.heading}`)]
  if(kind==='quote')return[shape(x,y,4,height,theme.accent),{...text(body,x+16,y,w-16,height,c.physical?24:32),weight:600}]
  if(kind==='stat')return[{...text('75%',x,y,w,Math.min(90,height/2),c.physical?54:72),color:theme.accent,weight:700},text(body,x,y+height/2,w,height/2)]
  if(kind==='columns'||kind==='cards'){
    const count=kind==='cards'?3:2,columns=c.height>c.width?1:Math.min(count,Math.max(1,Math.floor(w/280)))
    const rows=Math.ceil(count/columns),cw=(w-gap*(columns-1))/columns,ch=(height-gap*(rows-1))/rows
    return Array.from({length:count},(_,i)=>{const xx=x+(i%columns)*(cw+gap),yy=y+Math.floor(i/columns)*(ch+gap);return kind==='cards'?[shape(xx,yy,cw,ch),text(body,xx+10,yy+10,cw-20,ch-20)]:[text(body,xx,yy,cw,ch)]}).flat()
  }
  return[text(body)]
}
