import json,unittest
from pathlib import Path
from workflow import SIGMAS,VERSION,build

class WorkflowContract(unittest.TestCase):
 def test_research_adapter_cannot_accept_arbitrary_models_or_code(self):
  from provider import ResearchImageRequest,QwenImage21ResearchAdapter
  from pydantic import ValidationError
  adapter=QwenImage21ResearchAdapter();self.assertFalse(adapter.production_enabled)
  for extra in [dict(checkpoint='other-model'),dict(workflow={'Execute':'code'}),dict(steps=50)]:
   with self.assertRaises(ValidationError):ResearchImageRequest(prompt='Metal safe',**extra)
  req=ResearchImageRequest(prompt='Metal safe');self.assertEqual(adapter.compile(req)['4']['inputs']['prompt'],req.prompt)
 def test_official_turbo_and_exact_control(self):
  prompt=json.loads(Path(__file__).with_name('prompts.json').read_text())[0]['prompt'];graph=build(prompt)
  self.assertEqual(graph['4']['inputs']['prompt'],prompt)
  self.assertEqual(SIGMAS,(1.0,.978453,.95418,.926626,.89508,.845148,.704534,.414568,0.0))
  self.assertEqual(graph['8']['inputs']['cfg'],1.0);self.assertEqual(graph['6']['inputs']['sampler_name'],'euler')
  self.assertEqual(graph['5']['inputs']['batch_size'],1)
 def test_authored_graph_has_no_dangling_links(self):
  for ref in [None,'lps-pilot-'+'a'*32+'.png']:
   graph=build('A metal safe',reference=ref)
   for node in graph.values():
    self.assertNotIn(node['class_type'],['Execute','Python','HTML','JavaScript'])
    for v in node['inputs'].values():
     if isinstance(v,list):self.assertIn(v[0],graph)
   if ref:self.assertEqual(graph['8']['inputs']['latent_image'],['4',2]);self.assertEqual(graph['4']['inputs']['images.image_1'],['11',0])
 def test_unsafe_reference_and_output_paths_rejected(self):
  for ref in ['../user.png','https://example.com/image.png','other.png']:
   with self.assertRaises(ValueError):build('A metal safe',reference=ref)
  for prefix in ['../user','pilot/../../user','https://example.com']:
   with self.assertRaises(ValueError):build('A metal safe',prefix=prefix)
 def test_memory_budget_and_seed_bounds(self):
  for width,height in [(2048,2048),(1536,1024),(769,768)]:
   with self.assertRaises(ValueError):build('A metal safe',width,height)
  for seed in [-1,9007199254740992]:
   with self.assertRaises(ValueError):build('A metal safe',seed=seed)

if __name__=='__main__':unittest.main()
