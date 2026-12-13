from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator, field_validator, ValidationInfo
from app.canvas import CanvasSpec,CanvasContext,MAX_LOGICAL_SIZE,validate_element
from app.adaptive_contracts import Professional
from app.typography_contracts import TextStyle,TypographyProfile
from app.art_contracts import ArtStyle,ArtObservation,GrammarSpec,IconId
from app.director_contracts import DirectorLock, Family
from app.asset_contracts import AssetSettings
from app.image_contracts import QwenImageGeneration,ProviderImageGeneration,ImageMedia

Color = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]
TemplateCategory = Literal['education', 'business', 'technology', 'creative', 'focus', 'personal']
FontFamily = Literal["Arial", "Georgia", "Verdana", "Tahoma", "Trebuchet MS", "Courier New"]
PhotoFramePreset = Literal['none','soft','floating','line','photo','polaroid','matte','offset','gradient','inset','circle','browser','corners','cut','tape','leaf','stack']
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class GradientStop(Schema):
    color: Color
    opacity: float = Field(default=1, ge=0, le=1)
    offset: float = Field(ge=0, le=100)


class GradientLayer(Schema):
    kind: Literal["radial", "linear"] = "radial"
    shape: Literal['circle', 'ellipse'] = 'circle'
    center_x: float = Field(default=50, ge=0, le=100)
    center_y: float = Field(default=50, ge=0, le=100)
    angle: float = Field(default=135, ge=0, le=360)
    spread: float = Field(default=100, ge=10, le=200)
    stops: list[GradientStop] = Field(min_length=2, max_length=8)

    @model_validator(mode="after")
    def ordered_stops(self):
        if any(a.offset > b.offset for a, b in zip(self.stops, self.stops[1:])):
            raise ValueError("Gradient stops must be ordered by offset")
        return self


class BackgroundPattern(Schema):
    kind: Literal['grid', 'dots']
    color: Color = '#487FB4'
    opacity: float = Field(default=.06, ge=0, le=1)
    spacing: float = Field(default=40, ge=12, le=120)
    thickness: float = Field(default=1, ge=.5, le=3)


class BackgroundStyle(Schema):
    layers: list[GradientLayer] = Field(default_factory=list, max_length=4)
    pattern: BackgroundPattern | None = None


class Brief(Schema):
    canvas:CanvasSpec|None=Field(default=None,exclude_if=lambda value:value is None)
    asset_settings:AssetSettings=Field(default_factory=AssetSettings)
    name: ShortText
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200000)]
    source_text: str = Field(default="", max_length=200000)
    context_tokens: int | None = Field(default=None, ge=4096, le=262144)
    audience: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] = "Широкая аудитория"
    slide_count: int = Field(default=6, ge=1, le=100)
    slide_count_mode: Literal['exact', 'target', 'auto'] = 'exact'
    tolerance: int = Field(default=3, ge=0, le=20)
    min_slides: int = Field(default=1, ge=1, le=100)
    max_slides: int = Field(default=100, ge=1, le=100)
    language: Literal["ru", "en"] = "ru"
    style: Literal["editorial", "midnight", "botanical", "custom", "template"] = "editorial"
    template_id: UUID | None = None
    template_tint: Color | None = None
    template_variant: str | None = Field(default=None, max_length=40)
    heading_font: FontFamily | None = None
    body_font: FontFamily | None = None
    typography_scale: float = Field(default=1, ge=.8, le=1.2)
    layout_choices: dict[int, Literal['cover', 'content', 'closing', 'split_media', 'cards', 'columns', 'statement', 'section']] = Field(default_factory=dict, max_length=100)
    design_prompt: str = Field(default="", max_length=3000)
    include_images: bool = False
    image_policy: Literal['auto','required','off'] = 'auto'
    slide_image_policies: dict[int,Literal['auto','required','off']] = Field(default_factory=dict,max_length=100)
    semantic_design: bool = False
    composition_engine: Literal['legacy', 'v2'] = 'legacy'
    typography_engine: Literal['legacy','v2'] = 'legacy'
    typography_profile: TypographyProfile = 'educational'
    art_direction_engine: Literal['legacy','v1']='legacy'
    art_direction_style: ArtStyle='educational'
    deck_director: Literal['legacy','v1']='legacy'
    director_locks: dict[int,DirectorLock]=Field(default_factory=dict,max_length=100)
    experimental_design: Literal['legacy','kimi-editorial-v1','kimi-rich-v1']='legacy'
    vision_review: bool = False

    @model_validator(mode="after")
    def custom_description(self):
        if self.min_slides > self.max_slides:
            raise ValueError('Minimum slides must not exceed maximum slides')
        if self.style == "custom" and len(self.design_prompt.strip()) < 10:
            raise ValueError("Describe the custom design in at least 10 characters")
        if self.style == "template" and self.template_id is None:
            raise ValueError("Choose a saved template")
        if self.style != "template" and self.template_id is not None:
            raise ValueError("Template IDs require template style")
        if self.style != "template" and self.template_tint is not None:
            raise ValueError("Template tint requires template style")
        return self


