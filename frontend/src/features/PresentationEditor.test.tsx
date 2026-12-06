import { useState } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { PresentationEditor } from './PresentationEditor'
import { useStudio } from '../store'
import { api, uploadImage } from '../api'
import type { Element, Presentation } from '../types'

vi.mock('../api', () => ({ api: vi.fn(() => Promise.resolve([])), uploadFont: vi.fn(), fetchFont: vi.fn(), uploadImage: vi.fn(), fetchImage: vi.fn(() => Promise.resolve(new Blob(['image']))) }))
const title: Element = { id: 'title', kind: 'text', role: 'title', x: 70, y: 100, width: 900, height: 200, text: 'Original title', font_size: 50, color: '#000000', fill: '#FFFFFF', radius: 0, weight: 700, z_index: 1 }
const initial: Presentation = { schema_version: '1.7', project_id: 'project', title: 'Test', language: 'ru', width: 1280, height: 720,
  theme: { name: 'editorial', font: 'Arial', background: '#FFFFFF', foreground: '#000000', accent: '#006600', surface: '#EEEEEE' },
  slides: Array.from({ length: 3 }, (_, index) => ({ id: `slide-${index}`, title: 'Original title', layout: 'hero', notes: '', source_ids: [], elements: [{ ...title, id: `title-${index}` }] })), generation: {} }

function Harness() {
  const [value, setValue] = useState(initial)
  return <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
    <PresentationEditor projectId="project" revision={1} value={value} busy={false} saving={false} dirty onChange={setValue} onSave={vi.fn()} onDiscard={vi.fn()} onExport={vi.fn()} exporting="" pdfAvailable onError={vi.fn()} onUploading={vi.fn()}/>
  </QueryClientProvider>
}
afterEach(() => { cleanup(); vi.clearAllMocks() })

it('records independent protection changes in the normal editor undo history', () => {
  useStudio.setState({ language: 'ru' });render(<Harness/>)
  expect(screen.getByRole('checkbox', { name: 'Оформление' })).not.toBeChecked()
  fireEvent.change(screen.getByRole('spinbutton', { name: 'Размер шрифта' }), { target: { value: '42' } })
  expect(screen.getByRole('checkbox', { name: 'Оформление' })).toBeChecked()
  fireEvent.click(screen.getByRole('checkbox', { name: 'Положение и размер' }))
  expect(screen.getByRole('checkbox', { name: 'Положение и размер' })).toBeChecked()
  fireEvent.click(screen.getByRole('button', { name: 'Отменить действие' }))
  expect(screen.getByRole('checkbox', { name: 'Положение и размер' })).not.toBeChecked()
  expect(screen.getByRole('checkbox', { name: 'Оформление' })).toBeChecked()
  fireEvent.click(screen.getByRole('button', { name: 'Отменить действие' }))
  expect(screen.getByRole('checkbox', { name: 'Оформление' })).not.toBeChecked()
  fireEvent.click(screen.getByRole('button', { name: 'Повторить действие' }))
  expect(screen.getByRole('checkbox', { name: 'Оформление' })).toBeChecked()
})

it('applies a Polaroid frame and shadow to an image block as one undoable edit', () => {
  useStudio.setState({ language: 'ru' })
  const result = render(<Harness/>)
  fireEvent.click(screen.getByRole('button', { name: 'Добавить блок' }))
  fireEvent.click(screen.getByRole('button', { name: 'Блок изображения с промптом' }))
  const image = result.container.querySelector<HTMLElement>('.editable-canvas [data-kind=image]')!
  fireEvent.click(screen.getByRole('button', { name: 'Полароид' }))
  expect(parseFloat(image.style.paddingBottom)).toBeCloseTo(33.6)
  expect(image.style.boxShadow).not.toBe('')
  expect(image.style.width).toBe('400px')
  fireEvent.click(screen.getByRole('button', { name: 'Отменить действие' }))
  expect(image.style.padding).toBe('')
  fireEvent.click(screen.getByRole('button', { name: 'Повторить действие' }))
  expect(parseFloat(image.style.paddingBottom)).toBeCloseTo(33.6)
})

