import { useState } from 'react'
import { afterEach,expect,it } from 'vitest'
import { cleanup,fireEvent,render,screen } from '@testing-library/react'
import { DesignMediaOptions } from './DesignMediaOptions'
import { useStudio } from '../store'
import type { DesignSelection,OutlineSlide } from '../types'
afterEach(cleanup)
it('keeps global and per-slide media choices separate and can explicitly require a slot',()=>{
  useStudio.setState({language:'ru'})
  function Harness(){const [v,setV]=useState<DesignSelection>({style:'editorial',include_images:true,image_policy:'auto'});return <><DesignMediaOptions value={v} onChange={setV} slides={[{title:'Оборудование'} as OutlineSlide]}/><output>{JSON.stringify(v)}</output></>}
  render(<Harness/>);fireEvent.click(screen.getByText('Настроить изображения по слайдам'))
  fireEvent.change(screen.getByRole('combobox',{name:'1. Оборудование'}),{target:{value:'required'}})
  expect(JSON.parse(screen.getByRole('status').textContent!)).toMatchObject({image_policy:'auto',slide_image_policies:{1:'required'}})
  fireEvent.change(screen.getByRole('combobox',{name:'Изображения в смысловом дизайне'}),{target:{value:'off'}})
  expect(screen.getByRole('combobox',{name:'1. Оборудование'})).toBeDisabled()
})
