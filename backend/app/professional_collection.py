"""Original authored Professional collection. Nothing is installed at module import."""
from app.adaptive_contracts import Professional, Recipe, Art
from app.catalog import catalog_rows
from app.schemas import TemplateSpec, Theme, ThemeColors, ColorVariant, ThemeTokens, TypographyTokens, BackgroundStyle, BackgroundPattern
from app.template_packages import TemplatePackage, validate_package


def colors(line):
    bg, panel, ink, title, highlight, muted, reverse = line.split()
    return ThemeColors(**{k:'#'+v for k,v in zip(ThemeColors.model_fields,(bg,panel,ink,title,highlight,muted,reverse))})


# Each family has a distinct editorial system. Entries are in narrative role order.
ROLES = ('cover','section','statement','comparison','process','groups','metric','media','closing')


def family(source,key,name,concept,base,alternative,fonts,sizes,geometry,recipes,art,pattern=None,gauge='ring'):
    row = next(r for r in catalog_rows() if r['builtin_key']==source)
    fallback = TemplateSpec.model_validate(row['spec'])
    c = colors(base)
    display,title,body,hero = sizes
    spacing,radius,stroke,density = geometry
    type_tokens = TypographyTokens(heading_font=fonts[0],body_font=fonts[1],display=display,title=title,
                                   body=body,caption=17,heading_line_height=1.07,body_line_height=1.24)
    tokens = ThemeTokens(colors=c,typography=type_tokens,radius=radius,spacing=spacing)
    style = None
    if pattern:
        style = BackgroundStyle(pattern=BackgroundPattern(kind=pattern,color=c.accent,opacity=.055,spacing=36))
    theme = Theme(name='custom',background=c.background,surface=c.surface,foreground=c.foreground,
                  accent=c.accent,font=fonts[1],background_style=style)
    catalog = []
    for role,settings in zip(ROLES,recipes,strict=True):
        layouts,motifs,treatments,align,placement,share = (settings+' open left editorial 0.48').split()[:6] if len(settings.split())==2 else settings.split()
        catalog.append(Recipe(role=role,layouts=layouts.split('/'),motifs=motifs.split('/'),
                              treatments=treatments.split('/'),align=align,placement=placement,share=float(share)))
    contract = Professional(version='professional.v1',key=key,concept=concept,hero=hero,density=density,stroke=stroke,
                            opacity=.94,recipes=catalog,art=art,licence='original-native',gauge=gauge)
    spec = TemplateSpec(version='2.0',professional=contract,theme=theme,tokens=tokens,cover=fallback.cover,
                        content=fallback.content,closing=fallback.closing,
                        variants=[ColorVariant(id='inverse',name='Обратная полярность',colors=colors(alternative))])
    package = TemplatePackage(version='2.0',name=name,description=concept,category=row['category'],spec=spec)
    validate_package(package)
    return package


PAPER = 'FAF6EB EAE5D7 233847 11283B A12629 425667 FFFFFF'
NIGHT = '090F22 172343 E0ECFF F5F6FF 66F3D0 B1C6EC 081626'
BLUE = 'F4F7FC E1EAF8 193052 102743 124DAE 355370 FFFFFF'
WINE = '301E26 49333A F8EADB FFF9F2 F5C486 EDD3B3 301E26'
MILK = 'FFF8EE F5E6D3 39282C 482538 8A3B22 704845 FFFFFF'
POP = 'FFF7E1 FFE7AA 211D35 22173D A21A4D 5F365A FFFFFF'
VIOLET = '251753 39256D FFECDD FFF5DC FFE450 EBD5FF 251753'


