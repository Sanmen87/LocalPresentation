import { useEffect, useId, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import type { KeyboardEvent } from 'react'
import { Check, ChevronDown } from 'lucide-react'
import { builtInFonts, fontAlias } from '../features/fonts'
import { fetchFont } from '../api'
import { useStudio } from '../store'
import type { FontAsset } from '../types'
import './FontPicker.css'

export function FontPicker({ label, value, onChange, disabled = false, inherit, fonts = [], projectId, sampleText }: {
  label: string; value: string; onChange: (value: string) => void; disabled?: boolean;
  inherit?: { label: string; family: string }; fonts?: FontAsset[]; projectId?: string; sampleText?: string
}) {
  const ru = useStudio(state => state.language) === 'ru'
  const text = ru ? { search: 'Найти шрифт', sample: 'Пример текста · Aa Бб 123', none: 'Шрифты не найдены', loading: 'Загрузка…', failed: 'Превью недоступно' }
    : { search: 'Find a font', sample: 'Sample text · Aa Bb 123', none: 'No matching fonts', loading: 'Loading…', failed: 'Preview unavailable' }
  const id = useId(); const trigger = useRef<HTMLButtonElement>(null); const popup = useRef<HTMLDivElement>(null)
  const [open, setOpen] = useState(false); const [query, setQuery] = useState(''); const [active, setActive] = useState(0)
  const [requested, setRequested] = useState(false); const [loaded, setLoaded] = useState<string[]>([]); const [failed, setFailed] = useState<string[]>([])
  const [placement, setPlacement] = useState<{ root: HTMLElement; left: number; top: number; width: number; height: number } | null>(null)
  const options = [
    ...(inherit ? [{ value: '', label: inherit.label, family: inherit.family, asset: '' }] : []),
    ...builtInFonts.map(f => ({ value: f, label: f, family: `"${f}", sans-serif`, asset: '' })),
    ...fonts.map(f => ({ value: `asset:${f.id}`, label: f.face || f.family, family: `"${fontAlias(f.id)}", sans-serif`, asset: f.id })),
  ]
  const current = options.find(o => o.value === value)
  const visible = options.filter(o => o.label.toLocaleLowerCase().includes(query.trim().toLocaleLowerCase()))
  const sample = sampleText?.trim().replace(/\s+/g, ' ').slice(0, 90) || text.sample
  const fontIds = fonts.map(f => f.id).sort().join(',')
  useEffect(() => {
    if (!requested || !projectId || !fontIds) return
    let live = true; const faces: FontFace[] = []; setLoaded([]); setFailed([])
    for (const fid of fontIds.split(',')) {
      fetchFont(projectId, fid).then(content => new FontFace(fontAlias(fid), content, { weight: '100 900' }).load()).then(face => {
        if (live) { document.fonts.add(face); faces.push(face); setLoaded(ids => [...ids, fid]) }
      }).catch(() => { if (live) setFailed(ids => [...ids, fid]) })
    }
    return () => { live = false; faces.forEach(face => document.fonts.delete(face)) }
  }, [requested, projectId, fontIds])
  function close(focus = false) { setOpen(false); setPlacement(null); if (focus) trigger.current?.focus() }
  function show() { setPlacement(null); setQuery(''); setActive(Math.max(0, options.findIndex(o => o.value === value))); setRequested(true); setOpen(true) }
  function choose(chosen: string) { onChange(chosen); close(true) }
  useEffect(() => {
    if (!open) return
    if (disabled) { setOpen(false); return }
    const place = () => {
      const button = trigger.current; if (!button) return
      const anchor = button.getBoundingClientRect(); const dialog = button.closest<HTMLElement>('[role=dialog]')
      const bounds = dialog?.getBoundingClientRect()
      const leftEdge = Math.max(8, (bounds?.left || 0) + 8); const rightEdge = Math.min(innerWidth - 8, bounds ? bounds.right - 8 : innerWidth - 8)
      const topEdge = Math.max(8, bounds ? bounds.top + 8 : 8); const bottomEdge = Math.min(innerHeight - 8, bounds ? bounds.bottom - 8 : innerHeight - 8)
      if (anchor.bottom < topEdge || anchor.top > bottomEdge) { setOpen(false); return }
      const width = Math.min(Math.max(anchor.width, 290), rightEdge - leftEdge)
      const below = bottomEdge - anchor.bottom - 6; const above = anchor.top - topEdge - 6
      const upwards = below < 300 && above > below; const height = Math.min(360, Math.max(80, upwards ? above : below))
      const left = Math.max(leftEdge, Math.min(anchor.left, rightEdge - width))
      const top = upwards ? anchor.top - height - 6 : anchor.bottom + 6
      setPlacement({ root: dialog || document.body, left: dialog ? left - bounds!.left + dialog.scrollLeft : left,
        top: dialog ? top - bounds!.top + dialog.scrollTop : top, width, height })
    }
    const outside = (event: Event) => {
      const node = event.target as Node
      if (!trigger.current?.contains(node) && !popup.current?.contains(node)) close()
    }
    place(); document.addEventListener('pointerdown', outside, true); document.addEventListener('focusin', outside)
    window.addEventListener('resize', place); document.addEventListener('scroll', place, true)
    return () => { document.removeEventListener('pointerdown', outside, true); document.removeEventListener('focusin', outside); window.removeEventListener('resize', place); document.removeEventListener('scroll', place, true) }
  }, [open, disabled])
  useEffect(() => { if (open) document.getElementById(`${id}-option-${active}`)?.scrollIntoView?.({ block: 'nearest' }) }, [active, open, id, placement?.height])
  function keyboard(event: KeyboardEvent) {
    if (event.key === 'Escape' && open) { event.preventDefault(); event.stopPropagation(); close(true); return }
    if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) {
      event.preventDefault()
      if (!open) { show(); return }
      setActive(index => event.key === 'Home' ? 0 : event.key === 'End' ? Math.max(0, visible.length - 1) : Math.max(0, Math.min(visible.length - 1, index + (event.key === 'ArrowDown' ? 1 : -1))))
    } else if (event.key === 'Enter' || event.key === ' ' && event.target === trigger.current) {
      event.preventDefault(); if (!open) show(); else if (visible[active]) choose(visible[active].value)
    }
  }
  return <div className="font-picker" data-escape-boundary={open ? '' : undefined}>
    <span className="font-picker-label">{label}</span>
    <button type="button" className="font-picker-trigger" ref={trigger} role="combobox" data-font-value={value} aria-label={label} aria-haspopup="listbox"
      aria-expanded={open} aria-controls={open ? `${id}-list` : undefined} aria-activedescendant={open && visible[active] ? `${id}-option-${active}` : undefined}
      aria-describedby={`${id}-current`}
      disabled={disabled} onClick={() => open ? close() : show()} onKeyDown={keyboard}>
      <span className="font-picker-current" style={{ fontFamily: current?.family }}><span id={`${id}-current`}>{current?.label || value}</span><small aria-hidden="true">{ru ? 'Aa Бб' : 'Aa Bb'}</small></span><ChevronDown size={16}/>
    </button>
    {open && placement && createPortal(<div ref={popup} className="font-picker-popup" data-escape-boundary="" style={{ position: placement.root === document.body ? 'fixed' : 'absolute', left: placement.left, top: placement.top, width: placement.width, height: placement.height }} onKeyDown={keyboard}>
      <input type="search" aria-label={text.search} placeholder={text.search} value={query} onChange={event => { setQuery(event.target.value); setActive(0) }}/>
      <div role="listbox" aria-label={label} id={`${id}-list`} className="font-picker-options">
        {visible.map((option, index) => <div role="option" aria-label={option.label} data-font-value={option.value} id={`${id}-option-${index}`} key={option.value} aria-selected={value === option.value}
          className={`font-picker-option ${active === index ? 'active' : ''}`} onPointerMove={() => setActive(index)} onMouseDown={event => event.preventDefault()} onClick={() => choose(option.value)}>
          <div className="font-option-heading"><span style={{ fontFamily: option.family }}>{option.label}</span>{value === option.value && <Check size={15}/>}</div>
          <span className="font-option-sample" style={{ fontFamily: option.family }}>{option.asset && failed.includes(option.asset) ? text.failed : option.asset && !loaded.includes(option.asset) ? text.loading : sample}</span>
        </div>)}
        {!visible.length && <p className="font-picker-empty">{text.none}</p>}
      </div>
    </div>, placement.root)}
  </div>
}
