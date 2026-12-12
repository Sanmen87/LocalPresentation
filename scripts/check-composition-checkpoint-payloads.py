"""Deterministic serialization study on identical accepted native inputs.

Uses real old/new checkpoint envelopes and actual resource fingerprints without
model/browser calls. This is separate from the real web cancel/resume acceptance.
"""
import base64
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app.schemas import Presentation,Slide
from app.composition_checkpoints import identity,verify_identity
from app.experimental_engine import input_hash,validate_partial,VERSION
from app.typography_contracts import TypographyPolicy
from app.typography_policy import policy as default_policy

BASE=ROOT/'test-results/shared-composition-core-v1'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def encoded(value):return json.dumps(value,ensure_ascii=False,separators=(',',':')).encode('utf-8')
def uri(path,mime):return 'data:'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode()


def main():
    out=BASE/'checkpoint-payloads';assert not out.exists();out.mkdir()
    rows=[]
    for case in ('educational','technical','corporate','media','artistic','heldout'):
        folder=BASE/'final'/case;art=folder/'source/art-directed-input-ir.json'
        original=Presentation.model_validate(read(art if art.exists() else folder/'baseline-ir.json'))
        working=original.model_copy(deep=True);selected=Presentation.model_validate(read(folder/'candidate-ir.json'))
        before=read(BASE/'baseline/benchmarks'/case/'layout-decisions.json')['slides'];after=read(folder/'layout-decisions.json')['slides']
        policy=TypographyPolicy.model_validate_json(original.generation['typography_policy']) if original.generation.get('typography_policy') else default_policy()
        fonts=lambda fid:uri(folder/'source/fonts'/f'{fid}.woff2','font/woff2')
        images=lambda aid:uri(folder/'source/assets'/f'{aid}.png','image/png')
        old_entries=[];new_entries=[];previous=None
        for index,source in enumerate(original.slides):
            old={'input':source.model_dump(mode='json'),'input_sha256':input_hash(source,policy),
                'slide':selected.slides[index].model_dump(mode='json'),'report':before[index]}
            contract=identity(working,source,phase='editorial',policy=policy,position=index,previous=previous,
                image_loader=images if case=='media' else None,font_loader=fonts)
            new={**old,'report':after[index],'shared_core_checkpoint':contract}
            verify_identity(new['shared_core_checkpoint'],identity(working,source,phase='editorial',policy=policy,position=index,previous=previous,
                image_loader=images if case=='media' else None,font_loader=fonts))
            old_entries.append(old);new_entries.append(new);working.slides[index]=selected.slides[index]
            previous={'strategy':after[index]['selected_strategy'],'intent':after[index].get('source_intent'),
                'icons':[e.icon_id for e in selected.slides[index].elements if e.kind=='icon']}
        validate_partial(original,old_entries,policy,VERSION);validate_partial(original,new_entries,policy,VERSION)
        (out/(case+'-before.json')).write_bytes(encoded(old_entries));(out/(case+'-after.json')).write_bytes(encoded(new_entries))
        rows.append({'case':case,'slides':len(original.slides),'before_checkpoint_bytes':len(encoded(old_entries)),
            'after_checkpoint_bytes':len(encoded(new_entries)),'same_source_selected_native':True,'fingerprints_and_prefix_validated':True})
    result={'cases':rows,'model_calls':0,'gpu_calls':0,'browser_calls':0,
        'scope':'Real checkpoint contract serialization on identical accepted inputs, not an actual web run.'}
    (out/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))


if __name__=='__main__':main()