class BriefUpdate(Brief):
    revision: int = Field(ge=1)


class OutlineSlide(Schema):
    title: ShortText
    purpose: Annotated[str, StringConstraints(min_length=1, max_length=300)]
    bullets: list[Annotated[str, StringConstraints(min_length=1, max_length=160)]] = Field(min_length=1, max_length=3)
    notes: str = Field(default="", max_length=2000)
    image_prompt: str = Field(default="", max_length=2000)


class Outline(Schema):
    slides: list[OutlineSlide] = Field(min_length=1, max_length=100)


class Storyboard(Schema):
    version: Literal['1.0'] = '1.0'
    status: Literal['draft', 'approved', 'designed'] = 'draft'
    outline: Outline
    source_run_id: UUID | None = None
    provider: Literal['mock', 'lmstudio', 'ollama', 'manual'] = 'manual'
    model: str = Field(default='', max_length=300)
    rewritten: dict[int, str] = Field(default_factory=dict, max_length=100)


class StoryboardUpdate(Schema):
    revision: int = Field(ge=1)
    outline: Outline
    rewrite_providers: dict[int, Literal['mock', 'lmstudio', 'ollama']] = Field(default_factory=dict, max_length=100)


class TextRewriteRequest(StoryboardUpdate):
    position: int = Field(ge=1, le=100)
    instruction: str = Field(min_length=3, max_length=2000)


class RevisionRequest(Schema):
    revision: int = Field(ge=1)


class Theme(Schema):
    name: Literal["editorial", "midnight", "botanical", "custom"] = "editorial"
    background: Color = "#F5F5F0"
    background_style: BackgroundStyle | None = None
    foreground: Color = "#202924"
    accent: Color = "#466C52"
    surface: Color = "#E4E8DE"
    font: FontFamily = "Arial"
    font_asset_id: UUID | None = None


class AITrace(Schema):
    provider: Literal["mock", "lmstudio", "ollama", "comfyui"]
    model: str = Field(max_length=300)
    instruction: str = Field(max_length=2000)
    created_at: str = Field(max_length=60)


class ImageGeneration(Schema):
    prompt_compilation:dict|None=None
    art_direction_sha256:str|None=Field(default=None,pattern=r'^[a-f0-9]{64}$')
    effective_negative_prompt:str|None=Field(default=None,max_length=1500)
    effective_prompt: str|None=Field(default=None,max_length=3000)
    palette_profile_sha256: str|None=Field(default=None,pattern=r'^[a-f0-9]{64}$')
    provider: Literal['mock','comfyui']
    job_id: UUID
    workflow: Literal['txt2img.v1','img2img.v1']
    checkpoint: str=Field(min_length=1,max_length=255)
    family: Literal['sd15','sdxl']
    prompt: str=Field(min_length=3,max_length=2000)
    negative_prompt: str=Field(default='',max_length=1500)
    seed: int=Field(ge=0,le=9007199254740991)
    width: int=Field(ge=256,le=1536)
    height: int=Field(ge=256,le=1536)
    steps: int=Field(ge=1,le=60)
    cfg: float=Field(ge=1,le=20)
    sampler: Literal['euler','dpmpp_2m']='euler'
    scheduler: Literal['normal','karras']='normal'
    denoise: float=Field(default=1,ge=.1,le=1)
    profile: Literal['conservative','balanced','quality']='balanced'
    source_asset_id: UUID|None=None
    source_sha256: str|None=Field(default=None,pattern=r'^[a-f0-9]{64}$')
    variant_index: int=Field(default=1,ge=1,le=4)
    variant_count: int=Field(default=1,ge=1,le=4)

    @model_validator(mode='after')
    def variant_bounds(self):
        if self.variant_index>self.variant_count:raise ValueError('Variant index exceeds requested count')
        return self


class BlockEffects(Schema):
    shadow: Literal['none','soft','floating']='none'
    frame: Literal['none','line','photo','polaroid','matte','offset','gradient','inset','circle','browser','corners','cut','tape','leaf','stack']='none'
    frame_color: Color='#FFFFFF'
    border_color: Color='#CCD3D8'
    border_width: int=Field(default=1,ge=0,le=12)
    frame_width: int=Field(default=12,ge=1,le=40)
    secondary_color: Color='#A777E3'
    gradient_angle: int=Field(default=135,ge=0,le=360)
    offset: int=Field(default=12,ge=2,le=24)
    rotation: float=Field(default=0,ge=-8,le=8)
    caption: str=Field(default='',max_length=60)
    caption_color: Color='#333333'


LayoutFamily = Family


