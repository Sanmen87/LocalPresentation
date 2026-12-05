import type { System } from '../types'
import { useImageText } from './imageText'

export function GpuTelemetry({ value }: { value: System }) {
  const t = useImageText()
  return <div className="gpu-telemetry">{value.active_provider && <p>{t.activeProvider}: <strong>{value.active_provider}</strong></p>}{value.gpu?.devices?.length ? <><small>{t.telemetry} · {new Date(value.gpu.observed_at * 1000).toLocaleTimeString()}</small>{value.gpu.devices.map((d, i) => <div key={i}><strong>{d.name.replace(/^(xpu|cuda):\d+ /, '')}</strong><p>VRAM · {((d.vram_total - d.vram_free) / 1024**3).toFixed(1)} / {(d.vram_total / 1024**3).toFixed(1)} GiB</p></div>)}</> : <small>{t.unknownGpu}</small>}</div>
}
