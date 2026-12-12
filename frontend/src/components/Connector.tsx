import type { Element } from '../types'
import { connectorPoints } from '../features/connectors'
import { useText } from '../i18n'

export function Connector({ element: el, elements, interactive, selected, onSelect, onDelete }: {
  element: Element; elements: Element[]; interactive: boolean; selected: boolean; onSelect?: (id: string) => void; onDelete?: (id: string) => void
}) {
  const t = useText()
  return <svg className="slide-connector" data-element-id={el.id} data-kind="connector" width={el.width} height={el.height} viewBox={`0 0 ${el.width} ${el.height}`}
    style={{ position: 'absolute', inset: 0, zIndex: el.z_index, pointerEvents: 'none' }} role={interactive ? 'button' : undefined}
    tabIndex={interactive ? 0 : undefined} aria-label={t.connection} aria-pressed={interactive ? selected : undefined}
    onKeyDown={e => { if (!interactive) return; if (['Delete', 'Backspace'].includes(e.key)) { e.preventDefault(); onDelete?.(el.id) }; if (['Enter', ' '].includes(e.key)) { e.preventDefault(); onSelect?.(el.id) } }}>
    <defs><marker id={`arrow-${el.id}`} markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto" markerUnits="strokeWidth" viewBox="0 0 10 6"><path d="M0,0 L8,3 L0,6" fill="none" stroke={el.color} strokeWidth="1.5"/></marker></defs>
    {interactive && <polyline points={connectorPoints(el, elements)} fill="none" stroke="transparent" strokeWidth={18} style={{ pointerEvents: 'stroke', cursor: 'pointer' }} onClick={() => onSelect?.(el.id)}/>}
    <polyline points={connectorPoints(el, elements)} fill="none" stroke={el.color} strokeWidth={(el.stroke_width || 3) + (selected ? 2 : 0)} strokeLinejoin="round" markerEnd={`url(#arrow-${el.id})`}/>
  </svg>
}
