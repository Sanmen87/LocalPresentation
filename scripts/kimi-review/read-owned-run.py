"""Read-only evidence from a named owned QA run; never starts an app/worker."""
import json,sqlite3,sys
from uuid import UUID
rid=str(UUID(sys.argv[1]))
with sqlite3.connect('file:/studio/data/studio.sqlite3?mode=ro',uri=True) as db:
    db.row_factory=sqlite3.Row
    r=db.execute('select r.*,p.brief from runs r join projects p on p.id=r.project_id where r.id=?',(rid,)).fetchone()
    assert r and json.loads(r['brief'])['name'].startswith(('QA Phase 4.6.2 ','QA Phase 4.6.3 ','QA Phase 4.7 '))
    a=json.loads(r['artifacts'])
    value=dict(id=rid,status=r['status'],stage=r['stage'],partial=a.get('experimental_design_partial',[]))
    if len(sys.argv)>2 and sys.argv[2]=='full':value.update(artifacts=a,input=json.loads(r['input']))
    print(json.dumps(value))
