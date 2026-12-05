"""Version 3 semantic design: media intent is independent of semantic structure."""
import asyncio,json
from app.schemas import Element,Slide
from app.visual import VisualScene,VisualSceneV3,check_scene,scene_messages,compose_scenes
from app.design_system import DesignProfile,profile_guidance,policy_at,contextual_prompt


async def plan(provider,outline,brief,previous,checkpoint,context,output,timeout,profile,art_context=None,deck_context=None,protected_media=None):
    scenes=[VisualSceneV3.model_validate(s) for s in previous]
    if len(scenes)>len(outline.slides):raise ValueError('Invalid visual checkpoint')
    for i,slide in enumerate(outline.slides):
        policy=policy_at(brief,i+1)
        intent=deck_context['slides'][i] if deck_context else None
        if intent and policy=='auto' and intent['resource']['kind'] not in ('hero_image','supporting_image'):policy='off'
        existing_media=(protected_media or {}).get(str(i+1),[])
        if existing_media:policy='required'
        def validate(scene):
            if scene.kind in ('cards','comparison'):
                assigned=[v for n in scene.nodes for v in n.bullet_indices]+scene.shared_bullet_indices
                missing=sorted(set(range(len(slide.bullets)))-set(assigned))
                if missing:
                    scene.shared_bullet_indices.extend(missing);scene.coverage_repaired=True
            check_scene(scene,slide,policy!='off')
            if policy=='required' and not scene.illustration:raise ValueError('This slide requires an image block; retain its semantic kind and set illustration=true with a prompt')
        if i<len(scenes):validate(scenes[i]);continue
        messages=scene_messages(slide,i+1,len(outline.slides),[{'kind':s.kind,'illustration':s.illustration} for s in scenes[-3:]],brief,photo_frames=True)
        messages[0]['content']=messages[0]['content'].replace('No image is the default: illustration=false, image_prompt="". ','').replace('An optional illustration is allowed only for a text scene when it adds information, allow_images=true, with a specific prompt. ','An image may accompany ANY kind: text, cards, comparison, process or callout. Select media independently of the semantic structure. ')
        messages[0]['content']+=' Read image_policy: required means include an image; off means no image; auto means actively consider an informative photo, screenshot, illustration or concrete example. A relevant workspace/equipment photo or person doing the described task can anchor abstract text in a concrete example; it need not introduce a new factual claim. Consider such an anchor when several previous slides have no media, without forcing unrelated pictures. Do not reject an informative image merely because cards/process/comparison is chosen. Use media_kind photo/illustration/screenshot for images, otherwise none. For cards/comparison, a common example or qualification can use shared_bullet_indices, rendered below the groups; every approved bullet must appear exactly once in nodes or this shared list. For process/text/callout leave shared_bullet_indices empty. Follow design_context; put its palette/lighting into the image prompt, while preserving natural object colors. Do not paint labels, borders or captions into generated pixels.'
        payload=json.loads(messages[1]['content']);payload.update(design_context=profile_guidance(profile),image_policy=policy,allow_images=policy!='off')
        if existing_media:
            payload['protected_media_count']=len(existing_media)
            messages[0]['content']+=' Existing protected media is already available and must remain. Set illustration=true to reserve space; do not replace its pixels, frames or canonical prompt. Image policy off forbids NEW illustrations, not retaining existing media.'
        if intent:
            payload.update(deck_visual_intent=intent,deck_strategy={k:deck_context[k] for k in ('storytelling_strategy','rhythm','consistency_requirements','media_strategy')})
            messages[0]['content']+=' Follow the deck narrative role and visual resource intent. Do not invent groups merely to decorate text. Native diagram needs actual steps/relationships; a title/metric/question may use text or callout. Preserve every approved bullet verbatim, not as rewritten labels. Respect effective image_policy, including off selected by the global plan for fresh optional images.'
        if art_context:
            payload['art_direction']=art_context[i]
            messages[0]['content']+=' Follow the supplied artistic image medium, lighting and treatment without changing its authoritative palette/fonts. Cite process node bullet_indices only for genuinely associated explanations. Never pair nodes and paragraphs merely because their counts match. An unassigned explanation remains shared.'
        messages[1]['content']=json.dumps(payload,ensure_ascii=False)
        wire=VisualSceneV3.model_json_schema();wire['properties'].pop('coverage_repaired');wire['required']=list(wire['properties'])
        if deck_context and len(slide.bullets)==1:
            # Existing check_scene requires every card/side to own a unique,
            # nonempty approved bullet. Mirror that feasibility on the wire;
            # process semantics still need evidence, never count-based pairing.
            wire['properties']['kind']['enum']=['text','process','callout']
        node=wire['$defs']['VisualNode'];node['required']=list(node['properties']);node['properties']['bullet_indices']['items']['enum']=list(range(len(slide.bullets)))
        if policy=='off':wire['properties']['illustration']={'const':False,'type':'boolean'}
        if policy=='required':wire['properties']['illustration']={'const':True,'type':'boolean'}
        from app.materials import input_tokens,estimate_tokens
        if input_tokens(messages)+min(output,context-1024)+estimate_tokens(json.dumps(wire))>context:raise ValueError('Visual design context exceeds the selected model window')
        async with asyncio.timeout(timeout):result=await provider.planning('visual',messages,VisualSceneV3,validate,json_schema=wire)
        scene=VisualSceneV3.model_validate(result);validate(scene);scenes.append(scene);checkpoint([s.model_dump(mode='json') for s in scenes])
    return [s.model_dump(mode='json') for s in scenes]


