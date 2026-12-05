import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, render, waitFor } from '@testing-library/react'
import { ProjectCover } from './ProjectCover'
import type { Project } from '../types'

afterEach(() => { cleanup(); vi.unstubAllGlobals() })
const project: Project = {
  id: 'project-one', revision: 3, created_at: '', updated_at: '', presentation: null,
  has_presentation: true, preview_slide_id: 'slide-one', slide_count: 4,
  brief: { name: 'Project title', topic: 'Topic', audience: 'Audience', slide_count: 4, language: 'ru', style: 'editorial' },
}
function show(value = project) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(<QueryClientProvider client={client}><ProjectCover project={value}/></QueryClientProvider>)
}

it('keeps the authored placeholder for a draft', () => {
  const fetcher = vi.fn(); vi.stubGlobal('fetch', fetcher)
  const view = show({ ...project, has_presentation: false, preview_slide_id: null })
  expect(view.getByText('Project title')).toBeVisible()
  expect(view.container.querySelector('[data-project-preview="placeholder"]')).not.toBeNull()
  expect(fetcher).not.toHaveBeenCalled()
})

it('loads the saved first slide with the current revision and authorization', async () => {
  const fetcher = vi.fn().mockResolvedValue({ ok: true, blob: () => Promise.resolve(new Blob(['png'])) })
  class TestURL extends URL { static createObjectURL = vi.fn(() => 'blob:cover'); static revokeObjectURL = vi.fn() }
  vi.stubGlobal('fetch', fetcher); vi.stubGlobal('URL', TestURL)
  const view = show()
  await waitFor(() => expect(view.getByAltText('Project title')).toHaveAttribute('src', 'blob:cover'))
  expect(fetcher).toHaveBeenCalledWith('/api/projects/project-one/slides/slide-one/preview.png', { headers: {} })
  expect(view.container.querySelector('[data-project-preview="first-slide"]')).not.toBeNull()
})
