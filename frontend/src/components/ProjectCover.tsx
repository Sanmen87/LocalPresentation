import { useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ApiError, authHeaders } from '../api'
import type { Project } from '../types'

export function ProjectCover({ project }: { project: Project }) {
  const enabled = !!(project.has_presentation && project.preview_slide_id && !project.deleted_at)
  const query = useQuery({
    queryKey: ['project-cover', project.id, project.preview_slide_id, project.revision], enabled,
    staleTime: Infinity, refetchOnWindowFocus: false,
    queryFn: async () => {
      const response = await fetch(`/api/projects/${project.id}/slides/${project.preview_slide_id}/preview.png`, { headers: authHeaders() })
      if (!response.ok) throw new ApiError(response.status, 'Project cover preview is unavailable')
      return response.blob()
    },
  })
  const [url, setUrl] = useState<string | null>(null)
  useEffect(() => {
    if (!query.data) { setUrl(null); return }
    const next = URL.createObjectURL(query.data)
    setUrl(next)
    return () => URL.revokeObjectURL(next)
  }, [query.data])
  return <div className={`project-cover cover-${project.brief.style}`} style={project.brief.canvas ? {aspectRatio:`${project.brief.canvas.width} / ${project.brief.canvas.height}`} : undefined} data-project-preview={url ? 'first-slide' : 'placeholder'}>
    {url ? <img className="project-cover-image" style={project.brief.canvas?{objectFit:'contain'}:undefined} src={url} alt={project.brief.name}/> : <>
      <span className="cover-kicker">PRESENTATION / {project.brief.language.toUpperCase()}</span>
      <strong>{project.brief.name}</strong><span className="cover-shape"/>
      <span className="cover-bottom">LOCAL PRESENTATION STUDIO</span>
    </>}
  </div>
}