class CompositionSpec(Schema):
    version: Literal['2.0'] = '2.0'
    layout_family: LayoutFamily = 'text-only'
    visual_emphasis: Literal['title','content','media','balanced'] = 'balanced'
    media_placement: Literal['none','left','right','bottom','background'] = 'none'
    media_aspect_ratio: Literal['auto','16:9','4:3','1:1','3:4'] = 'auto'
    content_density: Literal['airy','regular','compact'] = 'regular'
    alignment: Literal['left','center','right'] = 'left'
    spacing: Literal['tight','normal','relaxed'] = 'normal'
    grouping: Literal['preserve','rows','grid'] = 'preserve'
    typography_variant: Literal['display','editorial','compact'] = 'editorial'

    @model_validator(mode='after')
    def placement_contract(self):
        expected={'media-left':'left','media-right':'right','media-bottom':'bottom','full-bleed-left':'left','full-bleed-right':'right','asymmetric-split':'right'}.get(self.layout_family)
        if expected and self.media_placement!=expected:raise ValueError('Layout family requires media placement '+expected)
        if self.layout_family=='text-only' and self.media_placement!='none':raise ValueError('Text-only cannot place or hide images')
        return self


class AdaptiveCompositionSpec(CompositionSpec):
    version: Literal['2.1']='2.1'
    visual_emphasis: Literal['title','content','media','balanced','key_statement','question','metric','quote','warning','diagram','call_to_action']='balanced'
    emphasis_quote: str=Field(default='',max_length=120)


class ArtisticCompositionSpec(AdaptiveCompositionSpec):
    version:Literal['2.2']='2.2'
    grammar:GrammarSpec=Field(default_factory=GrammarSpec)


class ObjectProtection(Schema):
    """Explicit passive composition constraints, not an editor permission."""
    version: Literal['1.0'] = '1.0'
    provenance: Literal['user','imported','generated','unknown'] = 'unknown'
    layout: bool = False
    style: bool = False
    content: bool = False


Coordinate = Annotated[int, Field(strict=True, ge=0, le=1000)]
Contour = Annotated[list[tuple[Coordinate, Coordinate]], Field(min_length=2, max_length=512)]


class Vector(Schema):
    """Experimental local coordinates only. No path strings or paint servers."""
    version: Literal['vector.v1'] = 'vector.v1'
    mode: Literal['line', 'solid']
    opacity: float = Field(default=1, ge=0.05, le=1)
    contours: list[Contour] = Field(min_length=1, max_length=32)

    @model_validator(mode='after')
    def budget(self):
        if sum(map(len, self.contours)) > 512:
            raise ValueError('Vector exceeds 512 vertices')
        if self.mode == 'solid' and any(len(c) < 3 for c in self.contours):
            raise ValueError('Polygons require at least three vertices')
        return self


