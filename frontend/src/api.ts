export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}
export function authHeaders(): Record<string, string> {
  const token = window.sessionStorage.getItem('lps-token')
  return token ? { Authorization: `Bearer ${token}` } : {}
}
export async function api<T>(path: string, method = 'GET', body?: unknown, options?: { signal?: AbortSignal }): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method, headers: { ...authHeaders(), ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}) },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    signal: options?.signal,
  })
  if (!response.ok) {
    const data = await response.json().catch(() => ({ detail: response.statusText }))
    const detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
    throw new ApiError(response.status, detail)
  }
  return response.json()
}
export async function download(projectId: string, format: string) {
  const response = await fetch(`/api/projects/${projectId}/export/${format}`, { headers: authHeaders() })
  if (!response.ok) {
    const data = await response.json()
    throw new ApiError(response.status, data.detail)
  }
  const url = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = url; link.download = `presentation-${projectId}.${format}`; link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export async function uploadImage(projectId: string, revision: number, file: File) {
  if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) throw new Error('Используйте PNG, JPEG или WebP')
  if (file.size > 10 * 1024 * 1024) throw new Error('Изображение должно быть не больше 10 МиБ')
  const query = new URLSearchParams({ revision: String(revision), name: file.name.slice(0, 200) || 'image' })
  const response = await fetch(`/api/projects/${projectId}/assets/images?${query}`, {
    method: 'POST', headers: { ...authHeaders(), 'Content-Type': file.type }, body: file,
  })
  const data = await response.json()
  if (!response.ok) throw new ApiError(response.status, typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail))
  return data as import('./types').ImageAsset
}

export async function fetchImage(projectId: string, assetId: string): Promise<Blob> {
  const response = await fetch(`/api/projects/${projectId}/assets/images/${assetId}`, { headers: authHeaders() })
  if (!response.ok) throw new ApiError(response.status, 'Не удалось загрузить изображение проекта')
  return response.blob()
}

export async function uploadFont(projectId: string, revision: number, file: File) {
  if (!/\.(ttf|otf|woff2?)$/i.test(file.name)) throw new Error('Используйте TTF, OTF, WOFF или WOFF2')
  if (file.size > 5 * 1024 * 1024) throw new Error('Шрифт должен быть не больше 5 МиБ')
  const query = new URLSearchParams({ revision: String(revision), name: file.name.slice(0, 200) })
  const response = await fetch(`/api/projects/${projectId}/assets/fonts?${query}`, {
    method: 'POST', headers: { ...authHeaders(), 'Content-Type': 'application/octet-stream' }, body: file,
  })
  const data = await response.json()
  if (!response.ok) throw new ApiError(response.status, typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail))
  return data as import('./types').FontAsset
}

export async function fetchFont(projectId: string, assetId: string): Promise<ArrayBuffer> {
  const response = await fetch(`/api/projects/${projectId}/assets/fonts/${assetId}`, { headers: authHeaders() })
  if (!response.ok) throw new ApiError(response.status, 'Не удалось загрузить шрифт проекта')
  return response.arrayBuffer()
}