def collection():
    return [
        family('research_evidence','field-notes','Исследование · Полевые записи',
               'Научный журнал. Модульная сетка, красная выноска, нумерованные свидетельства.',
               PAPER,NIGHT,('Georgia','Arial'),(62,50,27,1.14),(25,0,3,6),[
            'poster/axis strata/lattice','margin/poster lattice/none','poster/axis none/lattice',
            'columns/ledger none/strata rail/open left editorial .48','ledger/columns strata/none index/rail left editorial .48',
            'ledger/columns lattice/none rail/index left editorial .48','poster/margin gauge/none',
            'margin/poster none open left editorial .44','axis/poster signal/none'],
            Art(medium='technical copperplate engraving',lighting='diffuse daylight',temperature='warm',
                texture='fine blue hatching and a red registration mark',saturation='muted',angle='three-quarter elevation',
                environment='ivory paper',avoid='words, diagrams, ornate frames'), 'grid','strips'),
        family('neural_spectrum','phase','Нейро · Фазовый сдвиг',
               'Тёмная лаборатория. Волны, перекрывающиеся орбиты, светящийся центр и точная ось.',
               NIGHT,BLUE,('Trebuchet MS','Verdana'),(70,50,25,1.3),(26,26,6,9),[
            'band/axis signal/weave open center editorial .48','poster/band orbit/signal',
            'axis/band none/weave','satellites/columns orbit/none panel/open center editorial .48',
            'columns/steps pulse/none panel/ribbon center editorial .48','satellites/columns iris/none panel/open center editorial .48',
            'margin/poster gauge/none','poster/margin orbit/none open left layered .52',
            'margin/band iris/weave open right editorial .48'],
            Art(medium='isolated luminous precision object, optical glass',lighting='mint rim light',temperature='cool',
                texture='frosted translucent resin',saturation='vivid',angle='low angle',environment='midnight blue void',
                avoid='lettering, painted shadows, UI, floor',scale=.82)),
        family('strategy_route','north','Стратегия · Северный курс',
               'Стратегическая записка. Ступени решения, деловые полосы и открытые сравнения.',
               BLUE,NIGHT,('Arial','Tahoma'),(66,48,26,1.22),(35,3,5,3),[
            'axis/poster fold/none','band/poster fold/none','poster/band none/fold',
            'columns/ledger none rail/panel left editorial .48','steps/columns none/fold rail/index left editorial .48',
            'columns/ledger none panel/rail left editorial .48','poster/axis gauge/none',
            'poster/margin none open left edge .51','band/axis weave/none open center editorial .48'],
            Art(medium='documentary architecture photograph',lighting='clear morning light',texture='matte concrete and blue glass',
                angle='wide angle with receding lines',environment='clear pale sky',avoid='stock poses, words, callouts')),
        family('atelier_space','atelier','Ателье · Тихая роскошь',
               'Альбом мастерской. Арочные проёмы, широкие поля, винный фон и тёплый металл.',
               WINE,MILK,('Georgia','Trebuchet MS'),(64,46,24,1.04),(46,2,3,6),[
            'margin/poster vault/none open right editorial .48','poster/margin eclipse/none',
            'margin/poster none/vault open right editorial .48','columns/ledger none open/rail center editorial .48',
            'columns/ledger none/vault open/index left editorial .48','columns/ledger none open/rail left editorial .48',
            'margin/poster none/gauge open right editorial .48','margin/poster none open right framed .42',
            'poster/axis eclipse/none'],
            Art(medium='fine art still life photograph',lighting='soft window light',temperature='warm',saturation='muted',
                texture='brushed brass, linen and walnut',angle='eye level intimate crop',environment='warm plaster wall',
                avoid='labels, clutter, artificial glow',frame='matte',focus=.44)),
        family('brand_accent','press','Бренд · Печатный цех',
               'Студийный плакат. Крупные литеры, веерная графика, кадры внахлёст и цветные ленты.',
               POP,VIOLET,('Verdana','Arial'),(70,54,27,1.42),(23,34,8,6),[
            'poster/margin fan/iris','axis/poster pulse/fan','axis/poster none/fold',
            'columns/satellites eclipse/none panel/open center editorial .48','steps/columns fold/none ribbon/open left editorial .48',
            'gallery/columns eclipse/fan open/panel center editorial .48','poster/margin gauge/none',
            'margin/poster none open left transparent .56','band/axis pulse/none open center editorial .48'],
            Art(medium='isolated silkscreen paper cutout',lighting='flat studio light',saturation='vivid',temperature='warm',
                texture='bold rough print grain',angle='frontal graphic silhouette',environment='solid warm paper',
                avoid='text, watermark, extra props, floor'), 'dots','bar')
    ]
