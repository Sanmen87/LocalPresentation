import { fireEvent, render, screen, cleanup } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { DesignStep } from './DesignStep'
import { useStudio } from '../store'
import type { Project } from '../types'

vi.mock('./TemplatePreview', () => ({ TemplatePreview: () => <div/> }))
vi.mock('../api', () => ({ api: async () => [] }))
afterEach(cleanup)
it('keeps composition v2 opt-in, submits it, and clears it when semantic design is disabled', () => {
  useStudio.setState({ language: 'en' })
  const project = { brief: { style: 'editorial', include_images: false }, storyboard: { outline: { slides: [] } } } as unknown as Project
  const start = vi.fn()
  render(<QueryClientProvider client={new QueryClient()}><DesignStep project={project} disabled={false} onStart={start} onBack={vi.fn()} onError={vi.fn()}/></QueryClientProvider>)
  expect(screen.queryByLabelText('Composition Engine v2 — layout selection')).not.toBeInTheDocument()
  fireEvent.click(screen.getByLabelText('Semantic design with LLM'))
  const toggle = screen.getByLabelText('Composition Engine v2 — layout selection')
  expect(toggle).not.toBeChecked()
  fireEvent.click(toggle)
  fireEvent.click(screen.getByRole('button', { name: 'Create design' }))
  expect(start).toHaveBeenLastCalledWith(expect.objectContaining({ semantic_design: true, composition_engine: 'v2' }))
  fireEvent.click(screen.getByLabelText('Semantic design with LLM'))
  fireEvent.click(screen.getByRole('button', { name: 'Create design' }))
  expect(start).toHaveBeenLastCalledWith(expect.objectContaining({ semantic_design: false, composition_engine: 'legacy' }))
})
