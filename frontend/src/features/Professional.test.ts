import { expect, it } from 'vitest'
import type { DesignTemplate } from '../types'
import { recommend, selectProfessional } from './Professional'

function family(key:string):DesignTemplate {
  return {id:key,name:key,professional:{key}} as DesignTemplate
}

it('matches only available professional families to a topic',()=>{
  const rows=[family('press'),family('north'),family('phase')]
  expect(recommend(rows,'Сервер и нейросети для вычислений')?.id).toBe('phase')
  expect(recommend(rows,'Пилот проекта и бюджет')?.id).toBe('north')
  expect(recommend([], 'Research')).toBeUndefined()
})

it('clears competing strategies but retains individual image choices',()=>{
  const result=selectProfessional({style:'custom',composition_engine:'v2',semantic_design:true,
    deck_director:'v1',experimental_design:'kimi-editorial-v1',slide_image_policies:{2:'off'},
    include_images:true,template_tint:'#EEF2FF'},family('atelier'))
  expect(result).toMatchObject({style:'template',template_id:'atelier',deck_director:'legacy',
    experimental_design:'legacy',composition_engine:'legacy',template_tint:null,include_images:true,
    slide_image_policies:{2:'off'}})
})
