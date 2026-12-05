import { useState } from 'react'
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { FontPicker } from './FontPicker'
import { Modal } from './Modal'
import { useStudio } from '../store'
import { fetchFont } from '../api'

vi.mock('../api', () => ({ fetchFont: vi.fn() }))
afterEach(() => { cleanup(); vi.clearAllMocks(); vi.unstubAllGlobals() })
function show(inDialog = false) {
  useStudio.setState({ language: 'en' }); const changed = vi.fn()
  function Harness() {
    const [value, setValue] = useState('Arial')
    const [open, setOpen] = useState(true)
    const picker = <FontPicker label="Font" value={value} onChange={v => { changed(v); setValue(v) }} sampleText="A real slide title" inherit={{ label: 'Theme font', family: 'Georgia' }}/>
    return inDialog ? <Modal open={open} onOpenChange={setOpen} title="Design">{picker}</Modal> : picker
  }
  render(<Harness/>)
  const trigger = screen.getByRole('combobox', { name: 'Font' }); trigger.getBoundingClientRect = () => new DOMRect(30, 130, 280, 46)
  if (inDialog) screen.getByRole('dialog').getBoundingClientRect = () => new DOMRect(10, 10, 700, 600)
  return { changed, trigger }
}
it('previews real content in each font without changing the slide until selection', () => {
  const { trigger, changed } = show()
  fireEvent.click(trigger)
  expect(screen.getByRole('option', { name: 'Georgia' }).querySelector('.font-option-sample')).toHaveStyle({ fontFamily: '"Georgia", sans-serif' })
  expect(screen.getAllByText('A real slide title')).toHaveLength(7)
  expect(changed).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('option', { name: 'Georgia' }))
  expect(changed).toHaveBeenLastCalledWith('Georgia')
  expect(screen.queryByRole('listbox')).not.toBeInTheDocument()
  expect(trigger).toHaveFocus()
})
it('filters fonts and supports arrow/enter selection and escape within a settings dialog', () => {
  const { trigger, changed } = show(true)
  fireEvent.keyDown(trigger, { key: 'ArrowDown' })
  fireEvent.change(screen.getByRole('searchbox', { name: 'Find a font' }), { target: { value: 'Courier' } })
  expect(screen.getAllByRole('option')).toHaveLength(1)
  fireEvent.keyDown(screen.getByRole('searchbox'), { key: 'Enter' })
  expect(changed).toHaveBeenLastCalledWith('Courier New')
  fireEvent.click(trigger)
  fireEvent.keyDown(trigger, { key: 'Escape' })
  expect(screen.getByRole('dialog', { name: 'Design' })).toBeVisible()
  expect(screen.queryByRole('listbox')).not.toBeInTheDocument()
})
it('loads uploaded fonts for preview before they are used by any slide', async () => {
  useStudio.setState({ language: 'en' })
  const add = vi.fn(); const remove = vi.fn()
  Object.defineProperty(document, 'fonts', { configurable: true, value: { add, delete: remove } })
  vi.stubGlobal('FontFace', class { family: string; constructor(family: string) { this.family = family } load() { return Promise.resolve(this) } })
  vi.mocked(fetchFont).mockResolvedValue(new ArrayBuffer(4))
  render(<FontPicker label="Font" value="Arial" projectId="project" fonts={[{ id: 'local-font', project_id: 'project', name: 'my-font.woff2', family: 'Local Typeface', byte_size: 4, created_at: '' }]} onChange={vi.fn()}/>)
  const trigger = screen.getByRole('combobox'); trigger.getBoundingClientRect = () => new DOMRect(30, 130, 280, 46)
  expect(fetchFont).not.toHaveBeenCalled()
  fireEvent.click(trigger)
  await waitFor(() => expect(add).toHaveBeenCalledOnce())
  expect(fetchFont).toHaveBeenCalledWith('project', 'local-font')
  expect(screen.getByRole('option', { name: 'Local Typeface' }).querySelector('.font-option-sample')).toHaveStyle({ fontFamily: '"lps-font-localfont", sans-serif' })
})