it('adds a shape behind text, selects covered objects through layers and undoes layer changes', () => {
  useStudio.setState({ language: 'ru' })
  const result = render(<Harness/>)
  fireEvent.click(screen.getByRole('button', { name: 'Добавить блок' }))
  fireEvent.click(screen.getByRole('button', { name: 'Прямоугольник' }))
  const artboard = result.container.querySelector('.editable-canvas .slide-artboard')!
  let shape = artboard.querySelector<HTMLElement>('[data-kind=shape]')!
  let text = artboard.querySelector<HTMLElement>('[data-kind=text]')!
  expect(Number(shape.style.zIndex)).toBeLessThan(Number(text.style.zIndex))
  fireEvent.click(screen.getByRole('button', { name: 'На передний план' }))
  expect(Number(shape.style.zIndex)).toBeGreaterThan(Number(text.style.zIndex))
  fireEvent.click(screen.getByRole('button', { name: 'Слои' }))
  const layerId = shape.dataset.elementId!
  fireEvent.click(result.container.querySelector(`[data-layer-id="${layerId}"]`)!)
  fireEvent.click(screen.getByRole('button', { name: 'Под текст' }))
  shape = artboard.querySelector<HTMLElement>('[data-kind=shape]')!; text = artboard.querySelector<HTMLElement>('[data-kind=text]')!
  expect(Number(shape.style.zIndex)).toBeLessThan(Number(text.style.zIndex))
  fireEvent.click(screen.getByRole('button', { name: 'Отменить действие' }))
  expect(Number(shape.style.zIndex)).toBeGreaterThan(Number(text.style.zIndex))
})

it('edits text, adds a block, removes it and restores through undo/redo', () => {
  useStudio.setState({ language: 'ru' })
  render(<Harness/>)
  fireEvent.change(screen.getByRole('textbox', { name: 'Заголовок' }), { target: { value: 'Edited title' } })
  expect(screen.getByRole('textbox', { name: 'Заголовок' })).toHaveValue('Edited title')
  fireEvent.click(screen.getByRole('button', { name: 'Отменить действие' }))
  expect(screen.getByRole('textbox', { name: 'Заголовок' })).toHaveValue('Original title')
  fireEvent.click(screen.getByRole('button', { name: 'Повторить действие' }))
  expect(screen.getByRole('textbox', { name: 'Заголовок' })).toHaveValue('Edited title')
  fireEvent.click(screen.getByRole('button', { name: 'Добавить текст' }))
  expect(screen.getByRole('textbox', { name: 'Текст' })).toHaveValue('Новый текст')
  fireEvent.click(screen.getByRole('button', { name: 'Удалить элемент' }))
  expect(screen.queryByRole('textbox', { name: 'Текст' })).toBeNull()
})

it('clamps element geometry to the canvas and updates text styling', () => {
  useStudio.setState({ language: 'ru' })
  render(<Harness/>)
  fireEvent.change(screen.getByRole('spinbutton', { name: 'X' }), { target: { value: '1200' } })
  expect(screen.getByRole('spinbutton', { name: 'X' })).toHaveValue(380)
  fireEvent.change(screen.getByRole('spinbutton', { name: 'Размер шрифта' }), { target: { value: '40' } })
  expect(screen.getByRole('spinbutton', { name: 'Размер шрифта' })).toHaveValue(40)
})

it('adds a multi-element preset as one undo step and switches from canvas to properties', () => {
  useStudio.setState({ language: 'ru' })
  const result = render(<Harness/>)
  fireEvent.click(screen.getByRole('button', { name: 'Добавить блок' }))
  fireEvent.click(screen.getByRole('button', { name: 'Три карточки' }))
  expect(result.container.querySelectorAll('.editable-canvas [data-element-id]')).toHaveLength(7)
  expect(screen.getByRole('tab', { name: 'Свойства' })).toHaveAttribute('data-state', 'active')
  const fontButton = screen.getByRole('combobox', { name: 'Шрифт' })
  fontButton.getBoundingClientRect = () => new DOMRect(30, 120, 280, 46)
  fireEvent.click(fontButton)
  fireEvent.click(screen.getByRole('option', { name: 'Georgia' }))
  fireEvent.change(screen.getByRole('combobox', { name: 'Выравнивание' }), { target: { value: 'center' } })
  const selected = result.container.querySelector('.editable-element[aria-pressed="true"]')
  expect(selected).toHaveStyle({ fontFamily: '"Georgia", sans-serif', textAlign: 'center' })
  fireEvent.click(screen.getByRole('button', { name: 'Отменить действие' }))
  fireEvent.click(screen.getByRole('button', { name: 'Отменить действие' }))
  fireEvent.click(screen.getByRole('button', { name: 'Отменить действие' }))
  expect(result.container.querySelectorAll('.editable-canvas [data-element-id]')).toHaveLength(1)
  fireEvent.click(screen.getByRole('button', { name: 'Добавить блок' }))
  fireEvent.click(screen.getByRole('button', { name: 'Текст: Original title' }))
  expect(screen.getByRole('tab', { name: 'Свойства' })).toHaveAttribute('data-state', 'active')
})