class Element(Schema):
    vector: Vector | None = Field(default=None, exclude_if=lambda v: v is None)
    id: UUID = Field(default_factory=uuid4)
    kind: Literal["text", "shape", "image", "connector", "icon"]
    icon_id:IconId|None=None
    icon_badge:bool=False
    role: Literal["eyebrow", "title", "body", "decoration", "footer"] = "body"
    group_id: str | None = Field(default=None, pattern=r'^[a-zA-Z0-9_-]{1,48}$')
    shape_purpose: Literal['decoration','background_panel','semantic_container','diagram_node'] | None = None
    container_style: Literal['panel','plain'] | None = None
    text_style: TextStyle | None = None
    protection: ObjectProtection | None = None
    x: float = Field(ge=0, le=MAX_LOGICAL_SIZE)
    y: float = Field(ge=0, le=MAX_LOGICAL_SIZE)
    width: float = Field(gt=0, le=MAX_LOGICAL_SIZE)
    height: float = Field(gt=0, le=MAX_LOGICAL_SIZE)
    z_index: int = Field(default=1, ge=0, le=20)
    text: str = Field(default="", max_length=600)
    font_size: int = Field(default=28, ge=8, le=200)
    font_family: FontFamily | None = None
    font_asset_id: UUID | None = None
    text_align: Literal["left", "center", "right"] = "left"
    line_height: float | None = Field(default=None, ge=0.8, le=2.5)
    color: Color = "#202924"
    fill: Color = "#E4E8DE"
    weight: Literal[400, 600, 700] = 400
    radius: int = Field(default=0, ge=0, le=400)
    asset_id: UUID | None = None
    alt: str = Field(default="", max_length=300)
    object_fit: Literal["cover", "contain"] = "cover"
    focal_x: float = Field(default=50, ge=0, le=100)
    focal_y: float = Field(default=50, ge=0, le=100)
    image_prompt: str = Field(default="", max_length=2000)
    ai: AITrace | None = None
    connector_from: UUID | None = None
    connector_to: UUID | None = None
    connector_anchor: Literal['auto','left','center'] = 'auto'
    stroke_width: int = Field(default=3, ge=1, le=12)
    image_generation: ImageGeneration|QwenImageGeneration|ProviderImageGeneration|None=None
    image_media:ImageMedia|None=None
    effects: BlockEffects|None=None

    @model_validator(mode="after")
    def bounds(self,info:ValidationInfo):
        if self.vector and (self.kind != 'shape' or self.effects or self.radius or
                            self.shape_purpose != 'background_panel' or self.container_style != 'panel'):
            raise ValueError('Vector requires an unframed graphic panel')
        if self.text_style:
            if self.kind!='text':raise ValueError('Text style requires text')
            previous=0
            for span in self.text_style.spans:
                if span.start<previous or span.end<=span.start or self.text[span.start:span.end]!=span.text:raise ValueError('Typography spans must quote nonoverlapping existing text by Unicode code-point offsets')
                previous=span.end
        if self.container_style and (self.kind!='shape' or not self.shape_purpose):raise ValueError('Container presentation requires a classified shape')
        if (self.kind=='icon') != (self.icon_id is not None):raise ValueError('Native icons require a known local catalog ID')
        if self.icon_badge and self.kind!='icon':raise ValueError('Icon badge requires an icon')
        if self.kind=='icon' and self.text:raise ValueError('Use native text elements for editable icon labels')
        if self.shape_purpose and self.kind != 'shape':
            raise ValueError('Shape purpose requires a shape')
        if self.effects and self.kind not in ('image','shape'):raise ValueError('Block effects require an image or shape')
        if self.effects and self.kind!='image' and (self.effects.frame not in ('none','line') or self.effects.rotation or self.effects.caption):raise ValueError('Photo frames, captions and rotation require an image')
        if self.effects and self.effects.frame=='circle' and abs(self.width-self.height)>.01:raise ValueError('Circle frames require equal width and height')
        if self.image_generation and self.kind!='image':raise ValueError('Only image blocks may store image generation metadata')
        if self.kind == 'connector':
            if self.x!=0 or self.y!=0:
                raise ValueError('Connector geometry starts at the owning canvas origin')
            if not self.connector_from or not self.connector_to or self.connector_from == self.connector_to:
                raise ValueError('A connector needs two distinct endpoint elements')
            if self.text:
                raise ValueError('Use a separate editable text element for connector labels')
        elif self.connector_from or self.connector_to or self.connector_anchor != 'auto':
            raise ValueError('Only connectors may reference endpoints or a routing anchor')
        validate_element(self,(info.context or {}).get('canvas') or CanvasContext.resolve())
        if self.kind == "text" and not self.text.strip():
            raise ValueError("Text elements must not be empty")
        if self.role == "title" and len(self.text) > 120:
            raise ValueError("Slide titles are limited to 120 characters")
        if self.kind == "image" and self.asset_id is None and not self.image_prompt.strip():
            raise ValueError("Image blocks require an asset or a generation prompt")
        if self.kind != "image" and self.image_prompt:
            raise ValueError("Only image blocks may store generation prompts")
        if self.kind != "image" and self.asset_id is not None:
            raise ValueError("Only image elements can reference image assets")
        if self.kind != "text" and (self.font_asset_id or self.font_family):
            raise ValueError("Only text elements can reference fonts")
        if self.font_family and self.font_asset_id:
            raise ValueError("Choose a built-in font or a project font")
        return self


class Slide(Schema):
    id: UUID = Field(default_factory=uuid4)
    title: ShortText
    layout: Literal["hero", "cards", "split", "closing", "custom"]
    elements: list[Element] = Field(min_length=1, max_length=30)
    notes: str = Field(default="", max_length=2000)
    source_ids: list[UUID] = Field(default_factory=list, max_length=20)
    source_chunk_ids: list[Annotated[str, StringConstraints(pattern=r'^p[0-9]{4,6}$')]] = Field(default_factory=list, max_length=1000)
    background: Color | None = None
    background_style: BackgroundStyle | None = None
    ai: AITrace | None = None
    semantic_kind: Literal['text','cards','comparison','process','callout'] | None = None
    composition: CompositionSpec | AdaptiveCompositionSpec | ArtisticCompositionSpec | None = None

    @model_validator(mode='after')
    def connector_endpoints(self):
        if sum(len(c) for e in self.elements if e.vector for c in e.vector.contours) > 2048:
            raise ValueError('Page exceeds 2048 vector vertices')
        nodes = {e.id for e in self.elements if e.kind != 'connector'}
        for element in self.elements:
            if element.kind == 'connector' and (element.connector_from not in nodes or element.connector_to not in nodes):
                raise ValueError('Connector endpoints must belong to this slide')
        return self


