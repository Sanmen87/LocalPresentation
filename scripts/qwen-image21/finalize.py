"""Summarize measured pilot evidence, preserving failed/missing cases explicitly."""
import json,shutil,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'test-results/qwen-image21-xpu'
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def main():
 reports=[dict(label=p.parent.name,**load(p)) for p in sorted((OUT/'qwen').glob('*/report.json'))]
 errors=[dict(label=p.parent.name,**load(p)) for p in sorted((OUT/'qwen').glob('*/error.json'))]
 timings=load(OUT/'sdxl/timings.json');warm=timings[1:]
 sq=[v for v in reports if v['state']['width']==768 and v['state']['height']==768 and not v['state']['reference']]
 rows=[dict(label=v['label'],width=v['state']['width'],height=v['state']['height'],seconds=v['actual_server_execution_seconds'],**v['measurements']) for v in reports]
 summary=dict(status='research_complete_user_visual_acceptance_pending',qwen_runs=len(reports),sdxl_controls=len(timings),qwen_errors=errors,
  qwen_total_server_seconds=round(sum(v['actual_server_execution_seconds'] for v in reports),3),
  qwen_cold_seconds=next(v['actual_server_execution_seconds'] for v in reports if v['label'].startswith('01-vault-original-')),
  qwen_repeat_seconds=[v['actual_server_execution_seconds'] for v in reports if v['label'].startswith('vault-warm-repeat')],
  qwen_square_768_seconds=dict(min=min(v['actual_server_execution_seconds'] for v in sq),median=statistics.median(v['actual_server_execution_seconds'] for v in sq),max=max(v['actual_server_execution_seconds'] for v in sq)),
  sdxl_cold_seconds=timings[0]['server_seconds'],sdxl_warm_seconds=dict(min=min(v['server_seconds'] for v in warm),max=max(v['server_seconds'] for v in warm)),
  sampled_peak_torch_vram_reserved_bytes=max(v['measurements']['sampled_max_torch_vram_reserved_bytes'] for v in reports),
  sampled_peak_process_tree_rss_bytes=max(v['measurements']['peak_process_tree_rss_bytes'] for v in reports),sampled_peak_process_tree_private_bytes=max(v['measurements']['peak_process_tree_private_bytes'] for v in reports),minimum_available_ram_bytes=min(v['measurements']['minimum_available_ram_bytes'] for v in reports),
  rows=rows,native_alpha=next(v['alpha'] for v in reports if v['label']=='vault-native-alpha'),gemma_handoff=load(OUT/'gemma-handoff/report.json'),
  release=load(OUT/'qwen/vault-reference-edit/release.json')['after']['devices'],post_release_process_memory=load(OUT/'process-memory-after-release.json'),runtime_stopped=load(OUT/'owned-runtime-stop.json')['stopped'],
  limitations=['17 finite samples do not prove absence of all future leaks. Peaks plateau but host memory remains after free; allocator/driver retention versus live objects is not fully diagnosed.','2s polled peaks are lower bounds; private commit/RSS are not unique physical RAM; engine percentages are not added.','Qwen uses CPU VAE, SDXL uses XPU VAE; timings compare these exact configurations, not intrinsic model speed.','One fixed seed per semantic pair; no statistical model ranking or user visual acceptance.','No automatic retries, hidden background removal or production model switch.'])
 counters=load(OUT/'xpu-counter-samples.json');engine=[v for s in counters for v in s['engines'] if 'engtype_Compute' in v['Name']];summary['windows_compute_max_percent_in_short_sample']=max(v['UtilizationPercentage'] for v in engine)
 (OUT/'study-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
 meta=OUT/'reproduction';meta.mkdir(exist_ok=True)
 for name in ['download-manifest.json','official-turbo-model-index.json','official-turbo-scheduler.json','research-license.txt']:
  shutil.copy2(ROOT/'.cache/qwen-image21-pilot'/name,meta/name)
 for name in ['runtime.json','environment.lock.txt','server.err.log','server.out.log']:
  shutil.copy2(ROOT/'.cache/qwen-image21-pilot/runtime'/name,meta/name)
 print(json.dumps({k:v for k,v in summary.items() if k not in ['rows','limitations','gemma_handoff','post_release_process_memory']},indent=2))
if __name__=='__main__':main()
