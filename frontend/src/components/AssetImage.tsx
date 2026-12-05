import { useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { fetchImage } from '../api'
import type { Element } from '../types'

export function AssetImage({ projectId, element }: { projectId: string; element: Element }) {
  const [url, setUrl] = useState('')
  const image = useQuery({ queryKey: ['image', projectId, element.asset_id], queryFn: () => fetchImage(projectId, element.asset_id!), staleTime: Infinity, retry: 1 })
  useEffect(() => {
    if (!image.data) { setUrl(''); return }
    const objectUrl = URL.createObjectURL(image.data)
    setUrl(objectUrl)
    return () => URL.revokeObjectURL(objectUrl)
  }, [image.data])
  if (image.error) return <span className="asset-error" role="status">{image.error.message}</span>
  return url ? <img src={url} alt={element.alt || ''} draggable={false} style={{ width: '100%', height: '100%', display: 'block', objectFit: element.object_fit || 'cover', objectPosition: `${element.focal_x ?? 50}% ${element.focal_y ?? 50}%` }}/> : <span className="asset-loading"/>
}
