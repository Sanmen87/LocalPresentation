"""Trusted photo-frame renderer. Only typed numbers/colors select authored CSS."""
import math

SHADOWS={'none':'none','soft':'0 6px 18px rgba(0,0,0,0.16)','floating':'0 18px 38px rgba(0,0,0,0.22),0 3px 8px rgba(0,0,0,0.10)'}
FILTERS={'none':'none','soft':'drop-shadow(0 6px 9px rgba(0,0,0,0.16))','floating':'drop-shadow(0 18px 19px rgba(0,0,0,0.22)) drop-shadow(0 3px 4px rgba(0,0,0,0.10))'}


def px(value):return f'{value:g}px'
def css(values):return ';'.join(f'{key}:{value}' for key,value in values.items())+';'
def rgba(color,opacity):return f'rgba({int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},{opacity})'
def polygon(cut):return f'polygon({px(cut)} 0,100% 0,100% calc(100% - {px(cut)}),calc(100% - {px(cut)}) 100%,0 100%,0 {px(cut)})'


def effect_styles(element):
    inner={'width':'100%','height':'100%','overflow':'hidden','border-radius':'inherit'}
    result={'outer':'','inner':css(inner),'layers':[],'caption':'','caption_style':''}
    if element.kind not in ('image','shape'):return result
    effect=element.effects;outer={};layers=[]
    if effect or element.kind=='shape':outer['border-radius']=px(element.radius)
    if not effect:return {**result,'outer':css(outer) if outer else ''}
    frame=effect.frame;w,h=element.width,element.height
    pad=min(effect.frame_width,w*.12,h*.12);border=min(effect.border_width,w*.08,h*.08);offset=min(effect.offset,w*.2,h*.2)
    outer['box-shadow']=SHADOWS[effect.shadow]
    if effect.rotation:outer['transform']=f'rotate({effect.rotation:g}deg)'
    def layer(kind,style,back=False):
        layers.append({'kind':kind,'style':css({'position':'absolute','pointer-events':'none',**style}),'back':back})
    if frame in ('line','offset','circle','leaf'):outer['border']=f'{px(border)} solid {effect.border_color}'
    if frame in ('photo','polaroid','matte','gradient','tape','stack'):
        bottom=min(h*.26,pad*2.8) if frame=='polaroid' else pad
        if frame=='polaroid' and effect.caption:
            bottom=min(h*.4,max(bottom,pad+44.8));available=max(1,w-2*pad);area=max(1,bottom-pad*.4);font=14
            while font>8 and math.ceil(len(effect.caption)*font/available)*font*1.15>area:font-=1
            caption={'position':'absolute','left':px(pad),'right':px(pad),'top':px(h-bottom),'height':px(area),'display':'flex','align-items':'center','justify-content':'center','text-align':'center','font-size':px(font),'line-height':'1.15','color':effect.caption_color,'white-space':'normal','overflow':'hidden','overflow-wrap':'anywhere','pointer-events':'none','z-index':'3'}
            result.update(caption=effect.caption,caption_style=css(caption))
        outer.update(padding=f'{px(pad)} {px(pad)} {px(bottom)}',background=effect.frame_color)
    if frame=='matte':
        outer['border']=f'{px(border)} solid {effect.border_color}';inner['border']=f'1px solid {rgba(effect.border_color,.35)}'
    elif frame=='offset':
        hard=f'{px(offset)} {px(offset)} 0 {effect.frame_color}'
        outer['box-shadow']=hard if effect.shadow=='none' else SHADOWS[effect.shadow]+','+hard
    elif frame=='gradient':
        outer['background']=f'linear-gradient({effect.gradient_angle}deg,{effect.border_color},{effect.secondary_color})';inner['border-radius']=px(max(0,element.radius-pad))
    elif frame=='inset':
        layer('inset',{'inset':px(offset),'border':f'{px(border)} solid {rgba(effect.border_color,.8)}','border-radius':px(max(0,element.radius-offset)),'z-index':'2'})
    elif frame=='circle':
        outer.update(padding=px(pad),background=effect.frame_color);outer['border-radius']=inner['border-radius']='50%'
    elif frame=='browser':
        header=min(28,h*.18);dot=min(8,header*.3,w/14)
        outer.update(padding=f'{px(header)} 0 0',background=effect.frame_color,border=f'{px(border)} solid {effect.border_color}')
        inner['border-radius']=f'0 0 {px(max(0,element.radius-border))} {px(max(0,element.radius-border))}'
        for i,color in enumerate(('#FF5F56','#FFBD2E','#27C93F')):
            layer('browser-dot',{'top':px((header-dot)/2),'left':px(min(14,w*.08)+i*dot*1.75),'width':px(dot),'height':px(dot),'border-radius':'50%','background':color,'z-index':'2'})
    elif frame=='corners':
        size=min(effect.offset,w*.28,h*.28);thickness=min(border,size*.3)
        directions=['right','bottom','left','bottom','right','top','left','top'];positions=['0 0','0 0','100% 0','100% 0','0 100%','0 100%','100% 100%','100% 100%']
        outer.update(padding=px(pad),**{'background-image':','.join(f'linear-gradient(to {d},{effect.border_color} {px(thickness)},transparent {px(thickness)})' for d in directions),'background-position':','.join(positions),'background-repeat':'no-repeat','background-size':f'{px(size)} {px(size)}'})
    elif frame=='cut':
        outer.update(padding=px(pad),**{'box-shadow':'none','filter':FILTERS[effect.shadow]})
        layer('cut-surface',{'inset':'0','background':effect.border_color,'clip-path':polygon(offset),'z-index':'0'},True)
        inner.update(position='relative',**{'z-index':'1','clip-path':polygon(max(0,offset-pad*.5)),'border-radius':'0'})
    elif frame=='tape':
        outer['overflow']='visible';width=min(90,w*.45);height=min(24,h*.15)
        layer('tape',{'top':px(-min(offset,height*.5)),'left':px((w-width)/2),'width':px(width),'height':px(height),'transform':'rotate(-3deg)','background':rgba(effect.secondary_color,.75),'box-shadow':'0 1px 3px rgba(0,0,0,0.1)','z-index':'2'})
    elif frame=='leaf':
        outer['border-radius']=f'{px(element.radius)} 0 {px(element.radius)} 0';inner['border-radius']=f'{px(max(0,element.radius-border))} 0 {px(max(0,element.radius-border))} 0'
    elif frame=='stack':
        outer.update(overflow='visible',isolation='isolate',background='transparent',padding=px(pad+border))
        for angle,z in ((-4,-2),(3,-1)):
            layer('stack-back',{'inset':'0','background':effect.frame_color,'border':f'{px(border)} solid {effect.border_color}','border-radius':px(element.radius),'transform':f'rotate({angle}deg)','z-index':str(z)},True)
        layer('stack-front',{'inset':'0','background':effect.frame_color,'border':f'{px(border)} solid {effect.border_color}','border-radius':px(element.radius),'z-index':'0'},True)
        inner.update(position='relative',**{'z-index':'1'})
    return {**result,'outer':css(outer),'inner':css(inner),'layers':layers}
