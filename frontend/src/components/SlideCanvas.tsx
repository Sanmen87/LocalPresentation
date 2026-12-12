import { NativeIcon } from './NativeIcon'
import { textSegments } from '../features/typography'
import { useLayoutEffect, useRef, useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'
import type { Element, Slide, Theme } from '../types'
import { useText } from '../i18n'
import { effectStyles } from '../features/blockEffects'
import { PhotoFrameContent } from './PhotoFrameContent'
import { AssetImage } from './AssetImage'
import { ImageIcon } from 'lucide-react'
import { textFont } from '../features/fonts'
import { slideBackground } from '../features/backgrounds'
import { Connector } from './Connector'
import { canvasGeometry } from '../features/canvas'
import type { CanvasOwner } from '../features/canvas'

interface Props {
  canvas?: CanvasOwner;
  zoom?:number;
  slide: Slide; theme: Theme; label?: string; projectId?: string; interactive?: boolean; selectedId?: string;
  onSelect?: (id: string) => void; onBeginChange?: () => void;
  onElementChange?: (id: string, patch: Partial<Element>, record?: boolean) => void; onDelete?: (id: string) => void;
}
const clamp = (n: number, min: number, max: number) => Math.min(max, Math.max(min, n))

export function SlideCanvas({ slide, theme, label, projectId, interactive = false, selectedId, onSelect, onBeginChange, onElementChange, onDelete, canvas, zoom=1 }: Props) {
  const { width, height } = canvasGeometry(canvas)
  const t = useText()
  const container = useRef<HTMLDivElement>(null)
  const gesture = useRef<{ element: Element; x: number; y: number; resize: boolean; started: boolean } | null>(null)
  const [scale, setScale] = useState(0)
  useLayoutEffect(() => {
    const node = container.current
    if (!node) return
    const resize = () => setScale(node.clientWidth / width)
    resize()
    const observer = new ResizeObserver(resize); observer.observe(node)
    return () => observer.disconnect()
  }, [width, height])
  const selected = slide.elements.find(el => el.id === selectedId)
  function start(event: PointerEvent<HTMLElement>, element: Element, resize = false) {
    if (!interactive || event.button !== 0) return
    event.preventDefault(); event.stopPropagation(); onSelect?.(element.id)
    event.currentTarget.focus(); event.currentTarget.setPointerCapture?.(event.pointerId)
    gesture.current = { element: { ...element }, x: event.clientX, y: event.clientY, resize, started: false }
  }
  function move(event: PointerEvent<HTMLElement>) {
    const state = gesture.current
    if (!state || !interactive || scale <= 0) return
    let dx = (event.clientX - state.x) / scale; let dy = (event.clientY - state.y) / scale
    if (!state.started) { if (Math.abs(dx) + Math.abs(dy) < 3) return; state.started = true; onBeginChange?.() }
    const snap = (n: number) => event.altKey ? Math.round(n) : Math.round(n / 8) * 8
    const el = state.element
    if (state.resize && el.effects?.rotation) {
      const angle = el.effects.rotation * Math.PI / 180
      const localX = dx * Math.cos(angle) + dy * Math.sin(angle)
      dy = -dx * Math.sin(angle) + dy * Math.cos(angle); dx = localX
    }
    if (state.resize && el.effects?.frame === 'circle') {
      const size = clamp(snap(el.width + (Math.abs(dx) >= Math.abs(dy) ? dx : dy)), 1, Math.min(width - el.x, height - el.y))
      onElementChange?.(el.id, { width: size, height: size }, false); return
    }
    onElementChange?.(el.id, state.resize
      ? { width: clamp(snap(el.width + dx), 1, width - el.x), height: clamp(snap(el.height + dy), 1, height - el.y) }
      : { x: clamp(snap(el.x + dx), 0, width - el.width), y: clamp(snap(el.y + dy), 0, height - el.height) }, false)
  }
  function keyboard(event: KeyboardEvent<HTMLElement>, el: Element, resize = false) {
    if (!interactive) return
    if (['Delete', 'Backspace'].includes(event.key)) { event.preventDefault(); onDelete?.(el.id); return }
    if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(event.key)) return
    event.preventDefault(); const step = event.shiftKey ? 10 : 1
    const dx = event.key === 'ArrowRight' ? step : event.key === 'ArrowLeft' ? -step : 0
    const dy = event.key === 'ArrowDown' ? step : event.key === 'ArrowUp' ? -step : 0
    if (resize && el.effects?.frame === 'circle') {
      const size = clamp(el.width + (dx || dy), 1, Math.min(width - el.x, height - el.y))
      onElementChange?.(el.id, { width: size, height: size }); return
    }
    onElementChange?.(el.id, resize
      ? { width: clamp(el.width + dx, 1, width - el.x), height: clamp(el.height + dy, 1, height - el.y) }
      : { x: clamp(el.x + dx, 0, width - el.width), y: clamp(el.y + dy, 0, height - el.height) })
  }
  return <div ref={container} className={`slide-viewport ${interactive ? 'editable-canvas' : ''}`} role={interactive ? 'group' : 'img'} aria-label={label || slide.title} style={{ aspectRatio: `${width} / ${height}`, width: zoom===1?undefined:`${zoom*100}%`, '--canvas-aspect': width / height } as import('react').CSSProperties}>
    <div className="slide-artboard" style={{ width, height, background: slideBackground(slide, theme), fontFamily: textFont(theme), transform: `scale(${scale})` }}>
      {slide.elements.map(el => el.kind === 'connector' ? <Connector key={el.id} element={el} elements={slide.elements} interactive={interactive} selected={selectedId === el.id} onSelect={onSelect} onDelete={onDelete}/> : <div key={el.id} data-element-id={el.id} data-kind={el.kind} data-asset-id={el.asset_id || undefined}
        className={`slide-element text-${el.role} ${interactive ? 'editable-element' : ''}`} role={interactive ? 'button' : undefined} tabIndex={interactive ? 0 : undefined}
        aria-label={interactive ? `${el.kind === 'image' ? t.image : el.kind === 'shape' ? t.shape : t.text}: ${el.alt || el.text.slice(0, 50)}` : undefined} aria-pressed={interactive ? el.id === selectedId : undefined}
        onPointerDown={event => start(event, el)} onPointerMove={move} onPointerUp={() => { gesture.current = null }} onPointerCancel={() => { gesture.current = null }}
        onClick={() => interactive && onSelect?.(el.id)} onKeyDown={event => keyboard(event, el)}
        onDoubleClick={() => { if (interactive && el.kind === 'text') document.getElementById('element-text')?.focus() }} style={{
        left: el.x, top: el.y, width: el.width, height: el.height, zIndex: el.z_index,
        ...(el.kind === 'text' ? { fontSynthesis: el.text_style ? 'none' : undefined, fontFamily: textFont(theme, el), textAlign: el.text_align, lineHeight: el.line_height ?? undefined, color: el.color, fontSize: el.font_size, fontWeight: el.weight } : el.kind === 'shape' && !el.vector ? { background: el.container_style === 'plain' ? 'transparent' : el.fill, borderRadius: el.radius } : {}), ...effectStyles(el),
      }}>{el.vector ? <svg viewBox="0 0 1000 1000" preserveAspectRatio="none" style={{display:'block',width:'100%',height:'100%'}} opacity={el.vector.opacity} aria-hidden="true">
        {el.vector.contours.map((line,i) => el.vector?.mode === 'solid'
          ? <polygon key={i} fill={el.fill} points={line.join(' ')}/>
          : <polyline key={i} fill="none" stroke={el.fill} strokeWidth={el.stroke_width} strokeLinejoin="round" points={line.join(' ')}/>)}
      </svg> : el.kind === 'text' ? textSegments(el).map((part,i) => <span key={i} style={{fontWeight:part.weight || undefined,color:part.color || undefined}}>{part.text}</span>) : el.kind === 'icon' ? <NativeIcon element={el}/> : el.kind === 'image' ? <PhotoFrameContent element={el}>{projectId && el.asset_id ? <AssetImage projectId={projectId} element={el}/> : <div className="image-placeholder" style={{ background: theme.surface, color: theme.foreground }}><ImageIcon size={40}/><span>{t.imagePending}</span></div>}</PhotoFrameContent> : null}</div>)}
      {(slide.ai?.provider === 'mock' || slide.elements.some(el => el.ai?.provider === 'mock')) && <span className="canvas-mock-tag" style={{ color: theme.foreground }}>MOCK</span>}
      {interactive && selected && selected.kind !== 'connector' && scale > 0 && <div className="element-selection" style={{ left: selected.x, top: selected.y, width: selected.width, height: selected.height, borderWidth: 2 / scale, transform: selected.effects?.rotation ? `rotate(${selected.effects.rotation}deg)` : undefined }}>
        <button className="resize-handle" aria-label={t.resizeElement} style={{ width: 12 / scale, height: 12 / scale, bottom: -6 / scale, right: -6 / scale }}
          onPointerDown={event => start(event, selected, true)} onPointerMove={move} onPointerUp={() => { gesture.current = null }} onPointerCancel={() => { gesture.current = null }} onKeyDown={event => keyboard(event, selected, true)}/>
      </div>}
    </div>
  </div>
}
