import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { TemplateLibrary } from './TemplateLibrary'
import { useStudio } from '../store'
import { softCorners } from './backgrounds'
import type { DesignTemplate } from '../types'

afterEach(cleanup)
const base: DesignTemplate = { id: 'one', name: 'Soft corners', description: 'Teaching template', revision: 1, created_at: '', font_count: 0,
  supports_images: true, source_provider: 'manual', category: 'education', builtin_key: 'soft_corners',
  theme: { name: 'custom', background: '#FFFFFF', foreground: '#17334A', accent: '#347DA7', surface: '#E9F2F9', font: 'Arial', background_style: softCorners() } }
function show() {
  useStudio.setState({ language: 'en' }); const use = vi.fn(); const create = vi.fn()
  render(<QueryClientProvider client={new QueryClient()}><TemplateLibrary open onClose={vi.fn()} templates={[base, { ...base, id: 'two', name: 'My lecture', category: 'personal', builtin_key: null }]} loading={false} onUse={use} onCreateDesign={create} onError={vi.fn()}/></QueryClientProvider>)
  return { use, create }
}
it('opens a topic, selects a color and uses the template', () => {
  const callbacks = show()
  expect(screen.queryByRole('heading', { name: 'Soft corners' })).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Education & lectures' }))
  expect(screen.getByRole('heading', { name: 'Soft corners' })).toBeVisible()
  expect(screen.queryByRole('heading', { name: 'My lecture' })).not.toBeInTheDocument()
  fireEvent.change(screen.getByLabelText('Gradient color: Soft corners'), { target: { value: '#9955cc' } })
  fireEvent.click(screen.getByRole('button', { name: 'Use template' }))
  expect(callbacks.use).toHaveBeenCalledWith(base, '#9955cc', null)
})
it('searches across topics and preserves the independent LLM creation path', () => {
  const callbacks = show()
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'My lecture' } })
  expect(screen.getByRole('heading', { name: 'My lecture' })).toBeVisible()
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'No matches' } })
  expect(screen.getByText('No matches. Try another name or topic.')).toBeVisible()
  fireEvent.click(screen.getByRole('button', { name: 'Design with LLM' }))
  expect(callbacks.create).toHaveBeenCalledOnce()
})
