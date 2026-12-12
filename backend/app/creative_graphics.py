"""Experimental numeric drawing operators. The model never supplies vertices."""
from math import cos, sin, tau
from typing import Literal, get_args
from app.schemas import Vector

Motif = Literal['none', 'signal', 'strata', 'fold', 'orbit', 'iris', 'weave',
                'eclipse', 'lattice', 'fan', 'vault', 'pulse', 'gauge']

TAGS = {
    'none': 'quiet editorial restraint',
    'signal': 'flow digital interference',
    'strata': 'layers architecture axonometric',
    'fold': 'transition faceted paper',
    'orbit': 'focus orbital technical',
    'iris': 'observation optical kinetic',
    'weave': 'integration interlaced modular',
    'eclipse': 'contrast geometric bauhaus',
    'lattice': 'structure architectural wireframe',
    'fan': 'expansion radial kinetic',
    'vault': 'space arched architectural',
    'pulse': 'rhythm digital waveform',
    'gauge': 'approved percentage quantitative',
}


def catalog():
    return {name: dict(tags=TAGS[name].split(), colors=['accent','surface','foreground','background'],
                       opacity=[.05,1], density=[3,6,9], scale='fit slot', orientation='mirror-x',
                       canvas=['landscape','portrait','square'], layers=['background'],
                       max_vertices=max(sum(len(c) for _,_,v in drawing(name,n,fraction=1)
                                           for c in v.contours) for n in (3,6,9)))
            for name in get_args(Motif)}


def arc(cx, cy, rx, ry, start=0, sweep=1, n=48):
    return [(cx+rx*cos(tau*(start+sweep*i/n)), cy+ry*sin(tau*(start+sweep*i/n)))
            for i in range(n+1)]


def drawing(motif, density=6, mirror=False, fraction=None):
    """List of editable ink layers. Each contour is in the unit square."""
    layers = []

    def ink(paths, token='accent', width=0, opacity=1):
        vertices = [[(round(1000*(1-x if mirror else x)), round(1000*y)) for x,y in path]
                    for path in paths]
        layers.append((token, width or 1, Vector(mode='line' if width else 'solid',
                                                 opacity=opacity, contours=vertices)))

    if not 3 <= density <= 9:
        raise ValueError('Density outside catalog')
    n = density
    if motif == 'none':
        return layers
    if motif == 'signal':
        for k in range(2):
            ink([[(i/48, .5+.27*sin(tau*(i/48+.1*k+j*.017))+(j/(n-1)-.5)*.4)
                  for i in range(49)] for j in range(n)], 'foreground' if k else 'accent', 6, .88)
    elif motif == 'strata':
        for j in range(3):
            y = .63-.29*j
            diamond = [(.04,y+.17),(.5,y),(.96,y+.17),(.5,y+.34)]
            ink([diamond], ('foreground','accent','surface')[j])
            ink([[(.04+.46*t,y+.17-.17*t),(.5+.46*t,y+.34-.17*t)] for t in
                 (i/n for i in range(n+1))], 'background' if j<2 else 'foreground', 4, .75)
    elif motif == 'fold':
        ink([[(.01,.26),(.35,.03),(.35,.73),(.01,.96)]])
        ink([[(.35,.03),(.66,.27),(.66,.97),(.35,.73)]], 'foreground')
        ink([[(.66,.27),(.99,.04),(.99,.74),(.66,.97)]], 'accent', opacity=.62)
    elif motif == 'orbit':
        ink([arc(.5,.5,.18,.18)])
        ink([arc(.5,.5,.48,.13+.35*j/(n-1), n=54) for j in range(n)], 'foreground', 4)
        ink([arc(.5,.02,.02,.02)])
    elif motif in ('iris','fan'):
        count = n*3
        def radial(angle, r):
            return .5+r*cos(tau*angle), .5+r*sin(tau*angle)
        for parity in (0,1):
            ink([[radial(i/count,.16), radial((i+.3)/count,.16),
                  radial((i+1.6)/count,.49 if motif=='iris' else .23+.26*i/count),
                  radial((i+1)/count,.49 if motif=='iris' else .23+.26*i/count)]
                 for i in range(parity,count,2)], 'accent' if not parity else 'foreground')
    elif motif == 'weave':
        for k in range(2):
            ink([[(i/48, .5+(.12+.33*j/n)*sin(tau*(i/48+.5*k))) for i in range(49)]
                 for j in range(n)], 'accent' if k else 'foreground', 10)
    elif motif == 'eclipse':
        ink([arc(.39,.39,.38,.38)], 'foreground')
        ink([arc(.61,.61,.38,.38)], 'accent', opacity=.86)
        ink([[(.1,.9-j*.04),(.9-j*.04,.1)] for j in range(n)], 'background', 5)
    elif motif == 'lattice':
        ink([[((1-t)*.03+t*.97, (1-t)*i/n+t*(1-i/n)) for t in (0,1)]
             for i in (j/3 for j in range(n*3+1))], 'foreground', 4)
        ink([[(i/n,.1),(1-i/n,.9)] for i in range(n+1)], 'accent', 7)
    elif motif == 'vault':
        ink([[ (.5-r,.98), *arc(.5,.5,r,r,.5,.5), (.5+r,.98) ]
             for r in (.49-.37*j/n for j in range(n))], 'foreground', 9)
        ink([arc(.5,.78,.10,.10)])
    elif motif == 'pulse':
        ink([[(t-r,.5-h),(t+r,.5-h),(t+r,.5+h),(t-r,.5+h)]
             for i in range(3*n) for t,r,h in [((i+.5)/(3*n),.12/n,.06+.41*sin(2*tau*i/(3*n))**2)]])
    elif motif == 'gauge':
        if fraction is None or not 0 <= fraction <= 1 or mirror:
            raise ValueError('Gauge requires an exact, clockwise percent')
        def sector(amount):
            return arc(.5,.5,.49,.49,-.25,amount,128)+arc(.5,.5,.32,.32,-.25+amount,-amount,128)
        ink([sector(1)],'surface')
        if fraction:
            ink([sector(fraction)])
    else:
        raise ValueError('Unknown primitive')
    return layers
