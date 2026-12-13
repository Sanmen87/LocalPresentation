"""Authored study. Coordinates are fractions of the owning canvas or media box."""
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ROOT = Path('test-results/art-research')
Unit = Annotated[float, Field(ge=0, le=1)]
Colour = Annotated[str, Field(pattern=r'^#[a-fA-F0-9]{6}$')]


class Contract(BaseModel):
    model_config = ConfigDict(frozen=True, extra='forbid')


class Box(Contract):
    x: Unit
    y: Unit
    w: Unit = Field(gt=0)
    h: Unit = Field(gt=0)

    @model_validator(mode='after')
    def bounds(self):
        if self.x+self.w > 1 or self.y+self.h > 1:
            raise ValueError('Outside canvas')
        return self


class Plate(Contract):
    frame: Box
    subject: str
    view: str
    focus: tuple[Unit, Unit]
    scale: Unit = Field(gt=0)
    medium: str
    transparent: bool = False
    scene_only: bool = False


class Page(Contract):
    intent: Literal['opener','evidence','loop','contrast','sequence','decision']
    text: Box
    plate: Plate | None = None

    @model_validator(mode='after')
    def reserve(self):
        if self.plate:
            a,b = self.text,self.plate.frame
            if min(a.x+a.w,b.x+b.w)>max(a.x,b.x) and min(a.y+a.h,b.y+b.h)>max(a.y,b.y):
                raise ValueError('Foreground crosses reserved copy')
        return self


class DeckArtDirection(Contract):
    version: Literal['field-notes.v1'] = 'field-notes.v1'
    concept: str = 'Scientific field journal. A single vermilion cable traces the path of research data.'
    paper: Colour = '#FAF5E9'
    ink: Colour = '#193853'
    accent: Colour = '#AE2436'
    wash: Colour = '#E5EBEA'
    fonts: tuple[str,str] = ('Trebuchet MS','Arial')
    layers: tuple[str,...] = ('paper','semantic graphics','plate','live type')
    pages: tuple[Page,...] = Field(min_length=1,max_length=100)

    def request(self,n,canvas):
        if not 1<=n<=len(self.pages):
            raise ValueError('Unknown page')
        page = self.pages[n-1]
        m = page.plate
        if not m:
            raise ValueError('No media intent')
        ratio = m.frame.w*canvas.width/(m.frame.h*canvas.height)
        # Match the planned crop on the 32-pixel provider grid.
        w,h = min(((i,j) for i in range(256,1537,32) for j in range(256,1537,32)
                   if 600000 <= i*j <= 800000),
                  key=lambda p: abs(p[0]/p[1]/ratio-1)+.05*abs(p[0]*p[1]/720000-1))
        side = 'left' if page.text.x<m.frame.x else 'right'
        ground = ('Isolated cutout, transparent background, real RGBA alpha channel, no ground or shadow.'
                  if m.transparent else 'Full bleed to all edges, no frame.')
        prompt = (f'{m.medium}. {m.subject}. {ground} {self.concept} {m.view}. '
                  f'Center of interest at {m.focus[0]:.0%} from left and {m.focus[1]:.0%} from top. '
                  f'Main subject fills {m.scale:.0%} of frame height. Keep the {side} edge quiet '
                  f'next to the adjacent column of type outside this picture. Orient the scene toward the {side}. '
                  f'Palette of deep Prussian blue {self.ink}, warm ivory {self.paper} and sparing crimson {self.accent}. '
                  'No typography, symbols, letters, labels, branding, numbers, UI or watermark.')
        if m.scene_only:
            # Retain geometry and colour but express adjacent copy purely as visible scenery.
            prompt = (f'{m.medium}. {m.subject}. {m.view}. Single uninterrupted mountain landscape from edge to edge. '
                      f'Main figures fill {m.scale:.0%} of picture height around {m.focus[0]:.0%} across, {m.focus[1]:.0%} down. '
                      f'Soft open sky and distant snow covered slopes along the {side} edge. '
                      f'Fine Prussian blue line work {self.ink} and ivory highlights {self.paper}. '
                      f'One continuous vivid crimson {self.accent} cable. Pure landscape and figures only.')
        return dict(prompt=prompt,width=w,height=h,seed=461300+n,provider_id='qwen-image21-turbo',
                    usage_mode='research',research_acknowledged=True)


def box(x,y,w,h):
    return Box(x=x,y=y,w=w,h=h)


def study(revised=False,scenery=False):
    engraving = 'Museum quality copperplate engraving, hand tinted fine crosshatching on warm ivory paper'
    wide = box(.055,.06,.89,.88)
    return DeckArtDirection(pages=(
        Page(intent='opener',text=box(.055,.10,.415,.8),plate=Plate(
            frame=box(.49,.04,.5,.92),focus=(.54,.51),scale=.87,medium=engraving,transparent=True,
            subject='One complete open compact red steel server cabinet with blue rack computers and a short coiled red data cable at its foot',
            view='Three quarter front view, entire cabinet visible with clear space on every side')),
        Page(intent='evidence',text=box(.465,.065,.485,.87),plate=Plate(
            frame=box(.04,.06,.38,.88),focus=(.53,.48),scale=.78,medium=engraving,
            subject=('Single stack of three fully CLOSED plain dark blue clothbound archival binders tightly wrapped in red cord with a small brass padlock, unmarked solid fabric covers, finely engraved blue stippling throughout, ivory margins'
                     if revised else 'Open blue archival lockbox with a brass clasp protecting a bundle of bound research notebooks tied with red cord'),
            view='Close overhead oblique view')),
        Page(intent='loop',text=wide),Page(intent='contrast',text=wide),
        Page(intent='evidence',text=box(.055,.09,.46,.82),plate=Plate(
            frame=box(.55,0,.45,1),focus=(.47,.42),scale=.8,medium='Candid documentary color photograph in soft daylight',
            subject='One adult woman scientist in a navy shirt connecting a compact local compute tower to a laptop beside paper notebooks on a laboratory desk',
            view='Medium shot from the side, natural proportions, all hands in the frame')),
        Page(intent='evidence',text=box(.50,.07,.45,.86),plate=Plate(
            frame=box(.03,.055,.425,.89),focus=(.5,.57),scale=.71,medium=engraving,
            subject='Two field geologists in muted olive jackets operating a portable rugged computer connected to a sensor by red cable far above the tree line, distant snowy mountains',
            view='Eye level, wide environmental portrait',scene_only=scenery)),
        Page(intent='sequence',text=wide),Page(intent='decision',text=wide)))
