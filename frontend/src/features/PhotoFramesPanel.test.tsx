import { useState } from 'react'
import { afterEach, expect, it } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { PhotoFramesPanel } from './PhotoFramesPanel'
import { PhotoFrameContent } from '../components/PhotoFrameContent'
import { effectLayout } from './photoFrameLayout'
import { useStudio } from '../store'
import type { Element } from '../types'

const source = { id: 'photo', kind: 'image', role: 'decoration', x: 800, y: 200, width: 400, height: 300, radius: 0, asset_id: 'owned', image_prompt: 'Keep this prompt' } as Element
function Harness() {
  const [element, setElement] = useState(source)
  return <><PhotoFramesPanel element={element} disabled={false} accent="#428066" onChange={patch => setElement(e => ({ ...e, ...patch }))}/><output data-testid="ir">{JSON.stringify(element)}</output><div data-testid="photo" style={effectLayout(element).outer}><PhotoFrameContent element={element}><img alt="Owned pixels"/></PhotoFrameContent></div></>
}
afterEach(cleanup)
it('browses 17 real frame previews and edits a caption as plain data while retaining the image', () => {
  useStudio.setState({ language: 'ru' })
  render(<Harness/>)
  expect(screen.getAllByRole('button')).toHaveLength(17)
  fireEvent.change(screen.getByLabelText('Категория рамок'), { target: { value: 'creative' } })
  expect(screen.getAllByRole('button')).toHaveLength(2)
  fireEvent.click(screen.getByRole('button', { name: 'Стопка снимков' }))
  expect(screen.getByTestId('photo').querySelectorAll('.effect-stack-back')).toHaveLength(2)
  fireEvent.change(screen.getByLabelText('Категория рамок'), { target: { value: 'classic' } })
  fireEvent.click(screen.getByRole('button', { name: 'Полароид' }))
  fireEvent.click(screen.getByText('Настроить эффект'))
  fireEvent.change(screen.getByLabelText('Подпись к фото'), { target: { value: '<b>Команда 2026</b>' } })
  fireEvent.change(screen.getByLabelText('Наклон фото'), { target: { value: '-3.5' } })
  expect(screen.getByTestId('photo').querySelector('.effect-caption')).toHaveTextContent('<b>Команда 2026</b>')
  expect(screen.getByTestId('photo').querySelector('b')).toBeNull()
  expect(screen.getByTestId('photo').style.transform).toBe('rotate(-3.5deg)')
  const ir = JSON.parse(screen.getByTestId('ir').textContent!)
  expect(ir.asset_id).toBe('owned'); expect(ir.image_prompt).toBe('Keep this prompt')
})
it('centers a true circle with the theme accent and cover crop', () => {
  useStudio.setState({ language: 'ru' })
  render(<Harness/>)
  fireEvent.click(screen.getByRole('button', { name: 'Круглый портрет' }))
  const ir = JSON.parse(screen.getByTestId('ir').textContent!)
  expect(ir).toMatchObject({ x: 850, y: 200, width: 300, height: 300, object_fit: 'cover', effects: { border_color: '#428066' } })
  expect(screen.getByTestId('photo').style.borderRadius).toBe('50%')
})
