from uuid import UUID, uuid5

from app.schemas import Brief, DesignPlan, Element, Outline, Presentation, Slide, Theme

THEMES = {
    "editorial": Theme(),
    "midnight": Theme(name="midnight", background="#14212B", foreground="#EDF3F5", accent="#84D3C0", surface="#243743"),
    "botanical": Theme(name="botanical", background="#F1F4EC", foreground="#233D30", accent="#597B45", surface="#DFE8D4", font="Georgia"),
}


def compose(project_id: str, brief: Brief, outline: Outline, provider: str, model: str, design: DesignPlan | None = None) -> Presentation:
    if brief.canvas:
        from app.page_seed import seed
        return seed(project_id,brief,outline,provider,model)
    if brief.style == "custom":
        if design is None:
            raise ValueError("Custom design must be generated before composition")
        return compose_design(project_id, brief, outline, provider, model, design)
    if brief.include_images:
        theme = THEMES[brief.style]
        layout = {"title": {"x": 72, "y": 90, "width": 1100, "height": 160, "font_size": 48, "weight": 700, "color": theme.foreground},
                  "body": {"x": 72, "y": 290, "width": 650, "height": 310, "font_size": 26, "color": theme.foreground},
                  "image": {"x": 800, "y": 290, "width": 400, "height": 310}, "decorations": []}
        plan = DesignPlan.model_validate({"name": brief.style, "palette": theme.model_dump(exclude={"name", "font_asset_id"}), "cover": layout, "content": layout, "closing": layout})
        return compose_design(project_id, brief, outline, provider, model, plan)
    theme = THEMES[brief.style].model_copy(deep=True)
    namespace = UUID(project_id)
    slides = []
    for index, item in enumerate(outline.slides):
        sid = uuid5(namespace, f"slide-{index}")
        elements = []

        def text(key, role, content, x, y, width, height, size=28, color=None, weight=400):
            elements.append(Element(id=uuid5(sid, key), kind="text", role=role, text=content, x=x, y=y, width=width, height=height,
                                    font_size=size, color=color or theme.foreground, weight=weight))

        def shape(key, x, y, width, height, fill, radius=0):
            elements.append(Element(id=uuid5(sid, key), kind="shape", role="decoration", x=x, y=y, width=width, height=height, fill=fill, radius=radius, z_index=0))

        is_hero = index == 0
        is_last = index == len(outline.slides) - 1
        layout = "hero" if is_hero else "closing" if is_last else "cards" if index % 2 else "split"
        label = "ОБЗОР" if brief.language == "ru" else "OVERVIEW"
        if provider == "mock":
            label += " · MOCK"
        text("eyebrow", "eyebrow", label, 72, 48, 1100, 30, 18, theme.accent, 700)
        if is_hero or is_last:
            shape("accent", 1060, 148, 148, 340, theme.accent, 70)
            shape("accent-small", 990, 470, 66, 66, theme.surface, 33)
            text("title", "title", item.title, 72, 156, 900, 216, 58, weight=700)
            text("body", "body", "\n".join(item.bullets), 76, 410, 850, 216, 26)
        elif layout == "cards":
            text("title", "title", item.title, 72, 108, 1128, 160, 46, weight=700)
            count = len(item.bullets)
            width = (1136 - 24 * (count - 1)) / count
            for n, bullet in enumerate(item.bullets):
                x = 72 + n * (width + 24)
                shape(f"card-{n}", x, 304, width, 296, theme.surface, 20)
                text(f"bullet-{n}", "body", bullet, x + 24, 334, width - 48, 240, 24)
        else:
            text("title", "title", item.title, 72, 108, 1128, 150, 46, weight=700)
            shape("stripe", 72, 286, 8, 304, theme.accent, 4)
            for n, bullet in enumerate(item.bullets):
                text(f"bullet-{n}", "body", bullet, 112, 280 + n * 112, 1080, 102, 27)
        text("footer", "footer", brief.name, 72, 652, 1000, 28, 16, theme.accent)
        text("page", "footer", f"{index + 1:02d} / {len(outline.slides):02d}", 1100, 652, 110, 28, 16, theme.accent)
        slides.append(Slide(id=sid, title=item.title, layout=layout, elements=elements, notes=item.notes))
    return Presentation(project_id=namespace, title=brief.name, language=brief.language, theme=theme, slides=slides,
                        generation={"provider": provider, "model": model or "deterministic-template", "prompt_version": "architect.v1"})


def compose_design(project_id, brief, outline, provider, model, design):
    namespace = UUID(project_id)
    theme = Theme(name=brief.style, **design.palette.model_dump())
    slides = []
    for index, item in enumerate(outline.slides):
        sid = uuid5(namespace, f"slide-{index}")
        layout = design.cover if index == 0 else design.closing if index == len(outline.slides) - 1 else design.content
        elements = []
        # A model may list its full-canvas background last. Render larger
        # background shapes first so they cannot hide smaller accent shapes.
        for n, decoration in enumerate(sorted(layout.decorations, key=lambda box: box.width * box.height, reverse=True)):
            elements.append(Element(id=uuid5(sid, f"decoration-{n}"), kind="shape", role="decoration", z_index=0, **decoration.model_dump()))
        for key, frame, text in (("title", layout.title, item.title), ("body", layout.body, "\n".join(item.bullets))):
            elements.append(Element(id=uuid5(sid, key), kind="text", role=key, text=text, **frame.model_dump()))
        if brief.include_images:
            if layout.image is None or not item.image_prompt.strip():
                raise ValueError("Image-enabled slides require a frame and a generation prompt")
            elements.append(Element(id=uuid5(sid, "image"), kind="image", image_prompt=item.image_prompt, alt=item.title,
                                    fill=theme.surface, **layout.image.model_dump()))
        if provider == "mock":
            elements.append(Element(id=uuid5(sid, "mock"), kind="text", role="eyebrow", text="MOCK", x=20, y=12, width=160, height=28, font_size=16, color=theme.accent))
        slides.append(Slide(id=sid, title=item.title, layout="custom" if brief.style == "custom" else "split", elements=elements, notes=item.notes))
    return Presentation(project_id=namespace, title=brief.name, language=brief.language, theme=theme, slides=slides,
        generation={"provider": provider, "model": model or "deterministic-template", "prompt_version": "architect.v2+design.v1",
                    "design_name": design.name, "design_prompt": brief.design_prompt if brief.style == "custom" else ""})
