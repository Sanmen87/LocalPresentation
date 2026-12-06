import { fireEvent, render, screen, cleanup } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { protectEdit, userProtection } from './objectProtection'
import { ObjectProtectionControls } from './ObjectProtectionControls'
import { useStudio } from '../store'
import type { Element } from '../types'

const element: Element = { id: 'a', kind: 'text', role: 'body', text: 'Approved', x: 10, y: 20, width: 300, height: 100, font_size: 28, weight: 400, color: '#000000', fill: '#FFFFFF', radius: 0, z_index: 1 }
afterEach(cleanup)

it('marks only manually edited dimensions and keeps a separate user provenance', () => {
  expect(protectEdit(element, { color: '#123456' })).toMatchObject({ provenance: 'user', style: true, layout: false, content: false })
  expect(protectEdit(element, { x: 40 })).toMatchObject({ layout: true, style: false, content: false })
  expect(protectEdit(element, { text: 'User revision' })).toMatchObject({ content: true, style: false, layout: false })
  const protectedElement = { ...element, protection: userProtection() }
  expect(protectEdit(protectedElement, { protection: { ...userProtection(), layout: false } })?.layout).toBe(false)
})

it('exposes independent protection flags without changing a legacy element on read', () => {
  useStudio.setState({ language: 'ru' });const changed=vi.fn()
  render(<ObjectProtectionControls element={element} onChange={changed}/>)
  expect(screen.getAllByRole('checkbox').every(el => !(el as HTMLInputElement).checked)).toBe(true)
  expect(changed).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('checkbox', { name: 'Оформление' }))
  expect(changed).toHaveBeenCalledWith({ protection: { version: '1.0', provenance: 'user', style: true, layout: false, content: false } })
})
