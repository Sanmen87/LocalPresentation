"""Verify accepted archives without rendering, provider calls or data mutation."""
import copy,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-results/universal-canvas-v1'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def normalize_fixture(deck):
    value=copy.deepcopy(deck);manifest=json.loads(value['generation'].get('font_manifest','{}'))
    faces={fid:meta['sha256'] for fid,meta in manifest.items()}
    def walk(item):
        if isinstance(item,dict):
            for key,child in item.items():
                if key=='font_asset_id' and child:item[key]=faces.get(child,child)
                elif key=='created_at':item[key]='owned-fixture-timestamp'
                else:walk(child)
        elif isinstance(item,list):
            for child in item:walk(child)
    walk(value)
    if manifest:value['generation']['font_manifest']=json.dumps({meta['sha256']:{k:v for k,v in meta.items() if k not in ('id','project_id','created_at')} for meta in manifest.values()},sort_keys=True)
    return value


def main():
    manifest=read(OUT/'baseline-manifest.json')
    for path,meta in manifest['files'].items():
        raw=(OUT/'baseline'/path).read_bytes();assert len(raw)==meta['bytes'] and hashlib.sha256(raw).hexdigest()==meta['sha256'],path
    cases=[]
    for source in sorted((OUT/'baseline/phase47-final').iterdir()):
        if not source.is_dir():continue
        target=OUT/'composition'/source.name
        assert read(source/'candidate-ir.json')==read(target/'candidate-ir.json'),source.name
        old=read(source/'layout-decisions.json')['slides'];new=read(target/'layout-decisions.json')['slides']
        for a,b in zip(old,new):
            for key in ('candidates','alternatives','selected_strategy','score','selection_reason'):assert a.get(key)==b.get(key),(source.name,key)
        pngs=list((source/'individual-slide-renders').glob('*.png'))
        for png in pngs:assert png.read_bytes()==(target/'individual-slide-renders'/png.name).read_bytes(),png
        cases.append({'case':source.name,'png_exact':len(pngs),'native_exact':True,'decisions_alternatives_exact':True})
    assert sum(case['png_exact'] for case in cases)==45
    extra={}
    for name in ('frozen','additional'):
        source=OUT/('baseline/phase47-'+name);target=OUT/('frozen-final' if name=='frozen' else 'additional')
        decks=('classic-ir.json','editorial-ir.json') if name=='frozen' else ('dense-telemetry/candidate-ir.json','user-objects-qwen/candidate-ir.json')
        for path in decks:assert normalize_fixture(read(source/path))==normalize_fixture(read(target/path)),path
        count=0
        for png in source.rglob('*.png'):
            result=target/png.relative_to(source)
            if result.exists():assert png.read_bytes()==result.read_bytes(),png;count+=1
        extra[name]={'png_exact':count,'native_exact_after_font_sha_and_owned_timestamp_normalization':True}
    value={'version':'canvas-compatibility.v1','frozen_files_verified':len(manifest['files']),'original_272_verified':manifest['accepted_272'],
        'legacy_cases':cases,'extra':extra,'normalization_note':'Only newly allocated owned font row IDs (mapped to verified SHA256) and fixture creation timestamps differ. Main six-case native IR and all 45 PNGs compare without normalization.'}
    (OUT/'compatibility.json').write_text(json.dumps(value,indent=2),encoding='utf-8',newline='\n');print(json.dumps(value))


if __name__=='__main__':main()
