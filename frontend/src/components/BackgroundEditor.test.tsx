import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { BackgroundEditor } from './BackgroundEditor'
import { backgroundCss, softCorners, tintBackground } from '../features/backgrounds'
import { useStudio } from '../store'

afterEach(cleanup)
it('creates soft corners as background data and allows independent stop color changes', () => {
  useStudio.setState({ language: 'en' })
  const change = vi.fn()
  const view = render(<BackgroundEditor color="#FFFFFF" onChange={change}/>)
  fireEvent.click(screen.getByRole('button', { name: 'Soft corners' }))
  const [color, style] = change.mock.calls[0]
  expect(color).toBe('#FFFFFF'); expect(style.layers).toHaveLength(2)
  view.rerender(<BackgroundEditor color={color} style={style} onChange={change}/>)
  fireEvent.change(screen.getByLabelText('Stop color 1.1'), { target: { value: '#9955cc' } })
  expect(change.mock.lastCall?.[1].layers[0].stops[0].color).toBe('#9955cc')
  expect(change.mock.lastCall?.[1].layers[1].stops[0].color).toBe('#A5D7F5')
})
it('serializes radial and linear layers and tints a copy', () => {
  const style = softCorners()
  const tinted = tintBackground(style, '#9955CC')!
  expect(style.layers[0].stops[0].color).toBe('#A5D7F5')
  expect(backgroundCss('#FFFFFF', tinted)).toContain('rgba(153,85,204,0.95) 0%')
  tinted.layers[0].kind = 'linear'
  expect(backgroundCss('#FFFFFF', tinted)).toContain('linear-gradient(135deg,')
})
