import { useState } from 'react'
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { DesignPicker } from './DesignStep'
import { useStudio } from '../store'
import type { DesignSelection, DesignTemplate } from '../types'

vi.mock('./TemplatePreview', () => ({ TemplatePreview: ({ compact }: { compact?: boolean }) => <div data-testid={compact ? 'small-preview' : 'large-preview'}/> }))
const row: DesignTemplate = { id: 'template-1', name: 'Teaching template', description: '', category: 'education', revision: 1, created_at: '', font_count: 0, supports_images: true, source_provider: 'manual',
  theme: { name: 'custom', background: '#FFFFFF', foreground: '#000000', accent: '#338855', surface: '#EEEEEE', font: 'Arial' }, variants: [{ id: 'forest', name: 'Forest', colors: { background: '#FFFFFF', surface: '#EEEEEE', foreground: '#000000', heading: '#000000', accent: '#338855', muted: '#444444', on_accent: '#FFFFFF' } }] }
afterEach(cleanup)
it('returns from Professional to the entire gallery in one click', () => {
  useStudio.setState({ language: 'en' })
  const pro = { ...row, id: 'phase', name: 'Phase', professional: { key: 'phase' } } as DesignTemplate
  render(<DesignPicker value={{ style: 'editorial', include_images: false }} disabled={false}
    onChange={vi.fn()} templates={[row, pro]} onError={vi.fn()}/>)
  const all = screen.getByRole('button', { name: 'All topics' })
  fireEvent.click(screen.getByRole('button', { name: 'Professional' }))
  expect(all).toHaveAttribute('aria-pressed', 'false')
  expect(screen.getAllByTestId('small-preview')).toHaveLength(1)
  fireEvent.click(all)
  expect(screen.getAllByTestId('small-preview')).toHaveLength(5)
})
function show(disabled = false) {
  const changed = vi.fn(); useStudio.setState({ language: 'en' })
  function Harness() {
    const [value, setValue] = useState<DesignSelection>({ style: 'editorial', include_images: true })
    return <DesignPicker value={value} onChange={next => { changed(next); setValue(next) }} disabled={disabled} templates={[row]} onError={vi.fn()}/>
  }
  render(<Harness/>); return changed
}
it('shows small previews and opens settings only for the clicked design', () => {
  const changed = show()
  expect(screen.getAllByTestId('small-preview')).toHaveLength(4)
  expect(screen.queryByRole('combobox', { name: 'Visual style' })).not.toBeInTheDocument()
  expect(screen.queryByLabelText('Heading font')).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Choose design: Teaching template' }))
  const settings = within(screen.getByRole('dialog'))
  expect(settings.getByTestId('large-preview')).toBeVisible()
  fireEvent.change(settings.getByLabelText('Color variant'), { target: { value: 'forest' } })
  screen.getByRole('dialog').getBoundingClientRect = () => new DOMRect(10, 10, 700, 600)
  const fontButton = settings.getByRole('combobox', { name: 'Heading font' })
  fontButton.getBoundingClientRect = () => new DOMRect(40, 120, 280, 46)
  fireEvent.click(fontButton)
  fireEvent.click(settings.getByRole('option', { name: 'Georgia' }))
  expect(changed).not.toHaveBeenCalled()
  fireEvent.click(settings.getByRole('button', { name: 'Use design' }))
  expect(changed).toHaveBeenLastCalledWith(expect.objectContaining({ style: 'template', template_id: row.id, template_variant: 'forest', heading_font: 'Georgia' }))
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
})
it('discards settings without changing the current design and disables editing during a run', () => {
  const changed = show()
  fireEvent.click(screen.getByRole('button', { name: 'Choose design: Teaching template' }))
  fireEvent.click(screen.getByRole('button', { name: 'Discard' }))
  expect(changed).not.toHaveBeenCalled()
  cleanup(); show(true)
  expect(screen.getByRole('button', { name: 'Choose design: Teaching template' })).toBeDisabled()
})
