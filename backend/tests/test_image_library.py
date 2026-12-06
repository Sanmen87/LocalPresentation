from app.db import ImageTask
from test_images import upload

def test_library_includes_unapplied_partial_variants_and_older_jobs_without_cross_project_assets(client,generated,brief):
    a=upload(client,generated);b=upload(client,generated);plain=upload(client,generated)
    other=client.post('/api/projects',json=brief).json();foreign=upload(client,other)
    before=client.get(f'/api/projects/{generated["id"]}').json()
    store=client.app.state.store
    with store.session.begin() as s:
        task=ImageTask(project_id=generated['id'],project_revision=generated['revision'],provider='mock',status='failed',input={},result={
            'asset':a,'patch':{'image_prompt':'First source'},'slide_id':'slide','element_id':'element','variants':[
                {'asset':a,'patch':{'image_prompt':'First source'}},{'asset':b,'patch':{'image_prompt':'Second source'}},
                {'asset':foreign,'patch':{'image_prompt':'Never leak foreign ownership'}}]})
        s.add(task);s.flush();tid=task.id
        for _ in range(35):s.add(ImageTask(project_id=generated['id'],project_revision=generated['revision'],provider='mock',status='failed',input={},result=None))
    result=client.get(f'/api/projects/{generated["id"]}/assets/images');assert result.status_code==200
    rows={r['id']:r for r in result.json()};assert set(rows)=={a['id'],b['id'],plain['id']}
    assert rows[b['id']]['source']['prompt']=='Second source' and rows[b['id']]['source']['task_id']==tid
    assert rows[b['id']]['source']['mock'] is True and rows[plain['id']]['source'] is None
    assert len(client.get(f'/api/projects/{other["id"]}/assets/images').json())==1
    assert client.get(f'/api/projects/{generated["id"]}').json()==before