def compose_base(deck,outline,scenes,brief,provider,model,profile):
    raw=[];local_outline=outline.model_copy(deep=True)
    for i,s in enumerate(scenes):
        scene=VisualSceneV3.model_validate(s)
        value=scene.model_dump(exclude={'media_kind','shared_bullet_indices','coverage_repaired'});value.update(illustration=False,image_frame='none',image_caption='')
        if scene.kind in ('cards','comparison') and scene.shared_bullet_indices:
            kept=[j for j in range(len(outline.slides[i].bullets)) if j not in scene.shared_bullet_indices];mapping={old:new for new,old in enumerate(kept)}
            local_outline.slides[i].bullets=[outline.slides[i].bullets[j] for j in kept]
            for node in value['nodes']:node['bullet_indices']=[mapping[j] for j in node['bullet_indices']]
        raw.append(value)
    deck=compose_scenes(deck,local_outline,raw,brief,provider,model,photo_frames=True)
    t=profile.typography
    for index,(slide,raw_scene) in enumerate(zip(deck.slides,scenes)):
        if raw_scene.get('shared_bullet_indices') and raw_scene['kind'] in ('cards','comparison'):
            for e in slide.elements:
                if e.kind=='shape' and e.height==352:e.height=304
                if e.kind=='text' and e.y==368:e.height=184
            slide.elements.append(Element(kind='text',role='body',x=64,y=580,width=1152,height=72,font_size=t.body,color=profile.colors.foreground,text='\n'.join(outline.slides[index].bullets[j] for j in raw_scene['shared_bullet_indices'])))
        for e in slide.elements:
            if e.kind=='shape':e.radius=profile.radius if e.radius>4 else e.radius
            if e.kind!='text':continue
            title=e.role=='title';caption=e.role in ('footer','eyebrow');sub=e.weight>=600 and not title
            e.font_size=round((t.title if title else t.caption if caption else min(t.title-2,t.body+5) if sub else t.body)*profile.scale)
            e.line_height=t.heading_line_height if title or sub else t.body_line_height
            e.weight=t.heading_weight if title or sub else t.body_weight
            e.color=profile.colors.heading if title else profile.colors.muted if caption else profile.colors.accent if sub else profile.colors.foreground
            if not e.font_asset_id:e.font_family=t.heading_font if title else t.body_font
        scene=VisualSceneV3.model_validate(raw_scene)
        if scene.illustration:
            from app.photo_frames import style_element
            canonical=scene.image_prompt if brief.art_direction_engine=='v1' else contextual_prompt(scene.image_prompt,profile)[:2000]
            image=Element(kind='image',x=800,y=240,width=416,height=368,alt=slide.title,image_prompt=canonical)
            slide.elements.append(style_element(image,scene.image_frame,scene.image_caption,accent=profile.colors.accent))
    deck.generation.update(visual_version='3',design_profile=profile.model_dump_json())
    return deck


def compose_slide(deck,slide,profile,font_loader=None):
    if not any(e.kind=='image' for e in slide.elements):return slide
    from app.slide_layouts import reflow
    from app.renderers.engine import inspect_layout
    for layout in ('media_right','media_bottom'):
        candidate=reflow(deck,slide,layout,profile,font_loader)
        report=inspect_layout(deck.model_copy(update={'slides':[candidate]}),font_loader=font_loader)
        if not report:return candidate
    raise ValueError('Text and image cannot fit at readable sizes; choose fewer images or a text-only policy for this slide')
