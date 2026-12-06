import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { SavedImagePicker, imageTarget } from './SavedImagePicker'
import { api } from '../api'
import { useStudio } from '../store'
import type { Element, Presentation, Slide } from '../types'
vi.mock('../api', () => ({ api: vi.fn() }))
vi.mock('../components/SlideCanvas', () => ({ SlideCanvas: () => <div data-testid="preview"/> }))
vi.mock('../components/AssetImage', () => ({ AssetImage: () => <div/> }))
afterEach(() => { cleanup(); vi.clearAllMocks() })
it.each([false,true])('reuses old images only after preview and refuses a changed current target: %s', async stale => {
  useStudio.setState({language:'ru'})
  const element={id:'target',kind:'image',image_prompt:'Keep this prompt',x:20,y:30,width:400,height:300,effects:{frame:'polaroid'}} as Element
  const slide={id:'slide',title:'Current slide',elements:[element]} as Slide
  const deck={theme:{},slides:[slide]} as Presentation
  const asset={id:'old-asset',name:'existing.png',width:768,height:768,source:{task_id:'old-job',prompt:'Original source',image_generation:{job_id:'old-job'},ai:null}}
  vi.mocked(api).mockResolvedValue([asset]);const onApply=vi.fn()
  render(<QueryClientProvider client={new QueryClient({defaultOptions:{queries:{retry:false}}})}><SavedImagePicker open onOpenChange={vi.fn()} projectId="p" revision={10} deck={deck} slide={slide} element={element} expected={imageTarget(stale?9:10,slide,element)} disabled={false} onApply={onApply}/></QueryClientProvider>)
  expect(screen.getByRole('button',{name:'Вставить в выбранный блок'})).toBeDisabled()
  fireEvent.click(await screen.findByRole('button',{name:'Изображение 1: existing.png'}));expect(onApply).not.toHaveBeenCalled();expect(screen.getByTestId('preview')).toBeTruthy()
  const apply=screen.getByRole('button',{name:'Вставить в выбранный блок'})
  if(stale){expect(apply).toBeDisabled();expect(onApply).not.toHaveBeenCalled()}
  else{fireEvent.click(apply);expect(onApply).toHaveBeenCalledWith({asset_id:'old-asset',image_generation:{job_id:'old-job'},ai:null});expect(element.image_prompt).toBe('Keep this prompt')}
  expect(vi.mocked(api)).toHaveBeenCalledWith('/projects/p/assets/images')
})
