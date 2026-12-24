"""Reusable Skia stage for English channel episodes."""
from math import sin, cos, pi
import pilot as A
from pilot import sk,rr,el,line,path,begin,end,txt,grad,glow,ink,ivory,white,gold,coral,aqua,coal,ease
import channel_scenes
import mirror_stage
import numpy as np

SCENES = channel_scenes.NEW | set(mirror_stage.SCENES) | {
    'compare','remote','camera','eye','spectrum','filter','diagram','lab','cursor','board',
    'aaron','jayant','timeline','custom'}
def remote(x,y,size,angle,lit,press):
    begin(x,y,size,angle)
    rr(-33,-28,66,68,20,'8990C1',7)
    rr(-25,-20,50,26,10,'403F64')
    rr(-9,-16,15,6,3,'A6ABD6')
    rr(-94,13,188,430,44,ink,5)
    rr(-92,4,184,425,44,'534E79',6)
    rr(-84,10,168,402,39,'373453')
    el(-42,61,30,30,ink)
    el(-42,55+5*press,28,28,coral if not press else 'AE494D')
    el(-42,55+5*press,12,12,'D94845',4,white)
    line(-42,36+5*press,-42,54+5*press,white,5)
    for k,c in enumerate([aqua,gold,'C399FF']):el(11+20*k,55,6,6,c)
    for i in range(3):
        for j in range(3):
            rr(-70+j*50,108+i*47,40,34,10,ink)
            txt(-50+j*50,123+i*47,str(i*3+j+1),22,ivory,0,1)
    el(0,323,63,63,ink)
    el(0,318,57,57,'565279')
    el(0,318,31,31,ink)
    txt(0,318,'OK',22,aqua,0,1)
    if lit:
        glow(0,-12,144*lit,'C455FF',.95)
        glow(0,-12,58*lit,'FC83FF',1)
        el(0,-12,24*lit,15*lit,white)
        for i in range(5):
            a=pi*(1.1+i*.2)
            line(37*cos(a),-12+37*sin(a),lit*85*cos(a),-12+lit*85*sin(a),white,4,lit)
    end()

def phone(x,y,z,t,lit):
    begin(x,y,z,2*sin(t*2))
    rr(-163,-298,326,596,50,'7665A0',9)
    rr(-156,-296,312,581,47,ink,5)
    rr(-145,-283,290,550,39,'26294E')
    rr(-51,-275,102,21,11,ink)
    for h in [-1,1]:
        for v in [-1,1]:
            line(119*h,174*v,94*h,174*v,ivory,4)
            line(119*h,174*v,119*h,149*v,ivory,4)
    remote(0,-68+7*sin(4*t),.56,-5,lit,1)
    el(0,215,29,29,ink,5,white)
    el(0,215,21,21,white)
    end()

