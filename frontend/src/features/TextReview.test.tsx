import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { TextReview } from './TextReview'
import { BriefForm } from '../components/BriefForm'
import { useStudio } from '../store'
import type { Project } from '../types'

const slide = { title: 'Reviewed title', purpose: 'Teach', bullets: ['Verified point'], notes: '', image_prompt: 'An illustration' }
const project: Project = { id: 'one', revision: 3, brief: { name: 'Test', topic: 'Test topic', audience: 'Students', slide_count: 2, language: 'en', style: 'editorial' }, presentation: null, created_at: '', updated_at: '',
  storyboard: { version: '1.0', status: 'draft', provider: 'lmstudio', model: 'local', rewritten: {}, outline: { slides: [slide, { ...slide, title: 'Second title' }] } } }
afterEach(() => { cleanup(); vi.unstubAllGlobals() })
function show() {
  useStudio.setState({ language: 'en' }); const approved = vi.fn()
  render(<QueryClientProvider client={new QueryClient()}><TextReview project={project} disabled={false} onApproved={approved} onDirty={vi.fn()} onPending={vi.fn()} onError={vi.fn()}/></QueryClientProvider>)
  return approved
}
it('keeps design controls out of the initial brief', () => {
  useStudio.setState({ language: 'en' })
  render(<BriefForm contentOnly pending={false} onSubmit={vi.fn()} submitLabel="Create"/>)
  expect(screen.queryByText('Visual style')).not.toBeInTheDocument()
  expect(screen.queryByText('Choose template')).not.toBeInTheDocument()
  expect(screen.getByLabelText('Lecture text or source material')).toBeVisible()
})
it('approves edited text explicitly without starting design', async () => {
  const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ ...project, revision: 4 }) }); vi.stubGlobal('fetch', fetch)
  const approved = show()
  fireEvent.change(screen.getByLabelText('Title'), { target: { value: 'My exact title' } })
  fireEvent.click(screen.getByRole('button', { name: 'Approve text → design' }))
  await waitFor(() => expect(approved).toHaveBeenCalledOnce())
  const [url, options] = fetch.mock.calls[0]; const body = JSON.parse(options.body)
  expect(url).toBe('/api/projects/one/storyboard/approve')
  expect(body.outline.slides[0].title).toBe('My exact title')
  expect(body.outline.slides[1]).toEqual(project.storyboard!.outline.slides[1])
  expect(fetch).toHaveBeenCalledTimes(1)
})
it('shows a single-slide proposal before applying it to the draft', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ slide: { ...slide, title: 'Proposed title' }, provider: 'mock', mock: true, source_mode: 'local_source' }) }))
  show()
  fireEvent.change(screen.getByLabelText('What should change?'), { target: { value: 'Make it concise' } })
  fireEvent.click(screen.getByRole('button', { name: 'Regenerate this slide' }))
  await screen.findByRole('dialog')
  expect(screen.getByLabelText('Title')).toHaveValue('Reviewed title')
  fireEvent.click(screen.getByRole('button', { name: 'Apply' }))
  expect(screen.getByLabelText('Title')).toHaveValue('Proposed title')
  expect(screen.getByRole('button', { name: /02/ })).toHaveTextContent('Second title')
})
