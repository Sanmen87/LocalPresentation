import { useQuery } from '@tanstack/react-query'
import { api } from '../api'
import { useStudio } from '../store'
import { ImageEngineOptions } from './ImageEngineOptions'
import type { AssetSettings,DesignSelection,ImageStatus,ImageProviders } from '../types'
const defaults:AssetSettings={engine:'legacy',mode:'manual',checkpoint:'',variants:2,steps:16,profile:'conservative'}
export function AssetOptions({value,onChange}:{value:DesignSelection;onChange:(v:DesignSelection)=>void}) {
 const ru=useStudio(s=>s.language)==='ru',s=value.asset_settings||defaults,enabled=s.engine==='v1'||s.engine==='v2'
 const status=useQuery({queryKey:['image-status'],queryFn:()=>api<ImageStatus>('/images/status'),enabled,staleTime:5000,retry:false})
 const catalog=useQuery({queryKey:['image-providers'],queryFn:()=>api<ImageProviders>('/image-providers'),staleTime:5000,retry:false})
 const patch=(p:Partial<AssetSettings>)=>onChange({...value,asset_settings:{...s,...p}})
 return <div><label className="checkbox-label"><input type="checkbox" checked={enabled} onChange={e=>patch(e.target.checked?(catalog.data?.default==='qwen-image21-turbo'?{engine:'v2',quality_mode:'quality',quality_provider:'qwen-image21-turbo'}:{engine:'v1'}):{engine:'legacy'})}/>{ru?'Визуальные ресурсы всей презентации':'Deck visual assets'}</label>{enabled&&<>
 <label>{ru?'Создание изображений':'Image automation'}<select value={s.mode} onChange={e=>patch({mode:e.target.value as AssetSettings['mode']})}><option value="manual">{ru?'Вручную в редакторе':'Manual in editor'}</option><option value="automatic">{ru?'Автоматически — один вариант':'Automatic — one variant'}</option><option value="assisted">{ru?'Варианты с моим выбором':'Assisted selection'}</option></select></label>
 <p className="form-help">{ru?'Изображения создаются только там, где запланированы по смыслу. Для отдельного слайда можно выбрать «Без нового изображения» выше. Обязательный сбой остановит публикацию.':'Only meaningfully planned images are generated. Per-slide policies above can turn new images off. A required failure prevents publication.'}</p>
 <ImageEngineOptions value={s} onChange={patch}/>
 {s.mode!=='manual'&&<>{(s.engine!=='v2'||s.quality_mode!=='quality')&&<><label>{ru?'Установленная модель SDXL':'Installed SDXL checkpoint'}<select value={s.checkpoint} onChange={e=>patch({checkpoint:e.target.value})}><option value="">{ru?'Выберите установленный checkpoint':'Select installed checkpoint'}</option>{status.data?.checkpoints.map(c=><option key={c} value={c}>{c}</option>)}</select></label><p className="form-help">{ru?'Используется существующий SDXL workflow. Новые модели не скачиваются.':'Uses the existing SDXL workflow. No model downloads.'}</p>
 <label>{ru?'Шаги изображения':'Image steps'}<input type="number" min={1} max={60} value={s.steps} onChange={e=>patch({steps:Math.max(1,Math.min(60,Number(e.target.value)||16))})}/></label></>}
 {s.mode==='assisted'&&<label>{ru?'Вариантов на ресурс':'Variants per asset'}<select value={s.variants} onChange={e=>patch({variants:Number(e.target.value)})}>{[2,3,4].map(n=><option key={n}>{n}</option>)}</select></label>}
 {status.error&&<p role="alert">{status.error.message}</p>}{status.data&&!status.data.connected&&<p role="status">{status.data.error}</p>}{status.data?.mock&&<p>MOCK — {ru?'демонстрационные изображения':'demonstration images'}</p>}</>}
 </>}</div>
}
