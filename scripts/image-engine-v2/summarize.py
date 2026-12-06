"""Summarize measured local artifacts, keeping interrupted attempts visible."""
import json
from datetime import datetime
from pathlib import Path
from statistics import median

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'test-results/image-engine-v2'

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    web=OUT/'web-live';samples=[]
    for path in web.glob('*samples.json'):
        value=read(path)
        if isinstance(value,list):samples.extend(value)
    jobs=[]
    for path in sorted(web.glob('*-task.json')):
        task=read(path);variants=task.get('result',{}).get('variants',[])
        jobs.append(dict(case=path.stem,job_id=task['id'],status=task['status'],attempts=task['attempts'],variants=len(variants),
            elapsed_created_to_updated_seconds=(datetime.fromisoformat(task['updated_at'])-datetime.fromisoformat(task['created_at'])).total_seconds(),
            provenance=[dict(index=v['index'],seed=v['patch']['image_generation']['seed'],width=v['patch']['image_generation']['width'],height=v['patch']['image_generation']['height'],workflow=v['patch']['image_generation']['workflow']) for v in variants]))
    windows=[]
    for path in sorted(web.glob('series24*-samples.json')):
        ss=read(path)
        for task_id in dict.fromkeys(s['job'] for s in ss):
            group=[s for s in ss if s['job']==task_id];start=group[0]['unix'];previous=0
            for sample in group:
                completed=sample.get('completed_variants') or 0
                if completed>previous:
                    windows.append(dict(samples_file=path.name,job_id=task_id,variant=completed,observed_seconds=round(sample['unix']-start,3),
                        includes_submission_loading_polling=True,complete_window=previous>0 or group[0].get('completed_variants',0)==0))
                    start=sample['unix'];previous=completed
    wddm=[]
    for path in sorted((OUT/'resource-study').glob('wddm-*.json')):
        value=read(path);memory=[m for s in value['samples'] for m in s.get('memory',[])]
        wddm.append(dict(artifact=str(path.relative_to(OUT)),sample_count=len(value['samples']),process_ids=value['process_ids'],
            max_process_dedicated_bytes=max((m.get('DedicatedUsage',0) for m in memory),default=None),
            max_process_shared_bytes=max((m.get('SharedUsage',0) for m in memory),default=None),interpretation=value['interpretation']))
    series=[j for j in jobs if j['case'].startswith('series24-')]
    series_complete=bool(len(series)==6 and all(j['status']=='completed' and j['variants']==4 for j in series))
    crash=web/'qwen-crash-after-9-series-images.log'
    resumed=any(j['attempts']>1 for j in series) or crash.exists()
    durations=[w['observed_seconds'] for w in windows if w['complete_window']]
    experiments=[]
    for path in sorted((OUT/'resource-study').glob('*/report.json')):
        value=read(path);sample_path=path.parent/'samples.json'
        if sample_path.exists():
            recorded=read(sample_path)
            if recorded:
                last=recorded[-1]
                value['last_observed_residency']=dict(stage=last['stage'],rss_bytes=last['qwen_tree_rss_bytes'],private_bytes=last['qwen_tree_private_bytes'],host_available_bytes=last['host_available_bytes'],devices=last['devices'],note='Last two-second sample, not proof of settled retention or a memory leak')
        experiments.append(value)
    report=dict(web_jobs=jobs,series_images=sum(j['variants'] for j in series),series_completed=series_complete,
        uninterrupted_stability_pass=series_complete and not resumed,native_crash_evidence=str(crash.relative_to(OUT)) if crash.exists() else None,
        health_sample_scope='web-live image/handoff cases only; separate failed resource-study web outage remains in resource_experiments',backend_health_samples=len(samples),all_sampled_health_200=all(s['backend_health']==200 for s in samples),
        minimum_host_available_bytes=min((s['host_available_bytes'] for s in samples),default=None),
        max_sampled_request_seconds=max((s['request_seconds'] for s in samples),default=None),
        sampled_peak_torch_reserved_bytes=max((d['torch_vram_total'] for s in samples for d in s.get('qwen_devices',[])),default=None),
        variant_observation_windows=windows,median_complete_variant_observation_seconds=median(durations) if durations else None,
        resource_experiments=experiments,wddm=wddm,
        limitations=['Repeated health samples are observations, not proof of zero downtime between samples.',
            'Job created/updated duration includes restart downtime and is not pure inference time.',
            'Variant windows include loading, prompt encoding and polling; the initial resumed partial window is excluded from medians.',
            'PyTorch allocator bytes and per-process WDDM counters are not total-device VRAM or leak proof.',
            'Check attempts, crash artifacts and resource failures before interpreting completed image counts as stability.'])
    write(OUT/'web-resource-summary.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('web_jobs','variant_observation_windows','resource_experiments','wddm')},ensure_ascii=False))

if __name__=='__main__':main()
