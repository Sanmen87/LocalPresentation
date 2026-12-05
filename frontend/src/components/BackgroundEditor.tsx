import { useText } from '../i18n'
import type { BackgroundStyle, GradientLayer } from '../types'
import { backgroundCss, newLayer, softCorners } from '../features/backgrounds'

export function BackgroundEditor({ color, style, disabled, onChange }: {
  color: string; style?: BackgroundStyle | null; disabled?: boolean; onChange: (color: string, style: BackgroundStyle | null) => void
}) {
  const t = useText()
  function layerChange(index: number, patch: Partial<GradientLayer>) {
    const next = structuredClone(style!); Object.assign(next.layers[index], patch); onChange(color, next)
  }
  function stopChange(layerIndex: number, stopIndex: number, field: 'color' | 'opacity' | 'offset', value: string | number) {
    const next = structuredClone(style!); Object.assign(next.layers[layerIndex].stops[stopIndex], { [field]: value })
    if (field === 'offset') next.layers[layerIndex].stops.sort((a, b) => a.offset - b.offset)
    onChange(color, next)
  }
  return <fieldset className="background-editor" disabled={disabled}>
    <div className="background-preview" aria-label={t.backgroundPreview} style={{ background: backgroundCss(color, style) }}/>
    <label>{t.baseColor}<input type="color" value={color} onChange={event => onChange(event.target.value, style || null)}/></label>
    <div className="background-presets"><button type="button" className="button secondary small" onClick={() => onChange(color, null)}>{t.solidBackground}</button><button type="button" className="button secondary small" onClick={() => onChange('#FFFFFF', softCorners())}>{t.softCorners}</button><button type="button" className="button secondary small" onClick={() => onChange(color, { layers: [newLayer('linear')] })}>{t.linearGradient}</button></div>
    <label>{t.backgroundPattern}<select value={style?.pattern?.kind || ''} onChange={event => onChange(color, { layers: style?.layers || [], ...style, pattern: event.target.value ? { kind: event.target.value as 'grid' | 'dots', color: '#487FB4', opacity: .06, spacing: 40, thickness: 1 } : null })}><option value="">{t.noPattern}</option><option value="grid">{t.gridPattern}</option><option value="dots">{t.dotsPattern}</option></select></label>
    {style?.pattern && <div className="pattern-controls"><label>{t.patternColor}<input type="color" value={style.pattern.color} onChange={event => onChange(color, { ...style, pattern: { ...style.pattern!, color: event.target.value } })}/></label><label>{t.gradientOpacity}<input type="range" min={0} max={1} step={.01} value={style.pattern.opacity} onChange={event => onChange(color, { ...style, pattern: { ...style.pattern!, opacity: Number(event.target.value) } })}/></label><label>{t.patternSpacing}<input type="range" min={12} max={120} value={style.pattern.spacing} onChange={event => onChange(color, { ...style, pattern: { ...style.pattern!, spacing: Number(event.target.value) } })}/></label><label>{t.patternThickness}<input type="range" min={.5} max={3} step={.1} value={style.pattern.thickness} onChange={event => onChange(color, { ...style, pattern: { ...style.pattern!, thickness: Number(event.target.value) } })}/></label></div>}
    {(style?.layers || []).map((layer, index) => <details className="gradient-layer" key={index} open>
      <summary>{t.gradientLayer} {index + 1}</summary>
      <label>{t.gradientKind}<select value={layer.kind} onChange={event => layerChange(index, { kind: event.target.value as GradientLayer['kind'] })}><option value="radial">{t.radialGradient}</option><option value="linear">{t.linearGradient}</option></select></label>
      {layer.kind === 'radial' && <label>{t.gradientShape}<select value={layer.shape || 'circle'} onChange={event => layerChange(index, { shape: event.target.value as 'circle' | 'ellipse' })}><option value="circle">{t.circleGradient}</option><option value="ellipse">{t.ellipseGradient}</option></select></label>}
      {layer.kind === 'radial' ? <div className="property-row"><label>{t.centerX}<input type="number" min={0} max={100} value={layer.center_x} onChange={event => layerChange(index, { center_x: Math.min(100, Math.max(0, Number(event.target.value))) })}/></label><label>{t.centerY}<input type="number" min={0} max={100} value={layer.center_y} onChange={event => layerChange(index, { center_y: Math.min(100, Math.max(0, Number(event.target.value))) })}/></label></div> : <label>{t.gradientAngle}<input type="range" min={0} max={360} value={layer.angle} onChange={event => layerChange(index, { angle: Number(event.target.value) })}/></label>}
      <label>{t.gradientSpread}<input type="range" min={10} max={200} value={layer.spread} onChange={event => layerChange(index, { spread: Number(event.target.value) })}/></label>
      {layer.stops.map((stop, at) => <div className="gradient-stop" key={at}>
        <label>{t.gradientColor} {index + 1}.{at + 1}<input type="color" value={stop.color} onChange={event => stopChange(index, at, 'color', event.target.value)}/></label>
        <label>{t.gradientOpacity}<input type="range" min={0} max={1} step={.01} value={stop.opacity} onChange={event => stopChange(index, at, 'opacity', Number(event.target.value))}/></label>
        <label>{t.gradientOffset}<input type="number" min={0} max={100} value={stop.offset} onChange={event => stopChange(index, at, 'offset', Math.min(100, Math.max(0, Number(event.target.value))))}/></label>
        <button type="button" className="text-button" aria-label={`${t.removeStop} ${index + 1}.${at + 1}`} disabled={layer.stops.length <= 2} onClick={() => layerChange(index, { stops: layer.stops.filter((_, n) => n !== at) })}>×</button>
      </div>)}
      <button type="button" className="text-button" disabled={layer.stops.length >= 8} onClick={() => layerChange(index, { stops: [...layer.stops, { color: '#FFFFFF', opacity: 0, offset: 100 }] })}>{t.addStop}</button>
      <button type="button" className="text-button" onClick={() => onChange(color, { ...style, layers: style!.layers.filter((_, at) => at !== index) })}>{t.removeLayer}</button>
    </details>)}
    <button type="button" className="button secondary small" disabled={(style?.layers.length || 0) >= 4} onClick={() => onChange(color, { ...style, layers: [...(style?.layers || []), newLayer()] })}>{t.addGradient}</button>
  </fieldset>
}
