"""Passive deck-wide intentions. No content, styling overrides or executable markup."""
from typing import Literal
from pydantic import Field, model_validator
from app.art_contracts import ArtData, Grammar, IconId

Family = Literal['text-only','media-left','media-right','media-bottom','full-bleed-left','full-bleed-right','asymmetric-split','hero-statement','comparison','bento','process','editorial','cover','closing']
NarrativeRole = Literal['cover','section_opener','narrative_introduction','problem','key_question','explanation','comparison','process','example','evidence','metric','warning','key_takeaway','summary','exercise','call_to_action','closing']
Attention = Literal['title','content','media','balanced','key_statement','question','metric','quote','warning','diagram','call_to_action']
VisualIntent = Literal['hero_image','supporting_image','semantic_icons','native_diagram','data_visualization','typography_only','none']

class DirectorLock(ArtData):
    family: Family

class VisualResource(ArtData):
    version: Literal['1.0']='1.0'
    kind: VisualIntent='typography_only'
    priority: Literal['low','medium','high']='low'
    placement: Literal['none','left','right','bottom','background']='none'
    aspect_ratio: Literal['auto','16:9','4:3','1:1','3:4']='auto'
    purpose: str=Field(default='',max_length=240)
    data_quotes: list[str]=Field(default_factory=list,max_length=3)

class SlideVisualIntent(ArtData):
    slide_position: int=Field(ge=1,le=100)
    narrative_role: NarrativeRole='explanation'
    attention_target: Attention='balanced'
    preferred_compositions: list[Family]=Field(min_length=1,max_length=3)
    preferred_grammar: Grammar='auto'
    density: Literal['airy','regular','compact']='regular'
    visual_continuity: Literal['new_section','continue_previous_topic','comparable_series','resolve']='continue_previous_topic'
    design_reason: str=Field(min_length=1,max_length=300)
    resource: VisualResource=Field(default_factory=VisualResource)
    icons: list[IconId]=Field(default_factory=list,max_length=5)

class VisualSection(ArtData):
    start: int=Field(ge=1,le=100)
    end: int=Field(ge=1,le=100)
    role: Literal['introduce','develop','contrast','resolve']='develop'
    reason: str=Field(min_length=1,max_length=180)

class DeckVisualStrategy(ArtData):
    version: Literal['1.0']='1.0'
    storytelling_strategy: str=Field(min_length=1,max_length=400)
    rhythm: Literal['progressive','sectioned','consistent_series','contrast_then_resolve']='progressive'
    diversity_rule: Literal['meaning_first','comparable_series']='meaning_first'
    consistency_requirements: str=Field(min_length=1,max_length=240)
    media_strategy: str=Field(min_length=1,max_length=240)
    sections: list[VisualSection]=Field(min_length=1,max_length=20)

class IntentBatch(ArtData):
    slides: list[SlideVisualIntent]=Field(min_length=1,max_length=100)

class DeckVisualPlan(DeckVisualStrategy):
    slides: list[SlideVisualIntent]=Field(min_length=1,max_length=100)

    @model_validator(mode='after')
    def unique_ordered_coverage(self):
        positions=[s.slide_position for s in self.slides]
        if positions!=list(range(1,len(self.slides)+1)):
            raise ValueError('Visual intentions must cover every approved slide exactly once, in order')
        if [(s.start,s.end) for s in self.sections] != sorted((s.start,s.end) for s in self.sections):
            raise ValueError('Sections must be ordered')
        covered=[i for s in self.sections for i in range(s.start,s.end+1)]
        if covered!=positions:raise ValueError('Sections must partition all approved slide positions exactly once')
        return self
