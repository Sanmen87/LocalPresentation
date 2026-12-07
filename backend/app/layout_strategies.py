"""Functional Classic/Editorial adapters; quality policies stay incomparable."""
from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Protocol
from app.composition_context import CompositionContext, canonical
from app.schemas import CompositionSpec, AdaptiveCompositionSpec, ArtisticCompositionSpec, Slide


@dataclass(frozen=True)
class QualityPolicy:
    id: str
    revision: str
    original_margin: float = 0


@dataclass(frozen=True)
class CandidateProposal:
    label: str
    payload: str
    original: bool = False

    def spec(self):
        value = json.loads(self.payload)
        model = {'2.0': CompositionSpec, '2.1': AdaptiveCompositionSpec, '2.2': ArtisticCompositionSpec}[value['version']]
        return model.model_validate(value)


@dataclass
class PreparedCandidate:
    slide: Slide
    plan: dict
    proposal: CandidateProposal


class LayoutStrategy(Protocol):
    name: str
    version: str
    quality: QualityPolicy

    def eligible(self, context: CompositionContext) -> bool: ...
    def propose(self, context: CompositionContext) -> list[CandidateProposal]: ...
    def initial_geometry(self, context: CompositionContext, proposal: CandidateProposal) -> PreparedCandidate: ...
    def adapt(self, context: CompositionContext, candidate: Slide, plan: dict, probes: dict) -> Slide: ...
    def diagnostics(self, context: CompositionContext) -> dict: ...
    def execute_legacy(self, context: CompositionContext, capture=None) -> tuple[Slide, dict]: ...


class ClassicStrategy:
    name = 'classic'
    version = 'classic-adapter.v1'
    quality = QualityPolicy('classic-typography-art', 'typography2.0/art1.0/director1.0')

    def __init__(self, extension=None): self.extension = extension

    def eligible(self, context): return context.preferred() is not None

    def propose(self, context):
        from app.composition import candidate_specs
        source, preferred = context.source.copy(), context.preferred()
        values = self.extension.candidates(source, preferred) if self.extension else candidate_specs(source, preferred)
        return [CandidateProposal(str(i), canonical(s.model_dump(mode='json'))) for i, s in enumerate(values)]

    def initial_geometry(self, context, proposal):
        from app.typography_engine import prepare
        from app.preservation import restore
        source = context.source.copy()
        slide, plan = (self.extension.prepare if self.extension else prepare)(source, proposal.spec(), context.design.copy(), context.typography.copy())
        return PreparedCandidate(restore(source, slide), plan, proposal)

    def adapt(self, context, candidate, plan, probes):
        from app.typography_engine import adapt
        from app.preservation import restore
        return restore(context.source.copy(), (self.extension.adapt if self.extension else adapt)(candidate, plan, probes, context.typography.copy()))

    def diagnostics(self, context):
        return {'strategy': self.name, **context.manifest(strategy_version=self.version, quality_revision=self.quality.revision)}

    def execute_legacy(self, context, capture=None):
        from app.typography_engine import choose
        resources = context.resources
        return choose(context.deck.copy(), context.source.copy(), context.preferred(), context.design.copy(),
            resources.image_loader, resources.font_loader, context.typography.copy(), capture, self.extension)


class EditorialStrategy:
    name = 'editorial'
    version = 'editorial-adapter.v1'
    quality = QualityPolicy('editorial-intent', 'kimi-editorial-v1.1-stable.1/quality.v1', 1.5)

    def eligible(self, context):
        return any(e.kind == 'text' and e.role == 'title' for e in context.source.copy().elements)

    def propose(self, context):
        # Consult the existing module hook, including its bounded test overrides.
        from app.experimental_engine import strategies
        return [CandidateProposal(s, s, s == 'original') for s in strategies(context.source.copy(), context.position, context.total)]

    def initial_geometry(self, context, proposal):
        from app.experimental_layout import prepare
        slide, plan = prepare(context.source.copy(), proposal.label, context.position, context.total,
                              context.typography.copy(), context.neighbor())
        return PreparedCandidate(slide, plan, proposal)

    def adapt(self, context, candidate, plan, probes):
        from app.experimental_layout import adapt, preserve_user_objects
        return preserve_user_objects(context.source.copy(), adapt(candidate, plan, probes, context.typography.copy()))

    def diagnostics(self, context):
        return {'strategy': self.name, 'original_margin': self.quality.original_margin,
                **context.manifest(strategy_version=self.version, quality_revision=self.quality.revision)}

    def execute_legacy(self, context, capture=None):
        from app.experimental_engine import choose_slide
        resources = context.resources
        return choose_slide(context.deck.copy(), context.source.copy(), context.position,
            resources.image_loader, resources.font_loader, context.typography.copy(), context.neighbor(), capture)