class Presentation(Schema):
    schema_version: Literal["1.15","1.16","1.17","1.18","1.19","1.20"] = "1.15"
    project_id: UUID
    title: ShortText
    language: Literal["ru", "en"] = "ru"
    canvas:CanvasSpec|None=Field(default=None,exclude_if=lambda value:value is None)
    width: int|float = Field(default=1280,gt=0,le=MAX_LOGICAL_SIZE)
    height: int|float = Field(default=720,gt=0,le=MAX_LOGICAL_SIZE)
    theme: Theme
    slides: list[Slide] = Field(min_length=1, max_length=100)
    generation: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode='before')
    @classmethod
    def canvas_geometry(cls,value):
        if not isinstance(value,dict):return value
        if value.get('schema_version','1.15') not in {f'1.{i}' for i in range(21)}:
            raise ValueError('Unsupported Presentation IR version')
        context=CanvasContext.resolve(value.get('canvas'))
        if context.legacy:
            if value.get('width',1280)!=1280 or value.get('height',720)!=720:
                raise ValueError('Nonlegacy dimensions require an explicit CanvasSpec')
            if value.get('schema_version') in ('1.19','1.20'):raise ValueError('IR 1.19+ requires CanvasSpec')
            return value
        for field in ('width','height'):
            if field in value and (not isinstance(value[field],(int,float)) or abs(value[field]-getattr(context,field))>1e-6):
                raise ValueError('Resolved width/height mirror conflicts with authoritative CanvasSpec')
        return {**value,'width':context.width,'height':context.height,'schema_version':'1.20' if value.get('schema_version')=='1.20' else '1.19'}

    @field_validator('slides',mode='before')
    @classmethod
    def owning_canvas(cls,value,info):
        context=CanvasContext.resolve(info.data.get('canvas'))
        return [Slide.model_validate(s.model_dump(mode='json') if isinstance(s,Slide) else s,context={'canvas':context}) for s in value]

    @model_validator(mode="before")
    @classmethod
    def migrate_v1(cls, value):
        if isinstance(value, dict) and value.get("schema_version") in ("1.0", "1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "1.7", "1.8", "1.9", "1.10", "1.11", "1.12", "1.13", "1.14"):
            return {**value, "schema_version": "1.15"}
        return value

    @model_validator(mode="after")
    def stable_ids(self):
        ids = [str(s.id) for s in self.slides] + [str(e.id) for s in self.slides for e in s.elements]
        if len(ids) != len(set(ids)):
            raise ValueError("Slide and element IDs must be unique")
        if self.schema_version=='1.15' and any(e.image_media is not None or isinstance(e.image_generation,(QwenImageGeneration,ProviderImageGeneration)) for s in self.slides for e in s.elements):self.schema_version='1.16'
        if self.schema_version in ('1.15','1.16') and any(e.connector_anchor!='auto' for s in self.slides for e in s.elements):self.schema_version='1.17'
        if self.schema_version != '1.20' and any(e.vector for s in self.slides for e in s.elements):
            raise ValueError('Vector requires experimental IR 1.20')
        if self.canvas and self.schema_version == '1.20':
            return self
        if self.canvas:self.schema_version='1.19'
        elif any(e.protection is not None for s in self.slides for e in s.elements):self.schema_version='1.18'
        return self


class PresentationUpdate(Schema):
    revision: int = Field(ge=1)
    presentation: Presentation


class DesignBox(Schema):
    x: float = Field(ge=0, le=1279)
    y: float = Field(ge=0, le=719)
    width: float = Field(ge=1, le=1280)
    height: float = Field(ge=1, le=720)

    @model_validator(mode="after")
    def inside(self):
        if self.x + self.width > 1280 or self.y + self.height > 720:
            raise ValueError("Design box is outside 1280x720")
        return self


class DesignTextBox(DesignBox):
    font_size: int = Field(ge=16, le=100)
    weight: Literal[400, 600, 700] = 400
    text_align: Literal["left", "center", "right"] = "left"
    color: Color


class DesignShape(DesignBox):
    fill: Color
    radius: int = Field(default=0, ge=0, le=400)

    @model_validator(mode="before")
    @classmethod
    def clip_corner_decoration(cls, value):
        # LLMs commonly draw a corner decoration partly outside the canvas.
        # Clip only bounded, finite decoration rectangles; text/image frames
        # and persisted IR keep their existing strict geometry validation.
        import math
        if not isinstance(value, dict): return value
        coordinates = [value.get(key) for key in ("x", "y", "width", "height")]
        if not all(type(number) in (int, float) and math.isfinite(number) for number in coordinates): return value
        x, y, width, height = coordinates
        if not (-1280 <= x <= 1279 and -720 <= y <= 719 and 1 <= width <= 1280 and 1 <= height <= 720): return value
        left, top = max(0, x), max(0, y)
        right, bottom = min(1280, x + width), min(720, y + height)
        if right - left < 1 or bottom - top < 1: return value
        return {**value, "x": left, "y": top, "width": right - left, "height": bottom - top}


class DesignLayout(Schema):
    title: DesignTextBox
    body: DesignTextBox
    image: DesignBox | None = None
    decorations: list[DesignShape] = Field(default_factory=list, max_length=8)

    @model_validator(mode="after")
    def readable_regions(self):
        # Expand undersized generated frames in place, keeping them on canvas.
        # This is proposal normalization; authored Element geometry stays strict.
        for box, min_width, min_height in [(self.title, 240, 80), (self.body, 240, 180)] + ([(self.image, 150, 150)] if self.image else []):
            box.width, box.height = max(box.width, min_width), max(box.height, min_height)
            box.x, box.y = min(box.x, 1280 - box.width), min(box.y, 720 - box.height)
        boxes = [self.title, self.body] + ([self.image] if self.image else [])
        overlap = any(min(a.x + a.width, b.x + b.width) > max(a.x, b.x) and min(a.y + a.height, b.y + b.height) > max(a.y, b.y)
                      for i, a in enumerate(boxes) for b in boxes[i + 1:])
        if overlap:
            # Repair model geometry without replacing its palette, typography,
            # decoration or content with a canned template. Legal layouts remain
            # unchanged; colliding content is reflowed below the model's title.
            title, body, image = self.title, self.body, self.image
            title.height = min(title.height, 220)
            title.y = min(title.y, 240)
            top = title.y + title.height + 24
            body.y = max(top, min(body.y, 720 - 32 - 180))
            body.height = min(body.height, 720 - 32 - body.y)
            if image:
                image_right = image.x + image.width / 2 >= body.x + body.width / 2
                left = max(32, min(title.x, body.x, image.x, 160))
                right = min(1248, max(title.x + title.width, body.x + body.width, image.x + image.width, left + 700))
                image.width = min(max(image.width, 150), (right - left) * 0.48)
                body.width = right - left - image.width - 32
                body.x = left if image_right else left + image.width + 32
                image.x = left + body.width + 32 if image_right else left
                image.y = max(top, min(image.y, 720 - 32 - 150))
                image.height = min(image.height, 720 - 32 - image.y)
        if self.title.width < 240 or self.title.height < 80 or self.body.width < 240 or self.body.height < 180:
            raise ValueError("Provide readable title and body regions")
        return self


class DesignPalette(Schema):
    background: Color
    background_style: BackgroundStyle | None = None
    foreground: Color
    accent: Color
    surface: Color
    font: FontFamily


class DesignPlan(Schema):
    name: str = Field(min_length=1, max_length=80)
    palette: DesignPalette
    cover: DesignLayout
    content: DesignLayout
    closing: DesignLayout


class ReferenceSettings(Schema):
    tags: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]] = Field(default_factory=list, max_length=12)
    comment: str = Field(default='', max_length=2000)
    kind: Literal['presentation', 'palette', 'typography', 'layout', 'image', 'brand', 'negative'] = 'presentation'
    priority: int = Field(default=50, ge=0, le=100)
    scope: Literal['project', 'slides', 'element'] = 'project'
    slides: list[int] = Field(default_factory=list, max_length=100)
    element_id: UUID | None = None
    element_slide: int | None = Field(default=None, ge=1, le=100)
    use_palette: bool = True
    use_typography: bool = True
    use_layout: bool = True
    use_imagery: bool = True

    @model_validator(mode='after')
    def valid_scope(self):
        if any(n < 1 or n > 100 for n in self.slides) or len(self.slides) != len(set(self.slides)):
            raise ValueError('Slide positions must be unique integers from 1 to 100')
        if self.scope == 'slides' and not self.slides or self.scope != 'slides' and self.slides:
            raise ValueError('Slide scope requires slide positions; other scopes must not contain them')
        if (self.scope == 'element') != (self.element_id is not None):
            raise ValueError('Element scope requires an element ID')
        if self.scope != 'element' and self.element_slide is not None:
            raise ValueError('Only element scope can contain an element slide position')
        return self


