import type { CanvasSpec } from '../types'
import { canvasPreset } from '../features/canvas'
import { useStudio } from '../store'

export function CanvasPicker({ value, onChange, disabled = false }: { value?: CanvasSpec | null; onChange: (canvas?: CanvasSpec) => void; disabled?: boolean }) {
  const ru = useStudio(s => s.language) === 'ru'
  const selected = !value ? 'legacy' : value.preset === 'a4' ? `a4-${value.width > value.height ? 'landscape' : 'portrait'}` : value.preset || 'custom'
  return <fieldset className="canvas-picker" disabled={disabled}><legend>{ru ? 'Формат страницы' : 'Page format'}</legend>
    <label>{ru ? 'Размер' : 'Size'}<select aria-label={ru ? 'Формат страницы' : 'Page format'} value={selected} onChange={event => onChange(canvasPreset(event.target.value))}>
      <option value="legacy">16:9 · 1280 × 720</option><option value="4:3">4:3 · 1024 × 768</option>
      <option value="a4-portrait">A4 · {ru ? 'книжная' : 'portrait'}</option><option value="a4-landscape">A4 · {ru ? 'альбомная' : 'landscape'}</option>
      <option value="square">1:1 · 900 × 900</option><option value="9:16">9:16 · 720 × 1280</option><option value="custom">{ru ? 'Свой размер' : 'Custom'}</option>
    </select></label>
    {value?.preset === 'custom' && <div className="form-row">{(['width', 'height'] as const).map(key => <label key={key}>{key === 'width' ? ru ? 'Ширина' : 'Width' : ru ? 'Высота' : 'Height'}<input type="number" required min={1} value={value[key]} onChange={event => onChange({ ...value, [key]: Number(event.target.value), orientation: undefined })}/></label>)}<label>{ru ? 'Единицы' : 'Units'}<select value={value.unit} onChange={event => onChange({ ...value, unit: event.target.value as CanvasSpec['unit'] })}><option>px</option><option>mm</option><option>pt</option></select></label></div>}
    {value && <label>{ru ? 'Плотность PNG' : 'PNG density'}<select value={value.raster_dpi ?? 144} onChange={event => onChange({ ...value, raster_dpi: Number(event.target.value) })}>{[72,96,144,192,300].map(dpi => <option key={dpi} value={dpi}>{dpi} DPI</option>)}</select></label>}
    {disabled && <p className="form-help">{ru ? 'Формат задаётся при создании проекта. Существующие объекты сохраняют свои координаты.' : 'Choose the format when creating a project. Existing object coordinates are preserved.'}</p>}
  </fieldset>
}
