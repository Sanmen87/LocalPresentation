"""Verified local faces, explicit substitutions, no downloads or OS installation."""
from __future__ import annotations
import base64,hashlib,os
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from uuid import UUID
from fontTools.ttLib import TTFont
from sqlalchemy import select
from app.db import FontAsset,font_data
from app.fonts import FontStore,normalize_font
from app.typography_policy import PAIRS

FILES={'Arial':('arial.ttf','arialbd.ttf'),'Georgia':('georgia.ttf','georgiab.ttf'),'Verdana':('verdana.ttf','verdanab.ttf'),
       'Tahoma':('tahoma.ttf','tahomabd.ttf'),'Trebuchet MS':('trebuc.ttf','trebucbd.ttf'),'Courier New':('cour.ttf','courbd.ttf')}
SUBSTITUTES={'Arial':'Sans','Georgia':'Serif','Verdana':'Sans','Tahoma':'Sans','Trebuchet MS':'Sans','Courier New':'Mono'}


@lru_cache(maxsize=16)
def describe(data:bytes):
    with TTFont(BytesIO(data),lazy=False) as f:
        weight=int(f['OS/2'].usWeightClass);axes={a.axisTag:a for a in f['fvar'].axes} if 'fvar' in f else {}
        minimum=int(axes['wght'].minValue) if 'wght' in axes else weight
        maximum=int(axes['wght'].maxValue) if 'wght' in axes else weight
        return dict(family=f['name'].getDebugName(1),face=f['name'].getDebugName(4),postscript=f['name'].getDebugName(6),
            weight_min=minimum,weight_max=maximum,italic=bool(f['OS/2'].fsSelection&1),
            cyrillic=all(c in (f.getBestCmap() or {}) for c in [*range(1040,1104),1025,1105]),
            sha256=hashlib.sha256(data).hexdigest(),codepoints=frozenset(f.getBestCmap() or {}))


def public(meta):return {k:v for k,v in meta.items() if k!='codepoints'}


def from_uri(uri):
    if not uri.startswith('data:font/woff2;base64,'):raise ValueError('Typography requires project-owned WOFF2')
    return describe(base64.b64decode(uri.partition(',')[2],validate=True))


def valid_weight(meta,requested):
    choices=[w for w in (400,600,700) if meta['weight_min']<=w<=meta['weight_max']]
    if not choices:raise ValueError('Font has no supported 400/600/700 face; upload an appropriate local face')
    return min(choices,key=lambda w:abs(w-requested))


def coverage(meta,text):
    missing=sorted({ord(c) for c in text if not c.isspace()}-meta['codepoints'])
    if missing:raise ValueError('Font '+str(meta['face'])+' lacks required glyphs '+', '.join('U+%04X'%n for n in missing[:10])+'. Upload a covering local font; no silent fallback is allowed')


def local_face(family,weight=400):
    if family not in FILES:raise ValueError('Unknown local font family')
    bold=weight>=600
    windows=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/FILES[family][int(bold)]
    if windows.exists():return windows
    for folder in ('/usr/share/fonts/truetype/liberation','/usr/share/fonts/truetype/liberation2'):
        p=Path(folder)/f'Liberation{SUBSTITUTES[family]}-{"Bold" if bold else "Regular"}.ttf'
        if p.exists():return p
    raise ValueError('No verified local face for '+family+'. Upload a font; no font is downloaded')


@lru_cache(maxsize=24)
def normalized_local(path):return normalize_font(Path(path).read_bytes(),'font/ttf')


