import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ReferenceManager } from './ReferenceManager'
import { api } from '../api'
import { useStudio } from '../store'
import type { Project, ProjectFile } from '../types'

vi.mock('../api', () => ({ api: vi.fn(), authHeaders: () => ({}), ApiError: class extends Error {} }))
afterEach(() => { cleanup(); vi.clearAllMocks() })

const project: Project = { id: 'p', revision: 7, created_at: '', updated_at: '', presentation: null, style_profile: null,
  brief: { name: 'Lecture', topic: 'A complete teaching lecture', audience: 'Students', slide_count: 3, language: 'ru', style: 'editorial' } }
const source: ProjectFile = { id: 'f', project_id: 'p', name: 'lecture.txt', role: 'source', media_type: 'text/plain', byte_size: 100, sha256: 'a'.repeat(64),
  settings: { tags: [], comment: '', kind: 'presentation', priority: 50, scope: 'project', slides: [], element_id: null, use_palette: true, use_typography: true, use_layout: true, use_imagery: true },
  created_at: '', pages: 0, text_characters: 100, warnings: [], previews: [], analysis: null }

function show() {
  useStudio.setState({ language: 'ru' })
  vi.mocked(api).mockImplementation(async path => path.endsWith('/files') ? [source] : project)
  return render(<QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}><ReferenceManager open onClose={vi.fn()} project={project} disabled={false} onPending={vi.fn()}/></QueryClientProvider>)
}

describe('Reference manager', () => {
  it('only imports source content after the explicit button is used', async () => {
    show()
    fireEvent.click(await screen.findByRole('tab', { name: /Исходники/ }))
    await screen.findByText('lecture.txt')
    expect(vi.mocked(api).mock.calls.some(([path]) => path.includes('import-source'))).toBe(false)
    fireEvent.click(screen.getByRole('button', { name: 'Добавить в материал лекции' }))
    await waitFor(() => expect(api).toHaveBeenCalledWith('/projects/p/files/f/import-source?revision=7', 'POST', undefined, expect.anything()))
  })
  it('lets the user review and edit a manual profile before saving it', async () => {
    show()
    fireEvent.click(screen.getByRole('tab', { name: 'Профиль стиля' }))
    fireEvent.click(screen.getByRole('button', { name: 'Создать вручную' }))
    fireEvent.change(screen.getByLabelText('Акцент', { exact: true }), { target: { value: '#ab1234' } })
    fireEvent.click(screen.getByLabelText('Применять профиль при следующей генерации'))
    expect(vi.mocked(api).mock.calls.some(([, method]) => method === 'PUT')).toBe(false)
    fireEvent.click(screen.getByRole('button', { name: 'Сохранить профиль' }))
    await waitFor(() => expect(api).toHaveBeenCalledWith('/projects/p/style-profile', 'PUT', expect.objectContaining({ revision: 7,
      profile: expect.objectContaining({ enabled: false, palette: expect.objectContaining({ accent: '#ab1234' }) }) }), expect.anything()))
  })
})
