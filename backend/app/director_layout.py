"""Bounded local selection guided by the frozen deck scenario and selected prefix."""
import json
from app.visual_grammar import Compiler,allowed,resolve
from app.director_contracts import DeckVisualPlan

MEDIA={'media-left':'left','media-right':'right','media-bottom':'bottom','full-bleed-left':'left','full-bleed-right':'right','asymmetric-split':'right'}

def context(deck):
    if not deck.generation.get('deck_director_version'):return None
    value=dict(plan=json.loads(deck.generation['deck_visual_plan']),locks=json.loads(deck.generation.get('deck_director_locks','{}')))
    if deck.generation.get('visual_assets_version'):value.update(visual_assets_version='1.0',asset_plan_sha256=deck.generation.get('asset_plan_sha256'))
    return value

def prepare_spec(deck,slide,spec):
    from app.deck_director import local
    intent=local(deck,slide.id);s=spec.model_copy(deep=True)
    reasons=[]
    if intent.preferred_grammar!='auto':
        if intent.preferred_grammar in allowed(slide.semantic_kind) and (intent.preferred_grammar!='emphasized_alternative' or s.emphasis_quote):s.grammar.representation=intent.preferred_grammar
        else:reasons.append('global_grammar_incompatible_with_actual_semantic_groups')
    # Exact IDs were chosen by the actual global/local model, not assigned by a
    # keyword rule. Retain safe absence; no unsuitable icon is manufactured.
    if not s.grammar.icons and intent.icons and slide.semantic_kind in ('text','callout'):
        s.grammar.icons=list(intent.icons[:1]);s.grammar.icon_purpose='category'
    elif not s.grammar.icons and intent.icons and slide.semantic_kind in ('cards','comparison'):
        reasons.append('global_icon_concepts_need_local_ordered_group_binding')
    if intent.resource.kind=='semantic_icons' and s.grammar.icons:
        s.grammar.representation='icon_groups' if slide.semantic_kind=='cards' else 'icon_statement' if slide.semantic_kind in ('text','callout') else s.grammar.representation
    s.visual_emphasis=intent.attention_target
    # A model's generic title/default does not make a process or CTA a title-only
    # slide. Interpret existing semantic roles; never invent a numeric series or
    # a diagram when the actual scene has no corresponding source structure.
    role_attention={'key_question':'question','metric':'metric','warning':'warning','key_takeaway':'key_statement','call_to_action':'call_to_action','closing':'call_to_action'}
    if intent.narrative_role=='process' and slide.semantic_kind=='process':role_attention['process']='diagram'
    effective=role_attention.get(intent.narrative_role)
    if effective and intent.attention_target in ('title','balanced'):
        s.visual_emphasis=effective;reasons.append('semantic_role_interprets_generic_title_attention')
    s.content_density=intent.density
    return s,reasons