it('uploads an image and replaces its asset without changing its element identity or position', async () => {
  useStudio.setState({ language: 'ru' })
  Object.defineProperty(URL, 'createObjectURL', { value: vi.fn(() => 'blob:fixture'), configurable: true })
  Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), configurable: true })
  vi.mocked(uploadImage).mockResolvedValueOnce({ id: 'asset-1', project_id: 'project', name: 'first.png', width: 100, height: 100, byte_size: 100, media_type: 'image/png', created_at: '' })
  vi.mocked(uploadImage).mockResolvedValueOnce({ id: 'asset-2', project_id: 'project', name: 'second.png', width: 200, height: 100, byte_size: 200, media_type: 'image/png', created_at: '' })
  const result = render(<Harness/>)
  const input = screen.getByLabelText('Добавить изображение', { selector: 'input' })
  fireEvent.change(input, { target: { files: [new File(['test'], 'first.png', { type: 'image/png' })] } })
  await screen.findByRole('button', { name: 'Заменить изображение' })
  const image = result.container.querySelector('.editable-canvas [data-kind="image"]')!
  const id = image.getAttribute('data-element-id')
  fireEvent.change(screen.getByRole('spinbutton', { name: 'X' }), { target: { value: '600' } })
  fireEvent.click(screen.getByRole('button', { name: 'Заменить изображение' }))
  fireEvent.change(input, { target: { files: [new File(['new'], 'second.png', { type: 'image/png' })] } })
  await waitFor(() => expect(result.container.querySelector('.editable-canvas [data-kind="image"]')).toHaveAttribute('data-asset-id', 'asset-2'))
  expect(result.container.querySelector('.editable-canvas [data-kind="image"]')).toHaveAttribute('data-element-id', id)
  expect(screen.getByRole('spinbutton', { name: 'X' })).toHaveValue(600)
})

it('adds an empty image frame, requests its prompt from the LLM and preserves it when uploading', async () => {
  useStudio.setState({ language: 'ru' })
  vi.mocked(api).mockImplementation(path => Promise.resolve(path.endsWith('/image-prompt') ? { prompt: 'A warm editorial illustration, no text', mock: true } : []))
  vi.mocked(uploadImage).mockResolvedValue({ id: 'asset-new', project_id: 'project', name: 'ready.png', width: 400, height: 300, byte_size: 100, media_type: 'image/png', created_at: '' })
  const result = render(<Harness/>)
  fireEvent.click(screen.getByRole('button', { name: 'Добавить блок' }))
  fireEvent.click(screen.getByRole('button', { name: 'Блок изображения с промптом' }))
  expect(result.container.querySelector('.editable-canvas .image-placeholder')).toBeTruthy()
  fireEvent.change(screen.getByRole('textbox', { name: 'Промпт для изображения' }), { target: { value: 'Warm orange tones' } })
  fireEvent.click(screen.getByRole('button', { name: 'Составить промпт с LLM' }))
  await waitFor(() => expect(screen.getByRole('textbox', { name: 'Промпт для изображения' })).toHaveValue('A warm editorial illustration, no text'))
  fireEvent.click(screen.getByRole('button', { name: 'Заменить изображение' }))
  fireEvent.change(screen.getByLabelText('Добавить изображение', { selector: 'input' }), { target: { files: [new File(['test'], 'ready.png', { type: 'image/png' })] } })
  await waitFor(() => expect(result.container.querySelector('.editable-canvas [data-kind="image"]')).toHaveAttribute('data-asset-id', 'asset-new'))
  expect(screen.getByRole('textbox', { name: 'Промпт для изображения' })).toHaveValue('A warm editorial illustration, no text')
})

it('previews a scoped AI edit before applying it as one undoable change', async () => {
  useStudio.setState({ language: 'ru' })
  const candidate = structuredClone(initial.slides[0]); candidate.title = 'New AI heading'; candidate.elements[0].text = candidate.title
  vi.mocked(api).mockImplementation(path => Promise.resolve(path.endsWith('/regenerate') ? { slide: candidate, element_id: 'title-0', mock: true, provider: 'mock' } : []))
  const result = render(<Harness/>)
  fireEvent.click(screen.getByRole('button', { name: 'Перегенерировать блок' }))
  fireEvent.change(screen.getByRole('textbox', { name: 'Что изменить?' }), { target: { value: 'Сделай заголовок короче' } })
  fireEvent.click(screen.getByRole('button', { name: 'Предложить вариант' }))
  await screen.findByRole('button', { name: 'Применить вариант' })
  expect(result.container.querySelector<HTMLTextAreaElement>('#element-text')!.value).toBe('Original title')
  fireEvent.click(screen.getByRole('button', { name: 'Применить вариант' }))
  expect(screen.getByRole('textbox', { name: 'Заголовок' })).toHaveValue('New AI heading')
  expect([...result.container.querySelectorAll('.thumb-title')].map(item => item.textContent)).toEqual(['New AI heading', 'Original title', 'Original title'])
  fireEvent.click(screen.getByRole('button', { name: 'Отменить действие' }))
  expect(screen.getByRole('textbox', { name: 'Заголовок' })).toHaveValue('Original title')
})
