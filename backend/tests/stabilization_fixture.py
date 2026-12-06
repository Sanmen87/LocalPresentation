"""Frozen actual Gemma inputs; isolated native reconstruction, no inference."""
import json
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

from app.art_contracts import ArtDirectionProfile
from app.art_direction import snapshot
from app.composition_layouts import annotate
from app.db import Store, Project
from app.design_system import DesignProfile
from app.presentation import compose
from app.schemas import Brief, Outline, ArtisticCompositionSpec
from app.typography_contracts import TypographyPolicy
from app.typography_fonts import Registry, FontStore
from app.typography_layout import assign_roles
from app.visual_design import compose_base
from app.visual_grammar import attach_sources, normalize_roles


def frozen_case(root):
    value = json.loads((Path(__file__).parent / 'fixtures/gemma_telemetry_failure.json').read_text(encoding='utf-8'))
    store = Store(root); store.migrate()
    pid = str(uuid5(NAMESPACE_URL, 'lps/qa/phase463/frozen-telemetry'))
    brief = Brief.model_validate(value['brief'])
    with store.session.begin() as session:
        session.add(Project(id=pid, brief=brief.model_dump(mode='json')))
    outline = Outline.model_validate(value['outline'])
    profile = DesignProfile.model_validate(value['design_profile'])
    policy = TypographyPolicy.model_validate(value['typography_policy'])
    base = compose(pid, brief, outline, 'lmstudio', 'google/gemma-4-12b')
    deck = compose_base(base, outline, value['visual'], brief, 'lmstudio', 'google/gemma-4-12b', profile)
    specs = [ArtisticCompositionSpec.model_validate(s) for s in value['composition']]
    for i, slide in enumerate(deck.slides):
        slide.id = uuid5(NAMESPACE_URL, f'lps/qa/phase463/slide/{i}')
        identities = {e.id: uuid5(slide.id, str(j)) for j, e in enumerate(slide.elements)}
        for element in slide.elements:
            element.id = identities[element.id]
            if element.connector_from: element.connector_from = identities[element.connector_from]
            if element.connector_to: element.connector_to = identities[element.connector_to]
        source = attach_sources(annotate(slide, value['visual'][i]), value['visual'][i], outline.slides[i])
        deck.slides[i] = normalize_roles(assign_roles(source, specs[i], policy), specs[i])
    Registry(store, pid).bind(deck, policy)
    snapshot(deck, ArtDirectionProfile.model_validate(value['art_direction_profile']))
    deck.generation['art_slide_profiles'] = json.dumps({str(s.id): art for s, art in zip(deck.slides, value['art_slide_profiles'])})
    return store, deck, specs, profile, policy, FontStore(store).loader(pid)