class DirectorCompiler(Compiler):
    def __init__(self,art,representation,deck,slide,intent):
        super().__init__(art,representation);self.intent=intent;self.deck=deck
        self.position=next(i for i,s in enumerate(deck.slides) if s.id==slide.id)
        self.history=deck.slides[max(0,self.position-2):self.position]
        self.lock=json.loads(deck.generation.get('deck_director_locks','{}')).get(str(self.position+1))

    def prepare(self,slide,spec,design,policy):
        representation=resolve(slide,spec,self.art)
        s,plan=Compiler(self.art,representation).prepare(slide,spec,design,policy)
        plan['director_representation']=representation
        plan['director_bound_process']=True
        # A cover is a semantic text role even when its spatial family is a
        # hero statement. Reuse measured role policy, not another font engine.
        if self.intent.narrative_role in ('cover','section_opener') and spec.visual_emphasis in ('title','balanced'):
            from app.typography_layout import preferred_size
            role='cover_title' if self.intent.narrative_role=='cover' else 'section_title'
            for e in s.elements:
                if e.kind=='text' and e.role=='title':
                    e.text_style=e.text_style.model_copy(update={'role':role,'dominant':True})
                    rule=policy.roles[role];e.font_size=preferred_size(e,policy);e.line_height=rule.line_height;e.weight=rule.preferred_weight
        if self.deck.generation.get('visual_assets_version'):
            from app.media_composition import prepare
            s,plan=prepare(s,plan,self.intent,self.deck)
            from app.alpha_geometry import fit_visible
            alpha={str(e.id):fit_visible(e,getattr(self,'image_loader',None)) for e in s.elements if e.kind=='image' and e.image_media}
            if alpha:plan['alpha_media_layout']=alpha
        return s,plan

    def adapt(self,slide,plan,probes,policy):
        result=Compiler(self.art,plan['director_representation']).adapt(slide,plan,probes,policy)
        if self.deck.generation.get('visual_assets_version'):
            from app.media_composition import adapt
            result=adapt(result,plan)
        return result

    def score(self,slide):
        return Compiler(self.art,resolve(slide,slide.composition,self.art)).score(slide)

    def candidates(self,slide,spec):
        media=any(e.kind=='image' for e in slide.elements);values=[]
        families=list(self.intent.preferred_compositions)
        if self.lock:families=[self.lock['family']]
        for family in families:
            if not media and family in MEDIA or media and family=='text-only':continue
            placement=MEDIA.get(family,self.intent.resource.placement if media else 'none')
            if media and placement=='none':placement='bottom'
            for grouping in ('preserve','rows') if slide.semantic_kind in ('cards','comparison') else ('preserve',):
                values.append(spec.model_copy(update=dict(layout_family=family,media_placement=placement,grouping=grouping,alignment='left')))
        # Keep robust wide/row alternatives in the SAME six slots, never an
        # independent Cartesian family x grammar x size search.
        defaults=super().candidates(slide,spec)
        wide=spec.model_copy(update=dict(layout_family='media-bottom' if media else 'text-only',media_placement='bottom' if media else 'none',grouping='rows',alignment='left'))
        # At most three planned choices leave room for wide fallback and the
        # local/art proposals. Locks are hard preferences and filter all choices.
        pool=values[:3]+[wide]+defaults
        if media and self.deck.generation.get('visual_assets_version') and (self.intent.resource.kind=='hero_image' or self.intent.narrative_role in ('cover','section_opener')):
            # One authored hero joins the SAME six slots, no extra search round.
            hero=spec.model_copy(update=dict(layout_family='full-bleed-right',media_placement='right',alignment='left'))
            pool=[hero,*pool]
        result=[];seen=set()
        for choice in pool:
            if self.lock and choice.layout_family!=self.lock['family']:continue
            if choice.layout_family=='cover' and self.position!=0 or choice.layout_family=='closing' and self.position!=len(self.deck.slides)-1:continue
            key=choice.model_dump_json()
            if key not in seen:seen.add(key);result.append(choice)
            if len(result)==6:break
        if slide.semantic_kind=='process' and result:
            alternative=(result[0] if self.lock else wide).model_copy(deep=True)
            alternative.grammar.representation='horizontal_timeline' if self.rep=='vertical_timeline' else 'vertical_timeline'
            if alternative not in result:
                if len(result)==6:result[-1]=alternative
                else:result.append(alternative)
        return result

    def rank(self,slide,gate,measured):
        spec=slide.composition;rows={r['id']:r for r in measured if not r['caption']};penalties=[]
        for e in slide.elements:
            if e.kind!='text' or e.role in ('eyebrow','footer'):continue
            row=rows[str(e.id)];lines=row.get('line_count',1)
            if len(e.text)>80 and e.width<340 and lines>=5:
                penalties.append(dict(kind='narrow_text_column',element_id=str(e.id),width=e.width,measured_lines=lines))
            if e.role=='title' and len(e.text)>85 and lines>=5:
                penalties.append(dict(kind='long_side_heading',element_id=str(e.id),width=e.width,measured_lines=lines))
        comparable=self.intent.visual_continuity=='comparable_series'
        last=self.history[-1] if self.history else None
        repeated=bool(last and last.composition and last.composition.layout_family==spec.layout_family)
        repeated_emphasis=bool(last and last.composition and last.composition.visual_emphasis==spec.visual_emphasis)
        repeated_media=bool(last and last.composition and any(e.kind=='image' for e in slide.elements) and last.composition.media_placement==spec.media_placement)
        repeated_density=bool(last and last.composition and last.composition.content_density==spec.content_density)
        def treatment(s):return any(e.shape_purpose in ('semantic_container','diagram_node') and e.container_style!='plain' for e in s.elements)
        repeated_treatment=bool(last and treatment(last)==treatment(slide))
        previous_intents=DeckVisualPlan.model_validate_json(self.deck.generation['deck_visual_plan']).slides[:self.position]
        repeated_grammar=bool(previous_intents and self.intent.preferred_grammar!='auto' and previous_intents[-1].preferred_grammar==self.rep)
        preference=int(spec.layout_family in self.intent.preferred_compositions)
        # A small adjacency term cannot outweigh hard validity or substantial
        # readability differences. Repetition in a comparable series is useful.
        repetitions=sum((repeated,repeated_media,repeated_density,repeated_treatment,repeated_grammar))
        rhythm=1 if comparable or self.intent.visual_continuity=='new_section' else max(.4,1-.12*repetitions)
        emphasis=1 if not repeated_emphasis or comparable else .7
        grammar_fit=int(self.intent.preferred_grammar=='auto' or self.intent.preferred_grammar==resolve(slide,spec,self.art))
        directive_score=100*(.45*preference+.15*grammar_fit+.25*rhythm+.15*emphasis)
        previous_score=gate['score']
        gate['score']=round(max(0,.88*previous_score+.12*directive_score-min(18,6*len(penalties))),3)
        gate['deck_director']=dict(preference_fit=preference,adjacent_family_repeat=repeated,
            adjacent_media_repeat=repeated_media,adjacent_density_repeat=repeated_density,
            adjacent_treatment_repeat=repeated_treatment,adjacent_grammar_intent_repeat=repeated_grammar,
            preferred_grammar_fit=grammar_fit,
            comparable_series=comparable,score=directive_score,measured_penalties=penalties,
            assessment='heuristic weighting of measured facts; whitespace alone is not penalized')
        if self.deck.generation.get('visual_assets_version'):
            from app.media_composition import rank
            rank(slide,gate,self.intent)

