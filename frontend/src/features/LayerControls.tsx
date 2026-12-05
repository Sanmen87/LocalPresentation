import { ArrowDown, ArrowDownToLine, ArrowUp, ArrowUpToLine, Layers3 } from 'lucide-react'
import { useText } from '../i18n'
import { useWorkflowText } from './workflowText'
import { orderedElements } from './layers'
import type { LayerAction } from './layers'
import type { Element } from '../types'

export function LayerControls({ elements, selectedId, disabled, onMove, onLayers }: {
  elements: Element[]; selectedId: string; disabled: boolean; onMove: (action: LayerAction) => void; onLayers?: () => void
}) {
  const t = useText(); const w = useWorkflowText(); const ordered = orderedElements(elements)
  const index = ordered.findIndex(e => e.id === selectedId); const selected = ordered[index]
  const lowestText = ordered.findIndex(e => e.kind === 'text')
  const actions = [
    { action: 'back' as const, label: t.sendBack, Icon: ArrowDownToLine, inactive: index <= 0 },
    { action: 'backward' as const, label: w.layerBackward, Icon: ArrowDown, inactive: index <= 0 },
    { action: 'forward' as const, label: w.layerForward, Icon: ArrowUp, inactive: index < 0 || index === ordered.length - 1 },
    { action: 'front' as const, label: t.bringFront, Icon: ArrowUpToLine, inactive: index < 0 || index === ordered.length - 1 },
  ]
  return <div className="object-layer-controls" role="group" aria-label={w.layerOrder}>
    {onLayers && <button className="button secondary small" type="button" onClick={onLayers}><Layers3 size={15}/>{w.layers}</button>}
    {actions.map(({ action, label, Icon, inactive }) => <button key={action} type="button" className="icon-button" title={label} aria-label={label} disabled={disabled || inactive} onClick={() => onMove(action)}><Icon size={17}/></button>)}
    {selected?.kind !== 'text' && <button type="button" className="button secondary small" disabled={disabled || lowestText < 0 || index < lowestText} onClick={() => onMove('under-text')}>{w.underText}</button>}
  </div>
}