class ReferenceUpdate(Schema):
    revision: int = Field(ge=1)
    settings: ReferenceSettings


class ReferenceAnalysisRequest(Schema):
    revision: int = Field(ge=1)
    page: int = Field(default=1, ge=1, le=200)
    force: bool = False
    art_direction:bool=False


class StyleObservation(Schema):
    palette: DesignPalette
    typography: str = Field(min_length=1, max_length=500)
    composition: str = Field(min_length=1, max_length=700)
    image_style: str = Field(min_length=1, max_length=500)
    density: Literal['airy', 'balanced', 'dense']
    caveats: str = Field(default='', max_length=500)
    art_direction:ArtObservation|None=None


class StyleEvidence(Schema):
    reference_id: UUID
    project_id: UUID
    name: str = Field(max_length=200)
    sha256: Annotated[str, StringConstraints(pattern=r'^[a-f0-9]{64}$')]
    provider: Literal['mock', 'lmstudio', 'ollama']
    model: str = Field(max_length=300)
    page: int = Field(ge=1, le=200)
    settings: ReferenceSettings


class ScopedStyle(Schema):
    evidence: StyleEvidence
    observation: StyleObservation


class StyleProfile(Schema):
    version: Literal['1.0'] = '1.0'
    enabled: bool = True
    palette: DesignPalette
    typography: str = Field(default='', max_length=500)
    composition: str = Field(default='', max_length=700)
    image_style: str = Field(default='', max_length=500)
    density: Literal['airy', 'balanced', 'dense'] = 'balanced'
    avoid: list[Annotated[str, StringConstraints(max_length=700)]] = Field(default_factory=list, max_length=32)
    apply_palette: bool = True
    apply_typography: bool = True
    evidence: list[StyleEvidence] = Field(default_factory=list, max_length=32)
    overrides: list[ScopedStyle] = Field(default_factory=list, max_length=32)
    art_direction:ArtObservation|None=None
    art_apply_layout:bool=True
    art_apply_imagery:bool=True


