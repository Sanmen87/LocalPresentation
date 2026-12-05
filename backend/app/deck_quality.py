"""Measured/recorded deck facts and explicitly labelled rhythm heuristics."""
from collections import Counter
from app.director_contracts import DeckVisualPlan

def report(deck,composition_reports):
    plan=DeckVisualPlan.model_validate_json(deck.generation['deck_visual_plan'])
    slides=[];repetitions=[];signals=[]
    for i,(slide,intent,r) in enumerate(zip(deck.slides,plan.slides,composition_reports)):
        panels=[e for e in slide.elements if e.shape_purpose in ('semantic_container','diagram_node')]
        icons=[e.icon_id for e in slide.elements if e.kind=='icon' and not e.icon_id.startswith('step-')]
        image_count=sum(e.kind=='image' for e in slide.elements)
        actual_resource='supporting_image' if image_count else 'native_diagram' if slide.semantic_kind=='process' else 'semantic_icons' if icons else 'typography_only'
        resource=intent.resource.model_dump(mode='json');resource['automatic_generation']=False
        row=dict(slide_position=i+1,narrative_role=intent.narrative_role,
            family=slide.composition.layout_family,grammar=r.get('grammar'),attention=slide.composition.visual_emphasis,
            media_placement=slide.composition.media_placement,images=image_count,actual_resource=actual_resource,
            resource=resource,icons=icons,density=intent.density,
            treatment='structured' if any(e.container_style!='plain' for e in panels) else 'open',
            continuity=intent.visual_continuity,deviations=r.get('deck_deviations',[]))
        slides.append(row)
        if i:
            previous=slides[i-1]
            same=[key for key in ('family','grammar','media_placement','attention','density','treatment') if row[key]==previous[key]]
            if bool(row['images'])==bool(previous['images']):same.append('text_visual_sequence')
            signals.append(dict(positions=[i,i+1],repeated_dimensions=same,topic_transition=intent.visual_continuity,
                assessment='intentional_consistency' if intent.visual_continuity=='comparable_series' else 'review_only_if_meaning_requires_change',kind='heuristic'))
        if i and all(row[k]==slides[i-1][k] for k in ('family','grammar','media_placement','attention','treatment')):
            repetitions.append(dict(positions=[i,i+1],meaningful_series=intent.visual_continuity=='comparable_series',
                assessment='intentional_consistency' if intent.visual_continuity=='comparable_series' else 'potential_monotony',kind='heuristic'))
    return dict(version='1.0',facts=dict(slide_count=len(slides),roles=dict(Counter(r['narrative_role'] for r in slides)),
        families=dict(Counter(r['family'] for r in slides)),grammar=dict(Counter(r['grammar'] for r in slides)),
        resource_intents=dict(Counter(r['resource']['kind'] for r in slides)),actual_resources=dict(Counter(r['actual_resource'] for r in slides)),semantic_icon_slides=sum(bool(r['icons']) for r in slides)),
        slides=slides,repetitions=repetitions,rhythm_signals=signals,
        potential_monotonous_sections=[r for r in repetitions if not r['meaningful_series']],
        placement_reviews=[dict(slide_position=i+1,assessment=c['deck_director']['measured_penalties'],kind='heuristic_on_measured_lines')
            for i,r in enumerate(composition_reports) for c in r['candidates'] if c.get('spec')==r.get('selected') and c.get('deck_director',{}).get('measured_penalties')],
        limitations=['Recorded choices and geometry are facts; monotony/readability weighting is heuristic.',
            'Free whitespace alone is not an error. No automatic vision repair or image generation.'])
