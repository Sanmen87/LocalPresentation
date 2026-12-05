import { afterEach,it,expect } from 'vitest'
import { cleanup,render,fireEvent,screen } from '@testing-library/react'
import { useState } from 'react'
import { NativeIcon } from '../components/NativeIcon'
import { ArtDirectionOptions } from './ArtDirectionOptions'
import { useStudio } from '../store'
import type { Element,DesignSelection } from '../types'
afterEach(cleanup)
it('renders a local editable icon and badge with no external asset or user markup',()=>{
 const e={kind:'icon',icon_id:'step-1',icon_badge:true,color:'#123456',stroke_width:2,alt:'<script>Untrusted</script>'} as Element
 const {container}=render(<NativeIcon element={e}/>);expect(container.querySelector('path')).not.toBeNull();expect(container.querySelector('circle')).not.toBeNull();expect(container.querySelector('script')).toBeNull();expect(container.querySelector('img')).toBeNull();expect(container.querySelector('svg')).toHaveAttribute('stroke','#123456')
})
it('keeps artistic direction opt-in and offers six parameterized styles',()=>{
 useStudio.setState({language:'en'})
 function Harness(){const [value,onChange]=useState<DesignSelection>({style:'editorial'});return <ArtDirectionOptions value={value} onChange={onChange}/>}
 render(<Harness/>);expect(screen.queryByRole('combobox')).toBeNull();fireEvent.click(screen.getByRole('checkbox'));expect(screen.getAllByRole('option')).toHaveLength(6);fireEvent.change(screen.getByRole('combobox'),{target:{value:'technical'}});expect(screen.getByRole('combobox')).toHaveValue('technical')
})
