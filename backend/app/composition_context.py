"""Passive immutable views of authoritative native composition inputs.

No database, model, scheduler or mutable global cache is stored here. Typed
accessors return private copies; canonical snapshots and resource bytes remain
immutable for the lifetime of one composition invocation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel
from app.design_system import DesignProfile, profile_from_deck
from app.schemas import Presentation, Slide, CompositionSpec, AdaptiveCompositionSpec, ArtisticCompositionSpec
from app.typography_contracts import TypographyPolicy

CONTEXT_REVISION = 'composition-context.v1'
PRESERVATION_REVISION = 'native-preservation.ir1.18.v1'
MEASUREMENT_REVISION = 'chromium-typography-probes.v2-cache1'
T = TypeVar('T', bound=BaseModel)


def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value: str | bytes) -> str:
    return hashlib.sha256(value.encode('utf-8') if isinstance(value, str) else value).hexdigest()


@dataclass(frozen=True)
class ModelSnapshot(Generic[T]):
    model: type[T] = field(repr=False)
    payload: str = field(repr=False)

    @classmethod
    def of(cls, value: T) -> ModelSnapshot[T]:
        # Preserve ordered token dictionaries: legacy checkpoint hashes serialize
        # policies in authored role order. Fingerprints below remain canonical.
        return cls(type(value), value.model_dump_json())

    def copy(self) -> T:
        return self.model.model_validate_json(self.payload)

    @property
    def sha256(self) -> str:
        return digest(canonical(json.loads(self.payload)))


@dataclass(frozen=True)
class CanvasDimensions:
    width: float
    height: float
    unit: Literal['px'] = 'px'
    adapter: str = 'presentation-ir1.18-canvas'

    @classmethod
    def from_presentation(cls, deck: Presentation):
        # Existing Presentation validates its legacy canvas. No new size preset
        # or proportional-rescaling contract is introduced by this adapter.
        return cls(width=deck.width, height=deck.height)


@dataclass(frozen=True)
class CompositionBudgets:
    candidates: int = 6
    measurement_rounds: int = 2
    font_probes: int = 6
    cache_bytes: int = 4 * 1024 * 1024

    def __post_init__(self):
        if not (1 <= self.candidates <= 6 and 1 <= self.measurement_rounds <= 2 and 1 <= self.font_probes <= 6):
            raise ValueError('Composition budgets exceed the accepted measured bounds')
        if not 0 <= self.cache_bytes <= 8 * 1024 * 1024:
            raise ValueError('Composition measurement cache exceeds its bounded budget')


@dataclass(frozen=True)
class SemanticGroup:
    id: str
    member_ids: tuple[str, ...]
    container_ids: tuple[str, ...]


@dataclass(frozen=True)
class VerifiedResource:
    kind: Literal['font', 'image']
    id: str
    sha256: str
    uri: str = field(repr=False)

    def manifest(self):
        return {'kind': self.kind, 'id': self.id, 'sha256': self.sha256}


@dataclass(frozen=True)
class VerifiedResources:
    items: tuple[VerifiedResource, ...] = ()
    embedded_faces_only: bool = True

    def load(self, kind, identity):
        resource = next((r for r in self.items if r.kind == kind and r.id == str(identity)), None)
        if resource is None: raise ValueError('Resource is absent from the immutable composition snapshot')
        return resource.uri

    def image_loader(self, identity): return self.load('image', identity)
    def font_loader(self, identity): return self.load('font', identity)

    def manifest(self): return [r.manifest() for r in self.items]

    @property
    def sha256(self): return digest(canonical(self.manifest()))


@dataclass(frozen=True)
class CompositionContext:
    source: ModelSnapshot[Slide]
    deck: ModelSnapshot[Presentation]
    canvas: CanvasDimensions
    groups: tuple[SemanticGroup, ...]
    design: ModelSnapshot[DesignProfile]
    typography: ModelSnapshot[TypographyPolicy]
    resources: VerifiedResources
    position: int
    total: int
    source_media_area: float = 0
    preferred_json: str | None = field(default=None, repr=False)
    art_json: str | None = field(default=None, repr=False)
    neighbor_json: str = field(default='null', repr=False)
    protection_json: str = field(default='[]', repr=False)
    budgets: CompositionBudgets = field(default_factory=CompositionBudgets)
    revision: str = CONTEXT_REVISION
    preservation_revision: str = PRESERVATION_REVISION
    measurement_revision: str = MEASUREMENT_REVISION

    def preferred(self):
        if self.preferred_json is None: return None
        value = json.loads(self.preferred_json)
        model = {'2.0': CompositionSpec, '2.1': AdaptiveCompositionSpec, '2.2': ArtisticCompositionSpec}[value['version']]
        return model.model_validate(value)

    def neighbor(self): return json.loads(self.neighbor_json)

    def intent(self):
        slide = self.source.copy()
        return {'semantic_kind': slide.semantic_kind, 'preferred': json.loads(self.preferred_json) if self.preferred_json else None}

    def manifest(self, *, strategy_version: str, quality_revision: str):
        return dict(version=self.revision, source_sha256=self.source.sha256,
            canvas={'width': self.canvas.width, 'height': self.canvas.height, 'unit': self.canvas.unit, 'adapter': self.canvas.adapter},
            design_sha256=self.design.sha256, typography_sha256=self.typography.sha256,
            preferred_sha256=digest(self.preferred_json or 'null'), art_sha256=digest(self.art_json or 'null'),
            neighbor_sha256=digest(self.neighbor_json), resources=self.resources.manifest(),
            resources_sha256=self.resources.sha256, preservation_revision=self.preservation_revision,
            measurement_revision=self.measurement_revision, strategy_version=strategy_version, quality_revision=quality_revision,
            budgets={'candidates': self.budgets.candidates, 'measurement_rounds': self.budgets.measurement_rounds,
                     'font_probes': self.budgets.font_probes, 'cache_bytes': self.budgets.cache_bytes})


def build_context(deck, source, *, policy, preferred=None, design=None, position=None,
                  previous=None, image_loader=None, font_loader=None, budgets=None):
    from app.fonts import referenced_fonts
    from app.typography_fonts import from_uri
    from app.alpha_geometry import raw_image
    from app.art_direction import for_slide
    local = deck.model_copy(update={'slides': [source]})
    resources = []
    manifest = json.loads(deck.generation.get('font_manifest', '{}'))
    for identity in sorted(referenced_fonts(local)):
        if font_loader is None: raise ValueError('Fonts need a project-scoped loader')
        uri = font_loader(identity); meta = from_uri(uri)
        expected = manifest.get(identity, {}).get('sha256')
        if expected and expected != meta['sha256']: raise ValueError('Verified composition font bytes differ from the frozen manifest')
        resources.append(VerifiedResource('font', identity, meta['sha256'], uri))
    images = sorted({str(e.asset_id) for e in source.elements if e.kind == 'image' and e.asset_id})
    for identity in images:
        if image_loader is None: raise ValueError('Image assets need a project-scoped loader')
        uri = image_loader(identity); resources.append(VerifiedResource('image', identity, digest(raw_image(uri)), uri))
    embedded = all(e.font_asset_id or deck.theme.font_asset_id and not e.font_family for e in source.elements if e.kind == 'text')
    groups = tuple(SemanticGroup(gid, tuple(str(e.id) for e in source.elements if e.group_id == gid),
        tuple(str(e.id) for e in source.elements if e.group_id == gid and e.shape_purpose in ('semantic_container','diagram_node')))
        for gid in dict.fromkeys(e.group_id for e in source.elements if e.group_id))
    art = for_slide(deck, source.id)
    if position is None: position = next((i for i, s in enumerate(deck.slides) if s.id == source.id), 0)
    from app.alpha_geometry import masks_for
    masks=masks_for(source,image_loader)
    media_area=sum(masks[str(e.id)].histogram()[255] if str(e.id) in masks else e.width*e.height for e in source.elements if e.kind=='image')/(deck.width*deck.height)
    return CompositionContext(source=ModelSnapshot.of(source), deck=ModelSnapshot.of(deck),source_media_area=media_area,
        canvas=CanvasDimensions.from_presentation(deck), groups=groups,
        design=ModelSnapshot.of(design or profile_from_deck(deck)), typography=ModelSnapshot.of(policy),
        resources=VerifiedResources(tuple(resources), bool(embedded)), position=position, total=len(deck.slides),
        preferred_json=canonical(preferred.model_dump(mode='json')) if preferred else None,
        art_json=canonical(art.model_dump(mode='json')) if art else None, neighbor_json=canonical(previous),
        protection_json=canonical([{'id': str(e.id), **e.protection.model_dump(mode='json')} for e in source.elements if e.protection]),
        budgets=budgets or CompositionBudgets())
