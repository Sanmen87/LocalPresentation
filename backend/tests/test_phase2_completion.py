import base64
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import zipfile

from PIL import Image
import pytest

from app.documents import extract_document
from app.passive_references import declarations, safe_svg, stylesheet
from app.db import DesignTemplate
from conftest import wait_run


@pytest.mark.parametrize('extension,content',[('.svg',b'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720"><script>alert(1)</script><rect width="1280" height="720" fill="#CC2211"/><image href="http://127.0.0.1:9/stolen"/></svg>'),
    ('.html',b'<style>body{background:#CC2211;color:white;font-family:Arial} @import url(http://127.0.0.1:9/x);</style><script>location="http://127.0.0.1:9"</script><div class="slide"><h1>Approved reference</h1></div><img src="http://127.0.0.1:9/image">'),
    ('.css',b'body{background:#CC2211;color:white}.card{background:#CC2211}')])
async def test_passive_reference_pixels_are_rendered_without_external_resources(extension,content):
    result,mime=await extract_document(content,'reference'+extension,'reference')
    assert result['pages']==1 and result['metadata']['scripts'] is False
    assert not result['metadata']['external_resources'] and result['warnings']
    image=Image.open(BytesIO(base64.b64decode(result['previews'][0]['data']))).convert('RGB')
    red,green,blue=image.getpixel((8,8));assert red>150 and green<100 and blue<100


def test_passive_markup_rejects_dtd_and_css_resource_injection():
    with pytest.raises(Exception):safe_svg('<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///x">]><svg>&x;</svg>')
    assert 'url' not in stylesheet('body{background:url(http://localhost/x);color:#112233}')
    assert 'expression' not in declarations('color:expression(alert(1));width:100px')
    assert '@import' not in stylesheet('@import url(file:///x); body{color:#112233}')


async def test_pptx_reference_has_bounded_approximate_visual_preview():
    stream=BytesIO()
    with zipfile.ZipFile(stream,'w') as archive:
        archive.writestr('[Content_Types].xml','<Types/>')
        archive.writestr('ppt/presentation.xml','<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:sldSz cx="12192000" cy="6858000"/></p:presentation>')
        archive.writestr('ppt/slides/slide1.xml','''<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:cSld><p:spTree><p:sp><p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="12192000" cy="6858000"/></a:xfrm><a:solidFill><a:srgbClr val="2244AA"/></a:solidFill></p:spPr><p:txBody><a:p><a:r><a:rPr sz="2400"/><a:t>PowerPoint reference text</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>''')
    result,_=await extract_document(stream.getvalue(),'reference.pptx','reference')
    assert len(result['previews'])==1 and result['metadata']['preview_mode']=='approximate_pptx'
    assert 'PowerPoint reference text' in result['text'] and result['warnings']
    image=Image.open(BytesIO(base64.b64decode(result['previews'][0]['data']))).convert('RGB')
    assert image.getpixel((1000,600))[2]>100


def test_portable_template_roundtrip_keeps_existing_library_and_layouts(client,app):
    original=client.get('/api/templates').json();row=original[0]
    package=client.get(f'/api/templates/{row["id"]}/package').json()
    assert package['format']=='lps-template' and len(package['spec']['layouts'])==5
    imported=client.post('/api/templates/import',json=package)
    assert imported.status_code==201,imported.text
    saved=imported.json();assert saved['id']!=row['id'] and saved['builtin_key'] is None
    exported=client.get(f'/api/templates/{saved["id"]}/package').json()
    assert exported==package
    assert client.get(f'/api/templates/{saved["id"]}/manifest').json()['layouts']==client.get(f'/api/templates/{row["id"]}/manifest').json()['layouts']
    assert len(client.get('/api/templates').json())==len(original)+1
    bad=deepcopy(package);bad['spec']['cover']['elements'][0]['element']['asset_id']='c4b14db5-c0c7-4e16-9423-e70f4b770d25'
    assert client.post('/api/templates/import',json=bad).status_code==422
    bad=deepcopy(package)
    next(b for b in bad['spec']['cover']['elements'] if b['slot']=='title')['element']['kind']='shape'
    assert client.post('/api/templates/import',json=bad).status_code==422


def test_portable_font_roundtrip_is_verified_and_copied(client,generated):
    font=Path('C:/Windows/Fonts/arial.ttf')
    if not font.exists():
        font=next((p for p in (Path('/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf'),Path('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'),Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')) if p.exists()),font)
    if not font.exists():pytest.skip('No local fixture font')
    pid=generated['id'];p=generated
    r=client.post(f'/api/projects/{pid}/assets/fonts?revision={p["revision"]}&name=Arial.ttf',content=font.read_bytes(),headers={'Content-Type':'font/ttf'});assert r.status_code==201,r.text
    fid=r.json()['id'];deck=deepcopy(p['presentation']);deck['theme']['font_asset_id']=fid
    r=client.post(f'/api/projects/{pid}/templates',json={'revision':p['revision'],'presentation':deck,'name':'Portable font fixture','content_slide_id':deck['slides'][1]['id']});assert r.status_code==201,r.text
    package=client.get(f'/api/templates/{r.json()["id"]}/package').json();assert len(package['fonts'])==1
    corrupt=deepcopy(package);corrupt['fonts'][0]['sha256']='0'*64
    assert client.post('/api/templates/import',json=corrupt).status_code==422
    imported=client.post('/api/templates/import',json=package);assert imported.status_code==201,imported.text
    next_project=client.post('/api/projects',json={'name':'Portable project','topic':'Imported local font','style':'template','template_id':imported.json()['id'],'include_images':False}).json()
    fonts=client.get(f'/api/projects/{next_project["id"]}/assets/fonts').json()
    assert len(fonts)==1 and fonts[0]['id']!=fid
