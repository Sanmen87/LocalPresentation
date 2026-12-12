import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../api'
import { Modal } from '../components/Modal'
import { AssetImage } from '../components/AssetImage'
import { SlideCanvas } from '../components/SlideCanvas'
import { useStudio } from '../store'
import { imageBaseline } from './imageChoices'
import { mediaPatch } from './imageMedia'
import type { Element, ImageAsset, Presentation, Slide } from '../types'

export const imageTarget = (revision: number, slide: Slide, element: Element) => `${revision}:${slide.id}:${imageBaseline(element)}`

export function SavedImagePicker({ open, onOpenChange, projectId, revision, deck, slide, element, expected, disabled, onApply }: {
  open: boolean; onOpenChange: (open: boolean) => void; projectId: string; revision: number; deck: Presentation; slide: Slide; element: Element;
  expected: string; disabled: boolean; onApply: (patch: Partial<Element>) => void;
}) {
  const ru = useStudio(s => s.language) === 'ru'
  const [selected, setSelected] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const assets = useQuery({ queryKey: ['image-library', projectId], queryFn: () => api<ImageAsset[]>(`/projects/${projectId}/assets/images`), enabled: open, staleTime: 0 })
  const current = assets.data?.find(a => a.id === selected)
  const patch: Partial<Element> | null = current ? { asset_id: current.id, ...mediaPatch(current,element), image_generation: current.source?.image_generation || null, ai: current.source?.ai || null } : null
  const candidate = patch ? { ...slide, elements: slide.elements.map(e => e.id === element.id ? { ...e, ...patch } : e) } : null
  const stale = expected !== imageTarget(revision, slide, element)
  const sourceTitle = (asset: ImageAsset) => deck.slides.find(s => s.id === asset.source?.slide_id)?.title || ''
  const items = (assets.data || []).filter(a => `${sourceTitle(a)} ${a.name} ${a.source?.prompt || ''}`.toLowerCase().includes(search.toLowerCase()))
  return <Modal open={open} onOpenChange={onOpenChange} title={ru ? 'Готовые изображения проекта' : 'Saved project images'}
    description={ru ? 'Созданные варианты и загруженные файлы. Выберите изображение и проверьте его на слайде перед вставкой.' : 'Generated variants and uploaded files. Preview an image on the slide before inserting it.'} className="image-library-modal">
    <div className="property-row"><label>{ru ? 'Поиск по названию или промпту' : 'Search by name or prompt'}<input value={search} onChange={e => setSearch(e.target.value)}/></label><button className="button secondary small" disabled={assets.isFetching} onClick={() => assets.refetch()}>{ru ? 'Обновить список' : 'Refresh images'}</button></div>
    {assets.isPending && <p role="status">{ru ? 'Загружаем изображения…' : 'Loading images…'}</p>}
    {assets.error && <p role="alert">{assets.error.message}</p>}
    {assets.data && !items.length && <p>{ru ? 'Подходящих изображений нет.' : 'No matching images.'}</p>}
    <div className="image-library-content"><div className="image-library-grid" aria-label={ru ? 'Сохранённые изображения' : 'Saved images'}>{items.map((asset, i) => <button type="button" key={asset.id} className={`image-library-item ${selected === asset.id ? 'selected' : ''}`}
      aria-pressed={selected === asset.id} aria-label={`${ru ? 'Изображение' : 'Image'} ${i + 1}: ${asset.name}`} onClick={() => setSelected(asset.id)}>
      <span className="image-library-thumb"><AssetImage projectId={projectId} element={{ ...element, asset_id: asset.id, object_fit: 'contain', alt: asset.name }}/></span>
      <strong>{asset.source?.mock ? 'MOCK · ' : ''}{sourceTitle(asset) || (asset.source ? (ru ? 'Созданное изображение' : 'Generated image') : asset.name)}</strong>
      <small>{asset.width} × {asset.height}{element.asset_id === asset.id ? (ru ? ' · На слайде' : ' · On slide') : ''}</small>
    </button>)}</div>
    {current && candidate && <section><h3>{ru ? 'Как будет на текущем слайде' : 'Preview on current slide'}</h3><SlideCanvas canvas={deck} slide={candidate} theme={deck.theme} projectId={projectId}/>
      {current.source?.prompt && <details><summary>{ru ? 'Исходный промпт изображения' : 'Original image prompt'}</summary><p className="image-library-prompt">{current.source.prompt}</p></details>}
      <p className="form-help">{ru ? 'Изменится только картинка. Размер, рамка и текущий промпт блока сохранятся. Вставку можно отменить.' : 'Only the image changes. Size, frame and current block prompt are preserved. Insertion can be undone.'}</p>
    </section>}{!candidate && <p className="muted">{ru ? 'Выберите миниатюру для просмотра на слайде.' : 'Select a thumbnail to preview it on the slide.'}</p>}</div>
    {stale && <p role="alert">{ru ? 'Блок изменился. Закройте окно и откройте выбор заново.' : 'The block changed. Close and reopen the picker.'}</p>}
    <div className="confirm-actions"><button className="button secondary" onClick={() => onOpenChange(false)}>{ru ? 'Закрыть' : 'Close'}</button><button className="button primary" disabled={!patch || disabled || stale || element.kind !== 'image'} onClick={() => { if (patch && !stale && !disabled) { onApply(patch); onOpenChange(false) } }}>{ru ? 'Вставить в выбранный блок' : 'Insert into selected block'}</button></div>
  </Modal>
}