class StyleProfileUpdate(Schema):
    revision: int = Field(ge=1)
    profile: StyleProfile


class ImagePrompt(Schema):
    prompt: str = Field(min_length=10, max_length=2000)


class ImagePromptRequest(Schema):
    previous_prompt:str=Field(default='',max_length=2000)
    style_context: dict=Field(default_factory=dict,max_length=12)
    revision: int = Field(ge=1)
    slide_title: str = Field(min_length=1, max_length=120)
    slide_text: str = Field(default="", max_length=2000)
    instruction: str = Field(default="", max_length=2000)
    presentation: Presentation|None = None
    slide_id: UUID|None = None


class TemplateBlock(Schema):
    slot: Literal["title", "body", "image", "project", "page", "eyebrow", "decoration"]
    element: Element
    color_token: Literal['background', 'surface', 'foreground', 'heading', 'accent', 'muted', 'on_accent'] | None = None
    fill_token: Literal['background', 'surface', 'foreground', 'heading', 'accent', 'muted', 'on_accent'] | None = None
    typography_role: Literal['display', 'title', 'body', 'caption'] | None = None


class TemplateLayout(Schema):
    elements: list[TemplateBlock] = Field(min_length=1, max_length=30)
    background: Color | None = None
    background_style: BackgroundStyle | None = None
    background_token: Literal['background', 'surface', 'foreground', 'heading', 'accent', 'muted', 'on_accent'] | None = None

    @model_validator(mode="after")
    def content_slots(self):
        if not any(item.slot == "title" for item in self.elements) or not any(item.slot == "body" for item in self.elements):
            raise ValueError("Each template layout needs a title and body text")
        return self


class ThemeColors(Schema):
    background: Color
    surface: Color
    foreground: Color
    heading: Color
    accent: Color
    muted: Color
    on_accent: Color


class TypographyTokens(Schema):
    heading_font: FontFamily = 'Georgia'
    body_font: FontFamily = 'Arial'
    display: int = Field(default=60, ge=32, le=80)
    title: int = Field(default=42, ge=28, le=64)
    body: int = Field(default=28, ge=20, le=36)
    caption: int = Field(default=16, ge=16, le=24)
    heading_weight: Literal[400, 600, 700] = 700
    body_weight: Literal[400, 600, 700] = 400
    heading_line_height: float = Field(default=1.1, ge=1, le=1.5)
    body_line_height: float = Field(default=1.3, ge=1, le=1.8)


class ThemeTokens(Schema):
    colors: ThemeColors
    typography: TypographyTokens = Field(default_factory=TypographyTokens)
    radius: int = Field(default=20, ge=0, le=80)
    spacing: int = Field(default=32, ge=16, le=64)


class ColorVariant(Schema):
    id: Annotated[str, StringConstraints(pattern=r'^[a-z][a-z0-9_-]{0,39}$')]
    name: ShortText
    colors: ThemeColors


class TemplateSpec(Schema):
    professional: Professional | None = Field(default=None, exclude_if=lambda v:v is None)
    version: Literal['1.0', '2.0'] = '1.0'
    tokens: ThemeTokens | None = None
    variants: list[ColorVariant] = Field(default_factory=list, max_length=8)
    layouts: dict[Literal['split_media', 'cards', 'columns', 'statement', 'section'], TemplateLayout] = Field(default_factory=dict, max_length=5)
    style_profile: StyleProfile | None = None
    theme: Theme
    cover: TemplateLayout
    content: TemplateLayout
    closing: TemplateLayout
    design_prompt: str = Field(default="", max_length=3000)
    source_provider: Literal["mock", "lmstudio", "ollama", "manual"] = "manual"

    @model_validator(mode='after')
    def unique_variants(self):
        if self.professional and (self.version!='2.0' or not self.tokens or self.style_profile):
            raise ValueError('Professional requires typed v2 tokens without a competing reference profile')
        if len({v.id for v in self.variants}) != len(self.variants):
            raise ValueError('Color variant IDs must be unique')
        return self


class DesignSelection(Schema):
    asset_settings:AssetSettings=Field(default_factory=AssetSettings)
    deck_director: Literal['legacy','v1']='legacy'
    director_locks: dict[int,DirectorLock]=Field(default_factory=dict,max_length=100)
    style: Literal['editorial', 'midnight', 'botanical', 'custom', 'template'] = 'editorial'
    template_id: UUID | None = None
    template_tint: Color | None = None
    template_variant: str | None = Field(default=None, max_length=40)
    heading_font: FontFamily | None = None
    body_font: FontFamily | None = None
    typography_scale: float = Field(default=1, ge=.8, le=1.2)
    design_prompt: str = Field(default='', max_length=3000)
    include_images: bool = True
    image_policy: Literal['auto','required','off']='auto'
    slide_image_policies: dict[int,Literal['auto','required','off']]=Field(default_factory=dict,max_length=100)
    semantic_design: bool = False
    composition_engine: Literal['legacy', 'v2'] = 'legacy'
    typography_engine: Literal['legacy','v2'] = 'legacy'
    typography_profile: TypographyProfile = 'educational'
    art_direction_engine: Literal['legacy','v1']='legacy'
    art_direction_style: ArtStyle='educational'
    experimental_design: Literal['legacy','kimi-editorial-v1','kimi-rich-v1']='legacy'
    vision_review: bool = False
    layout_choices: dict[int, Literal['cover', 'content', 'closing', 'split_media', 'cards', 'columns', 'statement', 'section']] = Field(default_factory=dict, max_length=100)