def story(shot,now,u):
    scene = shot['scene']
    grad(0,0,720,1280,'16153B','342252')
    glow(332,555,505,'404CCE',.7)
    for i in range(28):
        x=35+(i*137)%659
        y=194+(i*79)%696+6*sin(now+i)
        el(x,y,2,2,'645B9F')
    txt(360,140,'TWO ENGINEERS   /   ONE LAB',23,aqua,0,1)
    txt(360,214,shot['label'],54,ivory,7,0,575)
    t=now-shot['start']
    pulse=.64+.36*cos(t*10-1.15)
    if scene=='custom':
        from custom_scenes import draw
        draw(shot,now,t,u)
    elif scene in ('aaron','jayant'):
        j=int(scene=='jayant')
        A.room(now)
        A.hero(355,525,1.15,j,now,.45*sin(now*2),shot.get('pose','smile'),5*sin(now))
        A.desk(847)
        txt(359,220,shot['label'] or ('Jayant' if j else 'Aaron'),58,ivory,9,0,577)
    elif scene=='timeline':
        nodes=shot['nodes']
        count=len(nodes)
        line(97,550,623,550,'655499',9)
        cursor=97+526*ease(u,.04,.93)
        line(97,550,cursor,550,aqua,9)
        for i,node in enumerate(nodes):
            x=127+466*i/(count-1)
            lit=x<=cursor
            el(x,550,24,24,gold if lit else coal,6,ivory)
            txt(x,450 if i%2==0 else 650,node,37,white if lit else 'A8A6CB',4,0,200)
        glow(cursor,550,64,gold,.74)
    elif scene in channel_scenes.NEW:
        channel_scenes.draw(shot,t,u,phone,remote)
    elif scene=='compare':
        remote(170,455+11*sin(t*3),.84,-6,0,1)
        phone(503,573,.9,t,0 if shot['label']=='TEST INCONCLUSIVE' else pulse)
        txt(181,858,'EYES',30,gold,4,1)
        txt(504,858,'CAMERA',30,aqua,4,1)
    elif scene=='remote':
        phone(525,506,.71,t,0)
        begin(0,0,1)
        k=ease(u,.34,.68)
        remote(205+36*k,370+148*k,1.14,-8+31*k,0,int(u>.81))
        if u>.68:
            A.hand(174,540+742*(1-ease(u,.68,.819)),1,21,-1,False)
        end()
    elif scene=='camera':
        phone(360,583,1+.09*ease(u,0,.5),t,pulse)
    elif scene=='eye':
        remote(353,393+8*cos(t*4),1.15,-3+3*sin(t*3),0,1)
        txt(510,385,'?',75,gold,7,2)
    elif scene=='spectrum':
        bands=['915EFF','5656FF','398EFF','42EADC','A8E970','FFE454','FF9F36','FF494A']
        for j,c in enumerate(bands):
            h=132*ease(u,.16+j*.04,.28+j*.04)
            rr(56+j*55,570-h,56,h+1,2,c)
        line(56,604,495,604,ivory,4)
        txt(275,657,'VISIBLE LIGHT',32,white,0,1)
        k=ease(u,.37,.64)
        glow(579,506,125,coral,k)
        for i in range(0,int(142*k),12):
            line(514+i,439,514+i,565,coral,5,.75)
        txt(584,656,'IR',39,coral,5)
        x=54+525*ease(u,.17,.69)
        path([(x-14,380),(x+14,380),(x,410)],gold)
        for i in range(590):
            y=lambda a: 781+28*sin(20*np.log(1+a/76)-7*t)
            line(60+i,y(i),61+i,y(i+1),aqua if i<435 else coral,4)
    elif scene=='filter':
        k=ease(u,.39,.59)
        if k:rr(320,350,60,421*k,19,'766AB9',6,white)
        rr(478,391,143,343,20,ink,6,aqua)
        for j in range(6):
            for i in range(2):rr(495+59*i,408+52*j,51,46,7,'464268' if k>.8 else 'E49FFF')
        for j in range(3):
            for i in range(8):
                x=38+(t*305+i*58)%440
                if x<298 or k<.8:line(x,472+90*j,x+23,472+90*j,coral,9)
        txt(346,826,'FILTER',26,ivory,0,1)
        txt(548,826,'SENSOR',26,aqua,0,1)
    elif scene=='diagram':
        nodes=shot['nodes']
        for i,node in enumerate(nodes):
            y=375+181*i
            k=ease(u,.55*i/len(nodes),.55*i/len(nodes)+.2)
            if i:line(360,y-135,360,y-47,aqua,7)
            begin(360,y,.01+.99*k)
            rr(-258,-55,516,110,24,coal,5,aqua if i%2 else gold)
            txt(0,0,node,47,white,0,0,472)
            end()
    else:
        if scene=='lab':
            A.hero(185,549,.86,0,now,.75,'smirk',-4)
            A.hero(530,549,.87,1,now,-.7,'smile',5)
            A.desk(824)
        elif scene=='cursor':A.cursor(350+185*sin(now*3),580+156*cos(now*2),2.2)
        else:A.board(360,566,1.65,5*sin(t),ease(u,.16,.85))

def render(data,now,scale=1.5):
    surface=sk.Surface(int(720*scale),int(1280*scale))
    A.C=surface.getCanvas()
    A.C.scale(scale,scale)
    shot=next(s for s in data['shots'] if now<s['end'])
    u=(now-shot['start'])/(shot['end']-shot['start'])
    A.C.save()
    cut=shot.get('punch')
    if cut and now-shot['start']>=cut[0]:
        at,z,x,y=cut
        A.C.translate(x,y)
        A.C.scale(z,z)
        A.C.translate(-x,-y)
    if shot['scene'] in mirror_stage.SCENES:
        mirror_stage.mirror(shot,now-shot['start'],u,remote)
    else:
        story(shot,now,u)
    A.C.restore()
    paint=A.p(ink)
    paint.setShader(sk.GradientShader.MakeLinear([(0,900),(0,1120)],[A.col(ink)&0xffffff,A.col(ink)]))
    A.C.drawRect(sk.Rect.MakeXYWH(0,900,720,380),paint)
    for a,b,s,accent in data['caps']:
        if a<=now<b:
            begin(348,997,.98+.02*ease(now,a,a+.08))
            phrases=[s]
            if len(s)>22 and ' ' in s:
                k=min([i for i,c in enumerate(s) if c==' '],key=lambda i:abs(len(s)/2-i))
                phrases=[s[:k],s[k+1:]]
            for i,phrase in enumerate(phrases):
                txt(0,(i-(len(phrases)-1)/2)*56,phrase,52,gold if accent else white,10,0,600)
            end()
            break
    txt(354,1110,'TwoEngineersOneLab',25,ivory,5)
    return surface.makeImageSnapshot()
