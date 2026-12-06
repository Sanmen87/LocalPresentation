import type { Element, ObjectProtection } from '../types'
import { useStudio } from '../store'

export function ObjectProtectionControls({ element, onChange }: { element: Element; onChange: (patch: Partial<Element>) => void }) {
  const ru = useStudio(s => s.language) === 'ru'
  const value = element.protection || { version: '1.0' as const, provenance: 'user' as const, layout: false, style: false, content: false }
  const flags: [keyof Pick<ObjectProtection, 'layout' | 'style' | 'content'>, string][] = [
    ['layout', ru ? 'Положение и размер' : 'Position and size'],
    ['style', ru ? 'Оформление' : 'Appearance'],
    ['content', ru ? 'Содержание' : 'Content'],
  ]
  return <fieldset><legend>{ru ? 'Сохранить при автокомпоновке' : 'Preserve during automatic layout'}</legend>
    {flags.map(([key, label]) => <label className="checkbox-row" key={key}>
      <input type="checkbox" checked={value[key]} onChange={event => onChange({ protection: { ...value, provenance: 'user', [key]: event.target.checked } })}/>{label}
    </label>)}
    <small>{ru ? 'Ручное редактирование доступно. Для старых объектов оформление без явной защиты сохраняется не во всех случаях.' : 'Manual editing remains available. Legacy objects without explicit protection may be restyled.'}</small>
  </fieldset>
}
