"""Finish ONLY the named local QA checkpoint after its Windows mirror failure.

No FastAPI instance, model call or production DB access. Back up the entire
separate QA database, preserve the original error/QA and publish existing pixels.
"""
import hashlib,json,sqlite3,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from app.db import Store,Project,Run,ImageTask,now
from app.schemas import Presentation
from app.assets import AssetStore
from app.design_system import DesignProfile,check_design
from sqlalchemy import select
from app.core import write_json

def main():
    out=ROOT/'test-results/image-engine-v2';state=json.loads((out/'state.json').read_text());pid=state['deck']['project_id'];rid=state['deck']['run_id']
    data=(ROOT/'.cache/image-engine-v2-qa/data').resolve();assert data.is_relative_to((ROOT/'.cache').resolve())
    store=Store(data)
    with store.session() as session:
        project=session.get(Project,pid);run=session.get(Run,rid)
        assert project.brief['name']=='QA Image Engine v2 Educational' and run.project_id==pid
        if run.status=='completed':print('Owned final QA checkpoint already published');return
        assert run.status=='failed' and run.stage=='render' and '[WinError 5]' in run.error
        assert project.brief==run.input and project.updated_at<=run.updated_at
        a=dict(run.artifacts);assert a.get('qa') and a.get('render') and a.get('media_compose')
        jobs=list(session.scalars(select(ImageTask).where(ImageTask.input['parent_run_id'].as_string()==rid)))
        assert len(jobs)==6 and all(j.status=='completed' and not j.artifacts.get('remote_unconfirmed') for j in jobs)
        html=store.project_dir(pid)/'runs'/rid/'presentation.html';assert hashlib.sha256(html.read_bytes()).hexdigest()==a['render']['sha256']
        error=run.error;deck=Presentation.model_validate(a['compose']);assert len(deck.slides)==12
    backup=out/'owned-qa-before-publication.sqlite3'
    if not backup.exists():
        with sqlite3.connect(data/'studio.sqlite3') as source,sqlite3.connect(backup) as target:source.backup(target)
    measured=check_design(deck,DesignProfile.model_validate(a['design_profile']),AssetStore(store).loader(pid))
    assert not measured['overlaps'] and not measured['solid_color_issues']
    recovery=dict(kind='owned_qa_windows_mirror_recovery',original_error=error,original_qa=a['qa'],rechecked_alpha_design=measured,
        text_or_pixels_regenerated=False,backend_stopped=False,backup=str(backup),note='Alpha-aware design recheck removes two rectangular-mask false positives. Source visual weaknesses remain recorded in the visual review.')
    with store.session.begin() as session:
        project=session.get(Project,pid);run=session.get(Run,rid)
        assert run.status=='failed' and run.error==error
        project.presentation=deck.model_dump(mode='json');project.storyboard={**project.storyboard,'status':'designed'};project.revision+=1;project.updated_at=now()
        run.artifacts={**run.artifacts,'publication_recovery':recovery};run.status='completed';run.progress=100;run.error=None;run.sequence+=1;run.updated_at=now()
    for attempt in range(5):
        try:store.mirror(pid);break
        except PermissionError:
            if attempt==4:raise
            time.sleep(.1*(attempt+1))
    write_json(out/'publication-recovery.json',recovery);state['deck']['completed']=True;state['deck']['recovered_publication']=True
    write_json(out/'state.json',state)
    print('Exact owned QA publication recovered from final render checkpoint; original failure/QA preserved, no inference or user-data changes')

if __name__=='__main__':main()
