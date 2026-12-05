"""Art rules reuse DesignProfile, reference snapshots and image prompt contracts."""
import hashlib,json
from app.art_contracts import ArtDirectionProfile
from app.design_system import profile_hash

PRESETS={
 'corporate':dict(mood='confident',composition_preferences=['bento','comparison','process'],geometry='rounded',card_usage='subtle',border_usage='hairline',process='connected_cards',comparison='paired_cards',statement='accent_panel',groups='subtle_panels',imagery_medium='photograph',imagery_lighting='studio'),
 'editorial':dict(mood='calm',composition_preferences=['editorial','hero-statement'],geometry='square',card_usage='none',border_usage='none',process='numbered_steps',comparison='open_columns',statement='editorial_quote',groups='plain_groups',whitespace='generous',typography_direction='editorial',imagery_medium='photograph',imagery_lighting='natural'),
 'technical':dict(mood='precise',composition_preferences=['process','text-only','comparison'],geometry='square',card_usage='none',border_usage='hairline',process='vertical_timeline',comparison='open_columns',statement='icon_statement',groups='icon_groups',imagery_medium='diagram',visual_density='compact'),
 'educational':dict(composition_preferences=['process','bento','hero-statement'],geometry='soft',process='numbered_steps',comparison='open_columns',statement='highlighted_phrase',groups='numbered_groups',imagery_medium='illustration'),
 'minimal':dict(composition_preferences=['text-only','hero-statement'],geometry='square',card_usage='none',border_usage='none',decoration_policy='none',iconography_style='none',whitespace='generous',process='horizontal_timeline',comparison='open_columns',statement='open_statement',groups='plain_groups'),
 'marketing':dict(mood='expressive',composition_preferences=['hero-statement','bento'],geometry='soft',card_usage='prominent',border_usage='accent',process='numbered_steps',comparison='paired_cards',statement='accent_panel',groups='bento_groups',typography_direction='expressive',imagery_medium='illustration',imagery_saturation='selective'),
}

def build(style,design,reference=None):
    p=ArtDirectionProfile(artistic_style=style,design_profile_sha256=profile_hash(design),**PRESETS[style])
    if reference and reference.enabled:
        if reference.art_direction:apply_observation(p,reference.art_direction,reference.art_apply_layout,reference.art_apply_imagery)
        if reference.art_direction and reference.art_apply_layout:p.visual_density={'airy':'airy','balanced':'balanced','dense':'compact'}[reference.density]
        p.source_hashes=list(dict.fromkeys(e.sha256 for e in reference.evidence))
    return p

def apply_observation(p,o,layout,imagery):
    if layout:
        p.card_usage=o.cards;p.border_usage=o.borders;p.whitespace=o.whitespace;p.iconography_style=o.icons;p.decoration_policy=o.decorations
        if o.process:p.process=o.process
        if o.comparison:p.comparison=o.comparison
        p.typography_direction=o.typography
        p.composition_preferences={'grid':['bento','comparison'],'asymmetric':['editorial'],'linear':['process'],'open':['text-only','hero-statement']}[o.composition]
        p.groups='plain_groups' if o.cards=='none' else 'subtle_panels'
        p.statement={'type':'open_statement','icon':'icon_statement','panel':'accent_panel'}[o.accents]
    if imagery:p.imagery_medium=o.imagery;p.image_composition=o.proportions

def at_slide(p,reference,position):
    p=p.model_copy(deep=True)
    if reference and reference.enabled:
        for item in reference.overrides:
            s=item.evidence.settings
            if item.observation.art_direction and s.kind=='negative' and s.use_layout and (s.scope=='project' or s.scope=='slides' and position in s.slides):
                o=item.observation.art_direction;p.avoid_grammars=list(dict.fromkeys([*p.avoid_grammars,*[v for v in (o.process,o.comparison) if v]]))[:16]
            if item.observation.art_direction and s.kind!='negative' and (s.scope=='project' or s.scope=='slides' and position in s.slides):
                apply_observation(p,item.observation.art_direction,s.use_layout,s.use_imagery)
    return p

def digest(p):return hashlib.sha256(p.model_dump_json().encode()).hexdigest()

def image_hint(p,placement='balanced',ratio='auto'):
    return (f'Art direction {p.version}: {p.imagery_medium}; {p.imagery_lighting} lighting; {p.imagery_saturation} saturation; '
            f'{p.image_consistency} visual treatment; {p.image_composition} composition; subject placement {placement}; aspect ratio {ratio}. '
            'Explain a concrete subject, demonstrate an example, establish relevant context or use a meaningful metaphor. '
            'Avoid generic technology decoration and do not invent facts. No text, logo, watermark or painted frame.')

def from_deck(deck):
    return ArtDirectionProfile.model_validate_json(deck.generation['art_direction_profile']) if deck.generation.get('art_direction_profile') else None

def for_slide(deck,slide_id):
    value=json.loads(deck.generation.get('art_slide_profiles','{}')).get(str(slide_id))
    return ArtDirectionProfile.model_validate(value) if value else from_deck(deck)

def snapshot(deck,profile):deck.generation.update(art_direction_version='1.0',art_direction_profile=profile.model_dump_json())
