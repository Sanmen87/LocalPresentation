import { afterEach,expect,it,vi } from 'vitest'
import { render,screen,fireEvent,cleanup } from '@testing-library/react'
import { QueryClient,QueryClientProvider } from '@tanstack/react-query'
import { useState } from 'react'
import { TypographyOptions } from './TypographyOptions'
import { TextStyleControls } from './TextStyleControls'
import { markedStyle,textSegments,physicalWeight,withFont } from './typography'
import { useStudio } from '../store'
import { SlideCanvas } from '../components/SlideCanvas'
import type { Element,DesignSelection,Presentation,Slide } from '../types'
vi.mock('../api',()=>({api:async()=>({local_faces:[]})}))
afterEach(cleanup)
const element={id:'a',kind:'text',role:'body',text:'🙂 Проверка <script>',x:64,y:200,width:800,height:100,font_size:32,weight:400,z_index:4,color:'#FFFFFF',fill:'#000000',radius:0} as Element
it('references Unicode code points and preserves literal markup as text',()=>{
  const style=markedStyle(element,'Проверка','#84D3C0');expect(style.spans[0]).toMatchObject({start:2,end:10,text:'Проверка'})
  const selected={...element,text_style:style};expect(textSegments(selected).map(s=>s.text).join('')).toBe(element.text)
  const slide={id:'s',title:'QA',layout:'custom',notes:'',source_ids:[],elements:[selected]} as Slide
  const {container}=render(<SlideCanvas slide={slide} theme={{name:'QA',background:'#000000',foreground:'#FFFFFF',surface:'#222222',accent:'#84D3C0',font:'Arial'}}/>)
  expect(container.querySelector('script')).toBeNull();expect(container.textContent).toContain('<script>');expect(container.querySelector('[data-kind=text]')).toHaveStyle({fontSynthesis:'none'})
  expect(()=>markedStyle(element,'Missing','#84D3C0')).toThrow()
})
it('preserves physical faces and role metadata on a manual font choice',()=>{
  const deck={generation:{typography_version:'2.0',font_manifest:'{}'},theme:{},slides:[{id:'s',elements:[element]}]} as unknown as Presentation
  const font={id:'face',family:'Regular',weight_min:400,weight_max:400} as Parameters<typeof withFont>[1]
  const after=withFont(deck,font,'s',element.id);expect(after.slides[0].elements[0].font_asset_id).toBe('face');expect(physicalWeight(font,700)).toBe(400);expect(deck.slides[0].elements[0].font_asset_id).toBeUndefined()
})
it('makes adaptive typography opt-in and offers six profiles',()=>{
  useStudio.setState({language:'en'})
  function Harness(){const [value,onChange]=useState<DesignSelection>({style:'editorial'});return <TypographyOptions value={value} onChange={onChange}/>}
  render(<QueryClientProvider client={new QueryClient()}><Harness/></QueryClientProvider>)
  const toggle=screen.getByLabelText('Adaptive typography and hierarchy');expect(toggle).not.toBeChecked();fireEvent.click(toggle)
  expect(screen.getByLabelText('Typography profile').querySelectorAll('option')).toHaveLength(6)
})
it('creates highlights only from explicitly supplied existing fragments',()=>{
  useStudio.setState({language:'en'});const changed=vi.fn(),error=vi.fn()
  render(<TextStyleControls element={element} accent="#84D3C0" onChange={changed} onError={error}/>)
  fireEvent.change(screen.getByLabelText('Highlight existing text'),{target:{value:'Missing'}});fireEvent.click(screen.getByRole('button',{name:'Highlight fragment'}));expect(error).toHaveBeenCalled();expect(changed).not.toHaveBeenCalled()
  fireEvent.change(screen.getByLabelText('Highlight existing text'),{target:{value:'Проверка'}});fireEvent.click(screen.getByRole('button',{name:'Highlight fragment'}));expect(changed).toHaveBeenCalledWith({text_style:expect.objectContaining({spans:[expect.objectContaining({text:'Проверка'})]})})
})
