"""Authored, bounded research workflow; no model-supplied executable nodes."""
import json,re
from pathlib import Path
VERSION='qwen-image21-turbo.gguf.xpu.v1'
SIGMAS=(1.0,.978453,.95418,.926626,.89508,.845148,.704534,.414568,0.0)
MODEL='qwen-image-2.1-turbo-Q4_K_M.gguf'
ENCODER='qwen3vl_8b_int8_convrot.safetensors'
VAE='qwen_image_2.1_vae_bf16.safetensors'

def build(prompt:str,width=768,height=768,seed=2026120600,prefix='pilot/image',reference=None):
 if not isinstance(prompt,str) or not 1<=len(prompt)<=3000:raise ValueError('Prompt must be 1..3000 characters')
 if width not in range(256,1537,32) or height not in range(256,1537,32) or width*height>1048576:raise ValueError('Outside bounded pilot size')
 if not isinstance(seed,int) or not 0<=seed<=9007199254740991:raise ValueError('Invalid seed')
 if not re.fullmatch(r'pilot/[a-zA-Z0-9_-]{1,100}',prefix):raise ValueError('Invalid owned output prefix')
 if reference and not re.fullmatch(r'lps-pilot-[a-f0-9]{32}\.png',reference):raise ValueError('Reference must be an owned uploaded PNG')
 graph={
  '1':dict(class_type='UnetLoaderGGUF',inputs=dict(unet_name=MODEL)),
  '2':dict(class_type='CLIPLoader',inputs=dict(clip_name=ENCODER,type='qwen_image',device='default')),
  '3':dict(class_type='VAELoader',inputs=dict(vae_name=VAE)),
  '4':dict(class_type='TextEncodeQwenImage21',inputs=dict(clip=['2',0],prompt=prompt,negative_prompt='',resolution=0 if reference else 1024)),
  '5':dict(class_type='EmptyLatentImage',inputs=dict(width=width,height=height,batch_size=1)),
  '6':dict(class_type='KSamplerSelect',inputs=dict(sampler_name='euler')),
  '7':dict(class_type='ManualSigmas',inputs=dict(sigmas=', '.join(map(str,SIGMAS)))),
  '8':dict(class_type='SamplerCustom',inputs=dict(model=['1',0],add_noise=True,noise_seed=seed,cfg=1.0,positive=['4',0],negative=['4',1],sampler=['6',0],sigmas=['7',0],latent_image=['5',0])),
  '9':dict(class_type='VAEDecode',inputs=dict(samples=['8',0],vae=['3',0])),
  '10':dict(class_type='SaveImage',inputs=dict(images=['9',0],filename_prefix=prefix))}
 if reference:
  graph['11']=dict(class_type='LoadImage',inputs=dict(image=reference))
  graph['4']['inputs'].update({'vae':['3',0],'images.image_1':['11',0]})
  graph['8']['inputs']['latent_image']=['4',2];del graph['5']
 return graph

if __name__=='__main__':
 root=Path(__file__).resolve().parents[2];cases=json.loads(Path(__file__).with_name('prompts.json').read_text(encoding='utf-8'));out=root/'examples/image-workflows';out.mkdir(exist_ok=True)
 (out/(VERSION+'.json')).write_text(json.dumps(dict(version=VERSION,research_only=True,steps=8,cfg=1,sampler='euler',batch_size=1,sigmas=SIGMAS,workflow=build(cases[0]['prompt'])),indent=2)+'\n',encoding='utf-8')
 print('Exported authored pilot workflow '+VERSION)
