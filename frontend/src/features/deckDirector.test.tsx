import { fireEvent,render,screen } from '@testing-library/react'
import { describe,it,expect,vi } from 'vitest'
import { DeckDirectorOptions } from './DeckDirectorOptions'
import { DeckScenario } from './DeckScenario'
import { useStudio } from '../store'
import type { DeckVisualPlan } from '../types'

describe('deck director',()=>{
 it('enables planning and persists a family lock; disable clears locks',()=>{
  useStudio.setState({language:'ru'});const onChange=vi.fn(),slides=[{title:'Источник',purpose:'Проверка',bullets:['Проверить'],notes:'',image_prompt:''}]
  const {rerender}=render(<DeckDirectorOptions value={{style:'midnight'}} onChange={onChange} slides={slides}/>);
  fireEvent.click(screen.getByLabelText('Глобальный визуальный сценарий'));expect(onChange.mock.lastCall?.[0].deck_director).toBe('v1')
  rerender(<DeckDirectorOptions value={{style:'midnight',deck_director:'v1'}} onChange={onChange} slides={slides}/>);
  fireEvent.change(screen.getByLabelText('Композиция слайда 1'),{target:{value:'cover'}});expect(onChange.mock.lastCall?.[0].director_locks[1].family).toBe('cover')
  fireEvent.click(screen.getByLabelText('Глобальный визуальный сценарий'));expect(onChange.mock.lastCall?.[0].director_locks).toEqual({})
 })
 it('shows native semantic purpose and resource reasons safely',()=>{
  useStudio.setState({language:'ru'});const plan={version:'1.0',storytelling_strategy:'Сначала цель',consistency_requirements:'Сохранить шрифты',media_strategy:'Схемы по смыслу',slides:[{slide_position:1,narrative_role:'process',design_reason:'Три связанных шага',preferred_compositions:['process'],preferred_grammar:'numbered_steps',icons:['document'],resource:{kind:'native_diagram',purpose:'<script>untrusted</script>'}}]} as DeckVisualPlan
  render(<DeckScenario plan={plan}/>);expect(screen.getByText('1. Процесс')).toBeTruthy();expect(screen.getByText('<script>untrusted</script>')).toBeTruthy();expect(document.querySelector('script')).toBeNull()
 })
})
