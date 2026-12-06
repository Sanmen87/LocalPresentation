import { useQuery } from '@tanstack/react-query'
import { api } from '../api'
import { useStudio } from '../store'
import type { AssetSettings,ImageProviders } from '../types'

export const invalidImageSettings=(s?:AssetSettings)=>!!s&&s.engine!=='legacy'&&s.mode!=='manual'&&(
  ((s.engine==='v1'||s.quality_mode!=='quality')&&!s.checkpoint)||
  (s.engine==='v2'&&s.quality_mode!=='fast'&&s.quality_mode!==undefined&&!s.research_acknowledged))

export function ImageEngineOptions({value,onChange}:{value:AssetSettings;onChange:(p:Partial<AssetSettings>)=>void}) {
  const ru=useStudio(s=>s.language)==='ru'
  const catalog=useQuery({queryKey:['image-providers'],queryFn:()=>api<ImageProviders>('/image-providers'),staleTime:5000,retry:false})
  const experimental=catalog.data?.providers?.filter(p=>p.experimental&&p.enabled)||[]
  const provider=catalog.data?.providers?.find(p=>p.id===(value.quality_provider||'qwen-image21-turbo'))
  const quality=value.quality_mode||'fast'
  return <>
    <label>{ru?'Движок изображений':'Image engine'}<select value={value.engine} onChange={e=>onChange({engine:e.target.value as AssetSettings['engine']})}><option value="v1">SDXL v1</option><option value="v2">Multi-provider v2 · Experimental</option></select></label>
    {value.engine==='v2'&&<><label>{ru?'Режим качества':'Quality mode'}<select value={quality} onChange={e=>onChange({quality_mode:e.target.value as AssetSettings['quality_mode']})}><option value="fast">{ru?'Быстро · SDXL':'Fast · SDXL'}</option><option value="quality" disabled={!experimental.length}>{ru?'Качество · выбранный провайдер':'Quality · selected provider'}</option><option value="hybrid" disabled={!experimental.length}>{ru?'Гибрид · по смыслу и прозрачности':'Hybrid · semantic complexity and alpha'}</option></select></label>
    {quality!=='fast'&&<><label>{ru?'Провайдер качества':'Quality provider'}<select value={value.quality_provider||'qwen-image21-turbo'} onChange={e=>onChange({quality_provider:e.target.value})}>{experimental.map(p=><option key={p.id} value={p.id}>{p.label}</option>)}</select></label>
      <p className="form-help">{ru?'Qwen: фиксированные 8 шагов, CFG 1, Euler, официальный Turbo schedule, CPU VAE.':'Qwen: fixed 8 steps, CFG 1, Euler, official Turbo schedule, CPU VAE.'}</p>
      <p><a href={provider?.license.url} target="_blank" rel="noreferrer">Qwen Research License</a> — {ru?'Только некоммерческое исследование и оценка. Коммерческая лицензия оформляется отдельно.':'Non-commercial research/evaluation. Separate commercial permission required.'}</p>
      <label className="checkbox-label"><input type="checkbox" checked={!!value.research_acknowledged} onChange={e=>onChange({research_acknowledged:e.target.checked,usage_mode:'research'})}/>{ru?'Подтверждаю исследовательское использование экспериментального Qwen':'Confirm research use of experimental Qwen'}</label>
      {!provider?.status.connected&&<p role="status">{provider?.status.error|| (ru?'Провайдер недоступен':'Provider unavailable')}</p>}
    </>}{catalog.error&&<p role="alert">{catalog.error.message}</p>}
    <p className="form-help">{ru?'Промпты сохраняются без изменения исходного смысла. Провайдеры выполняются группами; решение и параметры фиксируются для продолжения задач.':'Canonical prompts are preserved. Provider routing and parameters are frozen; images execute in provider groups.'}</p></>}
  </>
}
