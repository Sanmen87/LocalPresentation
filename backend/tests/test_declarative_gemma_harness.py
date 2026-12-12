"""Regression for the isolated real-provider raw-response capture wrapper."""
import asyncio,importlib.util
from pathlib import Path


def test_capture_wrapper_delegates_model_get_and_saves_raw_completion():
    path=Path(__file__).resolve().parents[2]/'scripts/review-declarative-gemma.py'
    spec=importlib.util.spec_from_file_location('declarative_review',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    class Response:
        def json(self):return {'choices':[{'message':{'content':'{"typed":true}'}}]}
    class Client:
        async def get(self,url):return ('delegated',url)
        async def post(self,url,**kwargs):return Response()
    raw=[]
    async def run():
        client=module.CapturingClient(Client(),raw)
        assert await client.get('/api/v1/models')==('delegated','/api/v1/models')
        await client.post('/v1/chat/completions',json={})
    asyncio.run(run());assert raw==['{"typed":true}']
