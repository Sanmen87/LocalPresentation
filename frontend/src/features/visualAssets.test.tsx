import { fireEvent,render,screen,waitFor } from '@testing-library/react'
import { QueryClient,QueryClientProvider } from '@tanstack/react-query'
import { describe,it,expect,vi } from 'vitest'
import { AssetOptions } from './AssetOptions'
import { AssetReport } from './AssetReport'
import { useStudio } from '../store'
import { api } from '../api'
import type { AssetPlan,Run } from '../types'
vi.mock('../api',()=>({api:vi.fn(async()=>({connected:true,checkpoints:['installed.safetensors']}))}))
const wrapper=({children}:{children:React.ReactNode})=><QueryClientProvider client={new QueryClient({defaultOptions:{queries:{retry:false}}})}>{children}</QueryClientProvider>
describe('visual assets workflow',()=>{
 it('is opt in and never silently selects an installed model',async()=>{
  useStudio.setState({language:'ru'});const onChange=vi.fn()
  const {rerender}=render(<AssetOptions value={{style:'midnight'}} onChange={onChange}/>,{wrapper})
  fireEvent.click(screen.getByLabelText('Визуальные ресурсы всей презентации'));expect(onChange.mock.lastCall?.[0].asset_settings).toMatchObject({engine:'v1',mode:'manual',checkpoint:''})
  const value={style:'midnight' as const,asset_settings:{engine:'v1' as const,mode:'automatic' as const,checkpoint:'',variants:2,steps:16,profile:'conservative' as const}}
  rerender(<AssetOptions value={value} onChange={onChange}/>)
  await screen.findByText('installed.safetensors');expect((screen.getByLabelText('Установленная модель SDXL') as HTMLSelectElement).value).toBe('')
  fireEvent.change(screen.getByLabelText('Установленная модель SDXL'),{target:{value:'installed.safetensors'}})
  expect(onChange.mock.lastCall?.[0].asset_settings.checkpoint).toBe('installed.safetensors')
 })
 it('requires explicit optional omission and submits the reviewed revision',async()=>{
  useStudio.setState({language:'ru'});vi.mocked(api).mockClear()
  const run={id:'run',project_id:'project',status:'awaiting_selection'} as Run
  const plan={version:'1.0',source_hash:'x',imagery_style:{},resources:[{resource_id:'s1-image1',job_id:'reviewed-job',slide_position:1,category:'conceptual_illustration',status:'awaiting_selection',required:false,provider:'comfyui',reason:'<script>data</script>'}]} as AssetPlan
  render(<AssetReport run={run} plan={plan} jobs={[]} revision={7}/>,{wrapper})
  expect((screen.getByText('Продолжить с выбранными изображениями') as HTMLButtonElement).disabled).toBe(true)
  expect(document.querySelector('script')).toBeNull()
  fireEvent.click(screen.getByText('Продолжить без этого изображения'))
  await waitFor(()=>expect(api).toHaveBeenCalledWith('/runs/run/assets/select','POST',{revision:7,resource_id:'s1-image1',variant:null,expected_job_id:'reviewed-job'}))
 })
})