class Registry:
    def __init__(self,store,project_id):self.store=store;self.pid=str(project_id);self.fonts=FontStore(store)

    def resolve(self,family,weight,guard=None):
        normalized=normalized_local(str(local_face(family,weight)));data,_=normalized;digest=hashlib.sha256(data).hexdigest()
        with self.store.session.begin() as s:
            if guard:guard(s)
            row=s.scalar(select(FontAsset).where(FontAsset.project_id==self.pid,FontAsset.sha256==digest))
            asset=font_data(row) if row else self.fonts.create(s,self.pid,'Local typography: '+family,normalized)
        meta=describe(data)
        actual=valid_weight(meta,weight)
        return {**asset,**public(meta),'requested_family':family,'substitution':meta['family']!=family,'requested_weight':weight,'actual_weight':actual,'weight_adjusted':actual!=weight}

    def bind(self,deck,policy,brief=None,frozen=None):
        heading,body=PAIRS[policy.profile]
        if brief:heading=brief.heading_font or heading;body=brief.body_font or body
        manifest={};resolved={};warnings=[]
        for slide in deck.slides:
            for e in slide.elements:
                if e.kind!='text':continue
                wanted=policy.roles[e.text_style.role].preferred_weight if e.text_style else e.weight
                if e.font_asset_id:
                    meta=describe(self.fonts.get(self.pid,str(e.font_asset_id)));info={'id':str(e.font_asset_id),**public(meta),'custom':True}
                else:
                    family=heading if (e.text_style and e.text_style.role in ('display','cover_title','hero_statement','slide_title','card_title','section_title','metric','call_to_action')) else body
                    key=(family,wanted)
                    if key not in resolved:
                        if frozen:
                            physical=700 if wanted>=600 else 400
                            info=next((f for f in frozen['faces'].values() if f.get('requested_family')==family and f['weight_min']<=physical<=f['weight_max']),None)
                            if info is None:raise ValueError('Frozen typography font contract does not contain the requested physical face')
                            if describe(self.fonts.get(self.pid,info['id']))['sha256']!=info['sha256']:raise ValueError('Frozen typography face changed')
                            resolved[key]=info
                        else:resolved[key]=self.resolve(*key)
                    info=resolved[key];e.font_asset_id=UUID(info['id']);e.font_family=None;meta=describe(self.fonts.get(self.pid,info['id']))
                coverage(meta,e.text);e.weight=valid_weight(meta,wanted)
                if e.text_style:
                    for span in e.text_style.spans:
                        if span.weight is not None and not meta['weight_min']<=span.weight<=meta['weight_max']:span.weight=None
                manifest[info['id']]=info
                if info.get('substitution'):warnings.append(info['requested_family']+' → '+info['family']+' (embedded local face)')
                if e.weight!=wanted:warnings.append(str(meta['face'])+f': requested {wanted}, physical {e.weight}')
        if not deck.theme.font_asset_id:
            info=resolved.get((body,400))
            if not info and frozen:info=next((f for f in frozen['faces'].values() if f.get('requested_family')==body and f['weight_min']<=400<=f['weight_max']),None)
            info=info or self.resolve(body,400)
            deck.theme.font_asset_id=UUID(info['id']);manifest[info['id']]=info
        deck.generation.update(typography_version='2.0',typography_policy=policy.model_dump_json(),font_manifest=__import__('json').dumps(manifest,ensure_ascii=False))
        self.store.mirror(self.pid)
        return dict(faces=manifest,warnings=sorted(set(warnings)))


def audit_deck(deck,font_loader):
    """Export/final measurement preflight; checks the actual immutable font bytes."""
    for slide in deck.slides:
        for e in slide.elements:
            if e.kind!='text' or not e.text_style:continue
            asset=e.font_asset_id or (deck.theme.font_asset_id if not e.font_family else None)
            if not asset or not font_loader:raise ValueError('Adaptive typography requires an embedded local face; resolve or upload the selected font')
            meta=from_uri(font_loader(str(asset)));coverage(meta,e.text)
            if not meta['weight_min']<=e.weight<=meta['weight_max']:raise ValueError('Requested weight is absent in '+str(meta['face'])+'; synthetic weight is disabled')
            for span in e.text_style.spans:
                if span.weight and not meta['weight_min']<=span.weight<=meta['weight_max']:raise ValueError('Span weight is absent in the embedded face')
