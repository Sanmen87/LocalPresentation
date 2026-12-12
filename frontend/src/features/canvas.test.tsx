import { describe,it,expect,vi } from 'vitest'
import { render,screen,fireEvent } from '@testing-library/react'
import { canvasGeometry,canvasPreset,unitFactor } from './canvas'
import { CanvasPicker } from '../components/CanvasPicker'
import { SlideCanvas } from '../components/SlideCanvas'
import { createBlock,blockKinds } from './blocks'
import type { Element,Slide,Theme,Presentation } from '../types'
import type { Project } from '../types'
import { CanvasDesignStep } from './CanvasDesignStep'

const theme:Theme={name:'QA',font:'Arial',foreground:'#222222',background:'#FFFFFF',accent:'#006655',surface:'#EEEEEE'}
const owner={width:210*96/25.4,height:297*96/25.4,canvas:canvasPreset('a4-portrait')!}

it('resolves equivalent units and uses exact server dimensions without changing native coordinates',()=>{
  expect(unitFactor('pt')).toBe(96/72);expect(unitFactor('mm')*25.4).toBe(96)
  expect(canvasGeometry(owner).width).toBeCloseTo(793.7007874)
  expect(canvasGeometry(owner).margins.left).toBeCloseTo(12*96/25.4)
  expect(canvasPreset('legacy')).toBeUndefined()
})

it('chooses a real format and prevents setting changes when locked',()=>{
  const change=vi.fn();const {rerender}=render(<CanvasPicker onChange={change}/>)
  fireEvent.change(screen.getByLabelText('Формат страницы'),{target:{value:'a4-portrait'}})
  expect(change).toHaveBeenCalledWith(expect.objectContaining({width:210,height:297,unit:'mm'}))
  rerender(<CanvasPicker value={owner.canvas} disabled onChange={change}/>);expect(screen.getByLabelText('Формат страницы')).toBeDisabled()
})

it('renders portrait artboard and connector SVG from the owning geometry',()=>{
  const element={id:'line',kind:'connector',role:'decoration',x:0,y:0,width:owner.width,height:owner.height,z_index:1,text:'',font_size:16,color:'#000000',fill:'#FFFFFF',weight:400,radius:0,connector_from:'a',connector_to:'b'} as Element
  const a={...element,id:'a',kind:'shape',x:100,y:100,width:100,height:100} as Element,b={...a,id:'b',y:500}
  const slide={id:'s',title:'Portrait',layout:'custom',notes:'',source_ids:[],elements:[a,b,element]} as Slide
  const {container}=render(<SlideCanvas canvas={owner} slide={slide} theme={theme}/>)
  expect(container.querySelector('.slide-artboard')).toHaveStyle({width:`${owner.width}px`,height:`${owner.height}px`})
  expect(container.querySelector('svg.slide-connector')?.getAttribute('viewBox')).toBe(`0 0 ${owner.width} ${owner.height}`)
})

it('creates every manual block inside a portrait page without stretching a legacy block',()=>{
  const labels=Object.fromEntries(blockKinds.map(k=>[k,k])) as Record<typeof blockKinds[number],string>
  for(const kind of blockKinds)for(const e of createBlock(kind,theme,labels,'Owned short text',owner)){
    expect(e.x).toBeGreaterThanOrEqual(0);expect(e.y+e.height).toBeLessThanOrEqual(owner.height)
    expect(e.x+e.width).toBeLessThanOrEqual(owner.width)
  }
})

it('submits the supported page workflow and preserves explicit Editorial opt-in',()=>{
  const start=vi.fn()
  const project={id:'owned',brief:{canvas:owner.canvas,style:'editorial',include_images:false}} as Project
  render(<CanvasDesignStep project={project} disabled={false} onStart={start} onBack={vi.fn()}/>)
  fireEvent.change(screen.getByLabelText('Композиция страниц'),{target:{value:'kimi-editorial-v1'}})
  fireEvent.click(screen.getByText('Создать страницы'))
  expect(start).toHaveBeenCalledWith(expect.objectContaining({semantic_design:false,composition_engine:'v2',
    typography_engine:'v2',experimental_design:'kimi-editorial-v1',deck_director:'legacy'}))
})
