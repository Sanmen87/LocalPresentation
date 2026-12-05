"""Owned QA only: collect an explicitly UNPUBLISHED failed baseline native draft."""
import argparse,hashlib,json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from app.core import Settings,write_json
from app.db import Store,Project,Run
from app.schemas import Brief,Outline,ArtisticCompositionSpec,Slide
from app.typography_contracts import TypographyPolicy
from app.typography_fonts import Registry
from app.fonts import FontStore
from app.assets import AssetStore
from app.presentation import compose
from app.visual_design import compose_base
from app.composition_layouts import annotate
from app.typography_layout import assign_roles
from app.visual_grammar import attach_sources,normalize_roles
from app.art_direction import snapshot
from app.art_contracts import ArtDirectionProfile
from app.design_system import DesignProfile
from app.renderers.engine import render_html,rendered_page,inspect_layout

ap=argparse.ArgumentParser();ap.add_argument('--project-id',required=True);ap.add_argument('--run-id',required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
store=Store(Settings().data_dir);pid=args.project_id;rid=args.run_id
out=args.output;out.mkdir(exist_ok=True,parents=True)
with store.session() as session:
    project=session.get(Project,pid);run=session.get(Run,rid)
    assert project.brief['name'].startswith('QA Deck Director ') and project.brief['name'].endswith('/baseline')
    assert run.project_id==pid and run.status=='failed' and run.stage=='compose' and project.presentation is None
    artifacts=dict(run.artifacts);brief=Brief.model_validate(run.input);provider=run.provider;model=run.model
outline=Outline.model_validate(artifacts['outline']);design=DesignProfile.model_validate(artifacts['design_profile']);policy=TypographyPolicy.model_validate(artifacts['typography_policy'])
base=compose(pid,brief.model_copy(update={'include_images':False}),outline,provider,model)
deck=compose_base(base,outline,artifacts['visual'],brief,provider,model,design)
for i,slide in enumerate(deck.slides):
    spec=ArtisticCompositionSpec.model_validate(artifacts['composition'][i]);source=attach_sources(annotate(slide,artifacts['visual'][i]),artifacts['visual'][i],outline.slides[i])
    deck.slides[i]=normalize_roles(assign_roles(source,spec,policy),spec)
Registry(store,pid).bind(deck,policy,brief,artifacts['typography_fonts'])
partial=artifacts.get('composition_layout_partial',[])
for i,entry in enumerate(partial):deck.slides[i]=Slide.model_validate(entry['slide'])
snapshot(deck,ArtDirectionProfile.model_validate(artifacts['art_direction_profile']))
deck.generation.update(composition_version='2.2',qa_baseline_status='FAILED_UNPUBLISHED_NATIVE_DRAFT')
fonts=FontStore(store);loader=fonts.loader(pid);images=AssetStore(store).loader(pid)
write_json(out/'presentation-ir.json',deck.model_dump(mode='json'));write_json(out/'composition-decisions.json',[v['report'] for v in partial])
write_json(out/'semantic-scenes.json',artifacts['visual'])
write_json(out/'draft-quality.json',dict(status='FAILED_UNPUBLISHED_NATIVE_DRAFT',valid_measured_prefix=len(partial),
    unmeasured_native_draft_from_position=len(partial)+1,overflows=inspect_layout(deck,images,loader),failure=artifacts.get('composition_failure'),
    note='The actual Phase 4.3 run failed and published no deck. Remaining pages show its native pre-layout source, not a successful output. No approved text was changed.'))
manifest=json.loads(deck.generation['font_manifest'])
(out/'fonts').mkdir(exist_ok=True)
for fid in manifest:(out/'fonts'/(fid+'.woff2')).write_bytes(fonts.get(pid,fid))
write_json(out/'physical-fonts.json',{fid:dict(face=info.get('face'),family=info.get('family'),sha256=hashlib.sha256(fonts.get(pid,fid)).hexdigest()) for fid,info in manifest.items()})
html=render_html(deck,images,loader).replace('</head>','<style>.slide::after {content:"UNPUBLISHED BASELINE: LAYOUT FAILED";position:absolute;right:24px;top:12px;font:12px sans-serif;color:#EDF3F5;background:#14212B;padding:2px;z-index:99;}</style></head>')
with rendered_page(html) as page:
    for i in range(len(deck.slides)):page.locator('.slide').nth(i).screenshot(path=str(out/f'slide-{i+1:02d}.png'))
    page.pdf(path=str(out/'presentation.pdf'),print_background=True,prefer_css_page_size=True)
print('Collected explicitly unpublished failed baseline draft; no project presentation was written')
