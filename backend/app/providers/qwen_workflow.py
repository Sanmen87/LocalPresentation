"""The proven Turbo graph; fixed sampling, no provider-authored executable code."""
import re
from uuid import UUID
from app.image_contracts import QWEN_MODEL,QWEN_WORKFLOW,SIGMAS

ENCODER='qwen3vl_8b_int8_convrot.safetensors'
VAE='qwen_image_2.1_vae_bf16.safetensors'
REQUIRED=('UnetLoaderGGUF','CLIPLoader','VAELoader','TextEncodeQwenImage21','EmptyLatentImage','KSamplerSelect','ManualSigmas','SamplerCustom','VAEDecode','SaveImage','LoadImage')

def graph(p,prompt,seed,job_id,uploaded=None):
    if not 3<=len(prompt)<=3000:raise ValueError('Effective Qwen prompt exceeds its proven bounded contract')
    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,100}',job_id):raise ValueError('Invalid owned job output prefix')
    g={
        '1':dict(class_type='UnetLoaderGGUF',inputs=dict(unet_name=QWEN_MODEL)),
        '2':dict(class_type='CLIPLoader',inputs=dict(clip_name=ENCODER,type='qwen_image',device='default')),
        '3':dict(class_type='VAELoader',inputs=dict(vae_name=VAE)),
        '4':dict(class_type='TextEncodeQwenImage21',inputs=dict(clip=['2',0],prompt=prompt,negative_prompt='',resolution=0 if uploaded else 1024)),
        '5':dict(class_type='EmptyLatentImage',inputs=dict(width=p.width,height=p.height,batch_size=1)),
        '6':dict(class_type='KSamplerSelect',inputs=dict(sampler_name='euler')),
        '7':dict(class_type='ManualSigmas',inputs=dict(sigmas=', '.join(map(str,SIGMAS)))),
        '8':dict(class_type='SamplerCustom',inputs=dict(model=['1',0],add_noise=True,noise_seed=seed,cfg=1.0,positive=['4',0],negative=['4',1],sampler=['6',0],sigmas=['7',0],latent_image=['5',0])),
        '9':dict(class_type='VAEDecode',inputs=dict(samples=['8',0],vae=['3',0])),
        '10':dict(class_type='SaveImage',inputs=dict(images=['9',0],filename_prefix='pilot/'+job_id))}
    if p.mode=='reference_edit':
        if not uploaded or '/' in uploaded or '\\' in uploaded or not uploaded.startswith('lps-') or not uploaded.endswith(('.png','.jpg')):raise ValueError('A verified owned reference upload is required')
        UUID(uploaded[4:].rsplit('.',1)[0])
        g['11']=dict(class_type='LoadImage',inputs=dict(image=uploaded));g['4']['inputs'].update({'vae':['3',0],'images.image_1':['11',0]});g['8']['inputs']['latent_image']=['4',2];del g['5']
    elif uploaded:raise ValueError('Unexpected source for text-to-image')
    return g
