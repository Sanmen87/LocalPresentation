"""Freeze or verify accepted Phase 4.7 evidence without touching user data."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'test-results/shared-composition-core-v1'
OUT=ROOT/'test-results/universal-canvas-v1'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--verify',action='store_true');args=parser.parse_args()
    target=OUT/'baseline';manifest_path=OUT/'baseline-manifest.json'
    if not args.verify:
        assert not target.exists() and not manifest_path.exists(),'Never overwrite the accepted baseline'
        accepted=json.loads((SOURCE/'baseline-manifest.json').read_text(encoding='utf-8'))
        for path,meta in accepted['files'].items():
            original=SOURCE/'baseline'/path
            assert original.stat().st_size==meta['bytes'] and sha(original)==meta['sha256'],path
        OUT.mkdir(parents=True,exist_ok=True)
        for original,name in [('baseline','accepted-272'),('final','phase47-final'),('frozen-final','phase47-frozen'),('additional','phase47-additional')]:
            shutil.copytree(SOURCE/original,target/name)
        for filename in ('baseline-manifest.json','review-bundle.json','final-evidence.json','checks.json','frozen-additional-parity.json'):
            shutil.copy2(SOURCE/filename,target/('phase47-'+filename))
        entries={str(p.relative_to(target)).replace('\\','/'):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(target.rglob('*')) if p.is_file()}
        value={'accepted_review_bundle':'906589d8938d5a7d40a3819bc4d70a3d51108e7c','application':'633b6a0',
            'main':subprocess.check_output(['git','rev-parse','main'],cwd=ROOT,text=True).strip(),
            'accepted_pngs':45,'accepted_272':len(accepted['files']),'files':entries}
        manifest_path.write_text(json.dumps(value,indent=2),encoding='utf-8')
    value=json.loads(manifest_path.read_text(encoding='utf-8'))
    for path,meta in value['files'].items():
        item=target/path;assert item.stat().st_size==meta['bytes'] and sha(item)==meta['sha256'],path
    assert len(list((target/'phase47-final').glob('*/individual-slide-renders/*.png')))==45
    print(json.dumps({'verified_files':len(value['files']),'accepted_272':value['accepted_272'],'accepted_pngs':45}))


if __name__=='__main__':main()
