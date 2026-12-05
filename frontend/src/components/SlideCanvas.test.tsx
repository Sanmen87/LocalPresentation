import { expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { SlideCanvas } from './SlideCanvas'
import type { Slide, Theme } from '../types'

it('renders user text as text rather than markup', () => {
  const slide: Slide = { id: 'slide', title: 'Preview', layout: 'hero', notes: '', source_ids: [], elements: [{ id: 'text', kind: 'text', role: 'title', x: 10, y: 10, width: 100, height: 100, z_index: 1, text: '<img src=x onerror=alert(1)>', font_size: 30, color: '#000000', fill: '#FFFFFF', weight: 400, radius: 0 }] }
  const theme: Theme = { name: 'editorial', background: '#FFFFFF', foreground: '#000000', accent: '#000000', surface: '#FFFFFF', font: 'Arial' }
  const result = render(<SlideCanvas slide={slide} theme={theme}/>)
  expect(screen.getByText('<img src=x onerror=alert(1)>')).toBeInTheDocument()
  expect(result.container.querySelector('img')).toBeNull()
})
