"""Measured raster alpha and bounded pixel-mask geometry, never model offsets."""
import base64,hashlib,io,math
from collections import OrderedDict
from PIL import Image,ImageChops
from app.image_contracts import AlphaAnalysis

_cache=OrderedDict()
VISIBLE=8

def analyze(data:bytes):
    digest=hashlib.sha256(data).hexdigest()
    if digest in _cache:
        _cache.move_to_end(digest);return _cache[digest]
    with Image.open(io.BytesIO(data)) as image:
        if image.width*image.height>16_000_000:raise ValueError('Alpha analysis exceeds the existing raster budget')
        if 'A' not in image.getbands() and 'transparency' not in image.info:result=None
        else:
            alpha=image.convert('RGBA').getchannel('A');hist=alpha.histogram();count=image.width*image.height
            result=AlphaAnalysis(width=image.width,height=image.height,alpha_sha256=hashlib.sha256(alpha.tobytes()).hexdigest(),
                minimum=alpha.getextrema()[0],maximum=alpha.getextrema()[1],transparent_pixels=hist[0],partial_pixels=sum(hist[1:255]),opaque_pixels=hist[255],
                visible_bbox=alpha.point([0 if n<=VISIBLE else 255 for n in range(256)]).getbbox(),
                solid_bbox=alpha.point([0 if n<240 else 255 for n in range(256)]).getbbox(),
                visible_fraction=sum(hist[VISIBLE+1:])/count,has_transparency=hist[0]+sum(hist[1:255])>0).model_dump(mode='json')
    _cache[digest]=result
    while len(_cache)>256:_cache.popitem(last=False)
    return result

def is_cutout(e):
    return bool(e.kind=='image' and e.asset_id and e.image_media and e.image_media.kind=='isolated_object'
                and (not e.effects or e.effects.frame=='none' and e.effects.shadow=='none' and not e.effects.rotation))

def raw_image(value):
    if not isinstance(value,str) or not value.startswith(('data:image/png;base64,','data:image/jpeg;base64,','data:image/webp;base64,')):raise ValueError('Alpha geometry requires the verified local raster loader')
    return base64.b64decode(value.split(',',1)[1],validate=True)

def world_mask(e,loader,canvas=None):
    """Native 1280x720 mask, with actual contain/cover and object-position geometry."""
    data=raw_image(loader(str(e.asset_id)))
    with Image.open(io.BytesIO(data)) as image:
        alpha=image.convert('RGBA').getchannel('A')
        scale=(min if e.object_fit=='contain' else max)(e.width/image.width,e.height/image.height)
        size=(max(1,round(image.width*scale)),max(1,round(image.height*scale)))
        if canvas and not canvas.legacy:
            # Render only the visible local slot. An extreme cover ratio must
            # not allocate an unbounded full resized source bitmap.
            ox=(e.width-image.width*scale)*e.focal_x/100;oy=(e.height-image.height*scale)*e.focal_y/100
            alpha=alpha.transform((max(1,math.ceil(e.width)),max(1,math.ceil(e.height))),Image.Transform.AFFINE,
                (1/scale,0,-ox/scale,0,1/scale,-oy/scale),Image.Resampling.BICUBIC)
            offset=(0,0)
        else:
            alpha=alpha.resize(size,Image.Resampling.LANCZOS)
            offset=(round((e.width-size[0])*e.focal_x/100),round((e.height-size[1])*e.focal_y/100))
    width,height=max(1,math.ceil(e.width)),max(1,math.ceil(e.height));local=Image.new('L',(width,height))
    local.paste(alpha,offset)
    # One pixel conservatism bounds CSS subpixel/antialiasing differences.
    from PIL import ImageFilter
    local=local.point([0 if n<=VISIBLE else 255 for n in range(256)]).filter(ImageFilter.MaxFilter(3))
    dimensions=(math.ceil(canvas.width),math.ceil(canvas.height)) if canvas else (1280,720)
    world=Image.new('L',dimensions);world.paste(local,(math.floor(e.x),math.floor(e.y)));return world

def masks_for(slide,loader,canvas=None):
    if not loader:return {}
    return {str(e.id):world_mask(e,loader,canvas) for e in slide.elements if is_cutout(e)}

def overlap(a,b,masks):
    left,top=math.floor(max(a.x,b.x)),math.floor(max(a.y,b.y));right,bottom=math.ceil(min(a.x+a.width,b.x+b.width)),math.ceil(min(a.y+a.height,b.y+b.height))
    if right<=left or bottom<=top:return 0
    am,bm=masks.get(str(a.id)),masks.get(str(b.id))
    if am is None and bm is None:return max(0,min(a.x+a.width,b.x+b.width)-max(a.x,b.x))*max(0,min(a.y+a.height,b.y+b.height)-max(a.y,b.y))
    cut=(left,top,right,bottom)
    mask=ImageChops.multiply(am.crop(cut),bm.crop(cut)) if am is not None and bm is not None else (am if am is not None else bm).crop(cut)
    return mask.histogram()[255]

def actual_media(data,kind='isolated_object',purpose='transparent_cutout'):
    alpha=analyze(data)
    return dict(version='1.0',kind=kind,purpose=purpose,asset_sha256=hashlib.sha256(data).hexdigest(),alpha=alpha,overlap_policy='no_visible_text_overlap')

def fit_visible(e,loader,canvas=None):
    """Use the authored media slot for visible pixels; retain the full editable PNG.

    At most eight arithmetic trials, no model/browser calls. Both the source
    frame and the measured silhouette must stay inside their allowed regions.
    """
    if not loader or not is_cutout(e):return None
    data=raw_image(loader(str(e.asset_id)));a=analyze(data)
    if not a or not a['has_transparency'] or not a['visible_bbox']:return None
    l,t,r,b=a['visible_bbox'];iw,ih=a['width'],a['height'];x,y,w,h=e.x,e.y,e.width,e.height
    cw,ch=(canvas.width,canvas.height) if canvas else (1280,720)
    scale=min(w/(r-l),h/(b-t),cw/iw,ch/ih)
    for _ in range(8):
        fw,fh=iw*scale,ih*scale
        xmin=max(0,x-l*scale);xmax=min(cw-fw,x+w-r*scale)
        ymin=max(0,y-t*scale);ymax=min(ch-fh,y+h-b*scale)
        if xmin<=xmax and ymin<=ymax:
            from app.composition_layouts import box
            px=min(xmax,max(xmin,x+w/2-(l+r)*scale/2));py=min(ymax,max(ymin,y+h/2-(t+b)*scale/2))
            box(e,(px,py,fw,fh));e.object_fit='contain';e.focal_x=e.focal_y=50
            return dict(slot=[x,y,w,h],source_bbox=[l,t,r,b],scale=round(scale,6),frame=[e.x,e.y,e.width,e.height],source_sha256=hashlib.sha256(data).hexdigest())
        scale*=.9
    return dict(slot=[x,y,w,h],fallback='No safe alpha enlargement inside artboard; original geometry retained')
