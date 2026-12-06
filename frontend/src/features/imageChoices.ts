import type { Element, ImageTask, ImageVariant } from '../types'

export function imageVariants(task?: ImageTask): ImageVariant[] {
  if (!task?.result) return []
  return task.result.variants || [{ index: 1, asset: task.result.asset, patch: task.result.patch }]
}

export function imageBaseline(element: Element): string {
  const generation = element.image_generation
  const value = { ...element, icon_badge: element.icon_badge ?? false, image_generation: generation ? { ...generation, variant_count: generation.variant_count ?? 1, variant_index: generation.variant_index ?? 1 } : null }
  function stable(item: unknown): unknown {
    if (Array.isArray(item)) return item.map(stable)
    if (item && typeof item === 'object') return Object.fromEntries(Object.entries(item).filter(([, value]) => value != null).sort(([a], [b]) => a.localeCompare(b)).map(([key, value]) => [key, stable(value)]))
    return item
  }
  return JSON.stringify(stable(value))
}

export function canApplyImage(task: ImageTask, element: Element, slideId: string, revision: number, baseline?: { id: string; element: string; revision: number } | null): boolean {
  if (!task.result || element.kind !== 'image' || task.remote_unconfirmed || ['queued', 'running'].includes(task.status) || task.result.slide_id !== slideId || task.result.element_id !== element.id) return false
  const accepted = element.image_generation?.job_id === task.id && element.image_prompt === element.image_generation.prompt && imageVariants(task).some(choice => choice.asset.id === element.asset_id)
  if (accepted && revision >= task.project_revision) return true
  const expected = baseline?.id === task.id ? baseline.element : imageBaseline(task.result.baseline_element)
  // Saving another slide must not invalidate an unchanged target. The eventual
  // presentation save still uses the current optimistic revision on the server.
  return revision >= task.project_revision && (!baseline || baseline.id !== task.id || baseline.revision <= revision) && imageBaseline(element) === expected
}
