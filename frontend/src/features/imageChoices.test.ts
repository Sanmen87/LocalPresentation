import { expect, it } from 'vitest'
import { canApplyImage, imageBaseline } from './imageChoices'
import { defaultEffects } from './blockEffects'
import type { Element, ImageTask } from '../types'

it('allows switching variants of the accepted batch after save while preserving changed frame geometry', () => {
  const original = { id: 'image', kind: 'image', image_prompt: 'An illustration' } as Element
  const current = { ...original, x: 700, effects: { ...defaultEffects, frame: 'polaroid' as const }, asset_id: 'accepted', image_generation: { job_id: 'job', prompt: original.image_prompt } } as Element
  const task = { id: 'job', project_revision: 3, status: 'completed', result: { slide_id: 'slide', element_id: 'image', baseline_element: original, variants: [{ asset: { id: 'accepted' } }, { asset: { id: 'other' } }] } } as ImageTask
  expect(canApplyImage(task, current, 'slide', 5)).toBe(true)
  expect(canApplyImage(task, { ...current, image_prompt: 'New prompt' }, 'slide', 5)).toBe(false)
  expect(canApplyImage(task, { ...current, asset_id: 'foreign' }, 'slide', 5)).toBe(false)
  expect(canApplyImage({ ...task, remote_unconfirmed: true }, current, 'slide', 5)).toBe(false)
})

it('treats omitted optional nulls and property order equally without accepting content changes', () => {
  const before = { id: 'image', kind: 'image', image_prompt: 'An illustration' } as Element
  const after = { image_prompt: before.image_prompt, kind: before.kind, id: before.id, effects: null } as Element
  expect(imageBaseline(after)).toBe(imageBaseline(before))
  expect(imageBaseline({ ...after, image_prompt: 'New prompt' })).not.toBe(imageBaseline(before))
})

it('allows unchanged pending blocks after another slide was saved, including migrated false defaults', () => {
  const original = { id: 'image', kind: 'image', image_prompt: 'An illustration' } as Element
  const task = { id: 'job', project_revision: 5, status: 'completed', result: { slide_id: 'slide', element_id: 'image', baseline_element: original } } as ImageTask
  const current = { ...original, icon_badge: false }
  expect(canApplyImage(task, current, 'slide', 6)).toBe(true)
  expect(canApplyImage(task, { ...current, image_prompt: 'Changed' }, 'slide', 6)).toBe(false)
  expect(canApplyImage(task, { ...current, asset_id: 'new-upload' }, 'slide', 6)).toBe(false)
  expect(canApplyImage(task, { ...current, x: 10 }, 'slide', 6)).toBe(false)
  expect(canApplyImage(task, current, 'another-slide', 6)).toBe(false)
  expect(canApplyImage(task, current, 'slide', 4)).toBe(false)
})