class ResolveFontRequest(Schema):
    revision:int=Field(ge=1)
    family:FontFamily
    weight:Literal[400,600,700]=400


class DesignStart(RevisionRequest):
    design: DesignSelection


class StylePreviewRequest(PresentationUpdate):
    design: DesignSelection


class TemplatePreviewRequest(Schema):
    design: DesignSelection = Field(default_factory=DesignSelection)


class AppliedTemplate(Schema):
    template_id: UUID
    name: ShortText
    spec: TemplateSpec


class SaveTemplateRequest(PresentationUpdate):
    name: ShortText
    description: str = Field(default="", max_length=1000)
    category: TemplateCategory = 'personal'
    content_slide_id: UUID


class TemplateCategoryUpdate(Schema):
    revision: int = Field(ge=1)
    category: TemplateCategory


class RegenerateRequest(PresentationUpdate):
    method: Literal['rewrite','tools']='rewrite'
    slide_id: UUID
    element_id: UUID | None = None
    instruction: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2000)]


class ElementPatch(Schema):
    photo_frame: PhotoFramePreset|None=None
    photo_caption: str|None=Field(default=None,max_length=60)
    photo_rotation: float|None=Field(default=None,ge=-8,le=8)
    photo_color: Color|None=None
    photo_secondary_color: Color|None=None
    photo_caption_color: Color|None=None
    text: str | None = Field(default=None, max_length=600)
    image_prompt: str | None = Field(default=None, max_length=2000)
    alt: str | None = Field(default=None, max_length=300)
    x: float | None = Field(default=None, ge=0, le=1280)
    y: float | None = Field(default=None, ge=0, le=720)
    width: float | None = Field(default=None, gt=0, le=1280)
    height: float | None = Field(default=None, gt=0, le=720)
    font_size: int | None = Field(default=None, ge=16, le=100)
    font_family: FontFamily | None = None
    color: Color | None = None
    fill: Color | None = None
    weight: Literal[400, 600, 700] | None = None
    radius: int | None = Field(default=None, ge=0, le=400)
    z_index: int | None = Field(default=None, ge=0, le=20)
    text_align: Literal["left", "center", "right"] | None = None
    line_height: float | None = Field(default=None, ge=0.8, le=2.5)
    object_fit: Literal["cover", "contain"] | None = None
    focal_x: float | None = Field(default=None, ge=0, le=100)
    focal_y: float | None = Field(default=None, ge=0, le=100)

    @model_validator(mode="after")
    def changed(self):
        if not self.model_dump(exclude_none=True):
            raise ValueError("Return at least one changed property")
        return self


class IndexedPatch(Schema):
    index: int = Field(ge=0, le=29)
    patch: ElementPatch


class NewBlock(Schema):
    photo_frame: PhotoFramePreset='none'
    photo_caption: str=Field(default='',max_length=60)
    photo_rotation: float|None=Field(default=None,ge=-8,le=8)
    photo_color: Color|None=None
    photo_secondary_color: Color|None=None
    photo_caption_color: Color|None=None
    kind: Literal["text", "shape", "image"]
    role: Literal["eyebrow", "title", "body", "decoration", "footer"] = "body"
    box: DesignBox
    text: str = Field(default="", max_length=600)
    image_prompt: str = Field(default="", max_length=2000)
    font_size: int = Field(default=28, ge=16, le=100)
    color: Color = "#202924"
    fill: Color = "#E4E8DE"
    weight: Literal[400, 600, 700] = 400
    radius: int = Field(default=0, ge=0, le=400)
    text_align: Literal["left", "center", "right"] = "left"


class SlideRewrite(Schema):
    title: ShortText | None = None
    notes: str | None = Field(default=None, max_length=2000)
    background: Color | None = None
    background_style: BackgroundStyle | None = None
    changes: list[IndexedPatch] = Field(default_factory=list, max_length=30)
    remove_indices: list[int] = Field(default_factory=list, max_length=30)
    new_blocks: list[NewBlock] = Field(default_factory=list, max_length=8)

    @model_validator(mode="after")
    def distinct_targets(self):
        ids = [change.index for change in self.changes] + self.remove_indices
        if len(set(ids)) != len(ids):
            raise ValueError("Do not edit/remove the same block twice")
        if not ids and not self.new_blocks and self.title is None and self.notes is None and self.background is None and self.background_style is None:
            raise ValueError("Return a changed slide")
        return self