def decisions(intent,selected,report,preflight):
    deviations=[dict(reason=r) for r in preflight]
    family=selected.composition.layout_family
    if family not in intent.preferred_compositions:
        planned=[r for r in report['candidates'] if r['spec']['layout_family'] in intent.preferred_compositions]
        rejected=sorted({c for r in planned for c in r.get('critical',[])})
        deviations.append(dict(reason='preferred_geometry_invalid' if planned and not any(r['valid'] for r in planned) else 'higher_measured_readability_or_rhythm_score' if planned else 'preferred_family_incompatible_with_media_or_budget',
            requested=intent.preferred_compositions,selected=family,hard_violations=rejected))
    if intent.resource.kind=='data_visualization' and selected.semantic_kind!='callout':
        deviations.append(dict(reason='native_chart_series_unavailable_preserved_approved_numeric_text'))
    if intent.preferred_grammar!='auto' and report.get('grammar')!=intent.preferred_grammar:
        preferred=[r for r in report['candidates'] if r['spec'].get('grammar',{}).get('representation')==intent.preferred_grammar]
        deviations.append(dict(reason='preferred_grammar_invalid_or_lower_measured_score',requested=intent.preferred_grammar,
            selected=report.get('grammar'),hard_violations=sorted({v for r in preferred for v in r.get('critical',[])})))
    has_media=any(e.kind=='image' for e in selected.elements)
    if intent.resource.kind in ('hero_image','supporting_image') and not has_media:
        deviations.append(dict(reason='optional_raster_declined_by_semantic_planner_no_existing_media_removed'))
    if intent.resource.kind not in ('hero_image','supporting_image') and has_media:
        deviations.append(dict(reason='existing_or_required_media_preserved_over_soft_resource_preference'))
    if intent.icons and not any(e.kind=='icon' and e.icon_id in intent.icons for e in selected.elements):
        deviations.append(dict(reason='requested_semantic_icons_not_applicable_to_actual_native_structure'))
    return deviations
