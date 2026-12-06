import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, within, waitFor } from '@testing-library/react'
import { ImageGenerationPanel } from './ImageGenerationPanel'
import { api } from '../api'
import { useStudio } from '../store'
import type { Element, ImageTask, Presentation } from '../types'

vi.mock('../api', () => ({ api: vi.fn() }))
vi.mock('../components/SlideCanvas', () => ({ SlideCanvas: () => <div data-testid="preview"/> }))
vi.mock('../components/AssetImage', () => ({ AssetImage: () => <div data-testid="asset"/> }))
const element: Element = { id: 'image', kind: 'image', role: 'decoration', text: '', x: 800, y: 200, width: 400, height: 300, z_index: 1, font_size: 28, color: '#000000', fill: '#FFFFFF', radius: 0, weight: 400, image_prompt: 'An illustration' }
const deck: Presentation = { schema_version: '1.9', project_id: 'p', title: 'Title', language: 'ru', width: 1280, height: 720, theme: { name: 'Theme', background: '#FFFFFF', foreground: '#000000', accent: '#006600', surface: '#EEEEEE', font: 'Arial' }, generation: {}, slides: [{ id: 's', title: 'Title', layout: 'hero', notes: '', source_ids: [], elements: [element] }] }
const task = { id: 'job', project_id: 'p', project_revision: 3, status: 'completed', stage: 'completed', progress: 100, provider: 'mock', error: null, created_at: '2026-12-04T00:00:00Z', result: { asset: { id: 'generated', width: 768, height: 448 }, slide_id: 's', element_id: 'image', baseline_element: element, patch: { asset_id: 'generated' }, mock: true } } as ImageTask
afterEach(() => { cleanup(); vi.clearAllMocks() })

it.each([false,true])('sends a licensed Qwen contract and preserves an existing cutout purpose: %s', async(existingCutout)=>{
  useStudio.setState({language:'ru'})
  const status={connected:true,mock:false,checkpoints:['MOCK.safetensors'],workflows:['txt2img.v1']}
  vi.mocked(api).mockImplementation((path,_method,payload)=>{
    if(path==='/image-providers')return Promise.resolve({default:'qwen-image21-turbo',providers:[{id:'qwen-image21-turbo',label:'Qwen Turbo',enabled:true,experimental:true,status,license:{url:'https://example.test/license'}}]})
    if(_method==='POST')return Promise.resolve({...task,id:'qwen-job',status:'queued',result:null})
    return Promise.resolve(path.includes('image-tasks')?[]:status)
  })
  const source:Element=existingCutout?{...element,asset_id:'cutout',image_media:{version:'1.0',kind:'isolated_object',purpose:'transparent_cutout',alpha:null,overlap_policy:'no_visible_text_overlap'}}:element
  render(<QueryClientProvider client={new QueryClient({defaultOptions:{queries:{retry:false}}})}><ImageGenerationPanel projectId="p" revision={3} deck={deck} slide={deck.slides[0]} element={source} disabled={false} onApply={vi.fn()} onError={vi.fn()} onPending={vi.fn()} onFocus={vi.fn()}/></QueryClientProvider>)
  fireEvent.click(screen.getByRole('button',{name:'Создать изображение'}))
  const dialog=within(screen.getByRole('dialog'))
  await dialog.findByRole('option',{name:'Qwen Turbo · Experimental'})
  await waitFor(()=>expect(dialog.getByLabelText('Генератор изображений')).toHaveValue('qwen-image21-turbo'))
  expect(dialog.queryByLabelText('CFG')).toBeNull()
  expect(dialog.queryByText('Семейство модели')).toBeNull()
  const generate=dialog.getByRole('button',{name:'Создать изображение'})
  expect(generate).toBeDisabled()
  fireEvent.click(dialog.getByLabelText('Использую экспериментальный Qwen для некоммерческого исследования'))
  if(existingCutout)expect(dialog.getByLabelText('Назначение изображения')).toHaveValue('transparent_cutout')
  else fireEvent.change(dialog.getByLabelText('Назначение изображения'),{target:{value:'transparent_cutout'}})
  expect(generate).toBeEnabled();fireEvent.click(generate)
  await waitFor(()=>expect(vi.mocked(api).mock.calls.some(([,method])=>method==='POST')).toBe(true))
  const request=vi.mocked(api).mock.calls.find(([,method])=>method==='POST')?.[2] as {parameters:Record<string,unknown>}
  expect(request.parameters).toMatchObject({provider_id:'qwen-image21-turbo',research_acknowledged:true,usage_mode:'research',visual_assignment:{purpose:'transparent_cutout',background:'transparent'}})
  expect(request.parameters).not.toHaveProperty('cfg');expect(request.parameters).not.toHaveProperty('negative_prompt');expect(request.parameters).not.toHaveProperty('denoise')
})

it.each([false, true])('keeps proposals unapplied and rejects stale blocks: %s', async stale => {
  useStudio.setState({ language: 'ru' })
  vi.mocked(api).mockImplementation(path => Promise.resolve(path.includes('image-tasks') ? [task] : { connected: true, mock: true, checkpoints: ['MOCK.safetensors'], workflows: ['txt2img.v1'] }))
  const onApply = vi.fn(); const onError = vi.fn()
  render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}><ImageGenerationPanel projectId="p" revision={3} deck={deck} slide={deck.slides[0]} element={stale ? { ...element, image_prompt: 'A new description' } : element} disabled={false} onApply={onApply} onError={onError} onPending={vi.fn()} onFocus={vi.fn()}/></QueryClientProvider>)
  fireEvent.click(screen.getByRole('button', { name: 'Создать изображение' }))
  fireEvent.click(await screen.findByText(/Сохранённые задачи/))
  fireEvent.click(await screen.findByRole('button', { name: 'Показать' }))
  expect(onApply).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('button', { name: 'Применить к блоку' }))
  if (stale) { expect(screen.getByRole('button', { name: 'Применить к блоку' })).toBeDisabled(); expect(onApply).not.toHaveBeenCalled() }
  else { expect(onApply).toHaveBeenCalledWith({ asset_id: 'generated' }); expect(onError).not.toHaveBeenCalled() }
})

it('previews any of four images without applying it until explicit confirmation', async () => {
  useStudio.setState({ language: 'ru' })
  const grouped = { ...task, requested_variants: 4, completed_variants: 4, result: { ...task.result!, variants: [1,2,3,4].map(index => ({ index, asset: { id: `asset-${index}`, width: 768, height: 448 }, patch: { asset_id: `asset-${index}` } })) } } as ImageTask
  vi.mocked(api).mockImplementation(path => Promise.resolve(path.includes('image-tasks') ? [grouped] : { connected: true, mock: true, checkpoints: ['MOCK.safetensors'], workflows: ['txt2img.v1'] }))
  const onApply = vi.fn()
  render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}><ImageGenerationPanel projectId="p" revision={3} deck={deck} slide={deck.slides[0]} element={element} disabled={false} onApply={onApply} onError={vi.fn()} onPending={vi.fn()} onFocus={vi.fn()}/></QueryClientProvider>)
  fireEvent.click(screen.getByRole('button', { name: 'Создать изображение' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Вариант 3' }))
  expect(screen.getByRole('button', { name: 'Вариант 3' })).toHaveAttribute('aria-pressed', 'true')
  expect(onApply).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('button', { name: 'Применить к блоку' }))
  expect(onApply).toHaveBeenCalledWith({ asset_id: 'asset-3' })
})
