"""Index completed owned acceptance artifacts; do not capture DBs/model files."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'test-results/universal-canvas-v1'


def main():
    raw=(OUT/'backend-acceptance.txt').read_bytes()
    backend=raw.decode('utf-16') if raw[:2] in (b'\xff\xfe',b'\xfe\xff') else raw.decode('utf-8-sig')
    assert '459 passed' in backend
    for mode in ('portrait','landscape'):
        value=json.loads((OUT/'web-accepted'/mode/'verification.json').read_text(encoding='utf-8'))
        assert value['undo_redo'] and not value['console_errors']
    for name in ('web-legacy-gemma','web-a4-gemma'):
        assert json.loads((OUT/name/'smoke.json').read_text(encoding='utf-8'))['browser_flow']=='passed'
    selected=[]
    for name in ('composition','frozen-final','additional','pages-accepted','web-accepted','web-legacy-gemma','web-a4-gemma'):
        for path in (OUT/name).rglob('*'):
            if not path.is_file() or path.suffix not in ('.json','.png','.pdf','.html'):continue
            if any(part in ('store','owned-store','inputs') for part in path.relative_to(OUT/name).parts):continue
            selected.append(path)
    selected += [OUT/name for name in ('baseline-manifest.json','compatibility.json','real-provider.json','user-data-preservation.json',
        'backend-acceptance.txt','frontend-final-accepted.txt','frontend-build-final-accepted.txt','clean-migrations-final.json')]
    files={str(p.relative_to(OUT)).replace('\\','/'):{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(selected)}
    bundle={'version':'universal-canvas-review.v1','application_commit':'bc58191562e8d5666a1a862a59a86c7e70af7c8f',
        'review_branch':subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),
        'main_unchanged':subprocess.check_output(['git','rev-parse','main'],cwd=ROOT,text=True).strip()=='f110c30f8fcedc109f2689112153371a6df5254d',
        'backend':459,'frontend':70,'schemas':28,'legacy_pngs_exact':45,'baseline_files_verified':550,'files':files,
        'limitations':['Page geometry foundation; no flowing/paginated documents or Gamma-level quality claim.','Large binary evidence is local and Git-ignored; this index does not publish it.']}
    assert bundle['main_unchanged']
    (OUT/'review-bundle.json').write_text(json.dumps(bundle,ensure_ascii=False,indent=2),encoding='utf-8',newline='\n')
    print(json.dumps({'indexed_files':len(files),'bytes':sum(v['bytes'] for v in files.values()),'main_unchanged':True}))


if __name__=='__main__':main()
