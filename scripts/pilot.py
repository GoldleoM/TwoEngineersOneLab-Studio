"""TwoEngineersOneLab. Draw in a 720x1280 stage with a 1080p master."""
import sys, os
from pathlib import Path
from functools import lru_cache
from math import sin,cos,pi
import skia as sk
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'assets'/'hosts'))
ink='191429'; coal='262143'; ivory='FFF5D9'; white='FFFFFF'; gold='FFCF4D'; aqua='53F5DA'; coral='FF695A'
def col(h):return int(h,16)|0xff000000
def p(h,w=0,a=1):
    b=sk.Paint(AntiAlias=True,Color=col(h)); b.setAlphaf(max(0,min(a,1)))
    if w:
        b.setStyle(sk.Paint.kStroke_Style);b.setStrokeCap(sk.Paint.kRound_Cap);b.setStrokeJoin(sk.Paint.kRound_Join);b.setStrokeWidth(w)
    return b
def rr(x,y,w,h,r,c,b=0,o=ink):
    a=sk.Rect.MakeXYWH(x,y,w,h)
    C.drawRoundRect(a,r,r,p(c))
    if b:C.drawRoundRect(a,r,r,p(o,b))
def el(x,y,w,h,c,b=0,o=ink):
    a=sk.Rect.MakeLTRB(x-w,y-h,x+w,y+h)
    C.drawOval(a,p(c))
    if b:C.drawOval(a,p(o,b))
def line(x,y,u,v,c=ink,w=5,a=1):C.drawLine(x,y,u,v,p(c,w,a))
def path(seq,fill=None,w=0,o=ink):
    z=sk.Path();z.moveTo(*seq[0])
    for a in seq[1:]:
        if len(a)==2:z.lineTo(*a)
        if len(a)==4:z.quadTo(*a)
        if len(a)==6:z.cubicTo(*a)
    if fill:z.close();C.drawPath(z,p(fill))
    if w:C.drawPath(z,p(o,w))
def begin(x=0,y=0,s=1,r=0,flip=1):
    C.save();C.translate(x,y);C.rotate(r);C.scale(s*flip,s)
def end():C.restore()
@lru_cache(None)
def font(sz,kind):
    windows=Path(os.environ.get('WINDIR','/nonexistent'))/'Fonts'
    path=windows/(['seguibl','consolab','seguibli'][kind]+'.ttf')
    face=sk.Typeface.MakeFromFile(str(path)) if path.is_file() else None
    if face is None:
        style=sk.FontStyle.BoldItalic() if kind==2 else sk.FontStyle.Bold()
        face=sk.Typeface.MakeFromName('monospace' if kind==1 else 'sans-serif',style)
    return sk.Font(face,sz)
def txt(x,y,s,size,color=ivory,b=0,kind=0,limit=640):
    f=font(size,kind);width=f.measureText(s)
    if width>limit:f=font(int(size*limit/width),kind);width=f.measureText(s)
    if b:C.drawString(s,x-width/2,y+f.getSize()*.34,f,p(ink,b))
    C.drawString(s,x-width/2,y+f.getSize()*.34,f,p(color))
def glow(x,y,r,c,v=.5):
    q=p(c);q.setShader(sk.GradientShader.MakeRadial((x,y),r,[col(c),col(c)&0xffffff],None));q.setAlphaf(v);C.drawCircle(x,y,r,q)
def grad(x,y,w,h,c,d):
    a=p(c);a.setShader(sk.GradientShader.MakeLinear([(x,y),(x,y+h)],[col(c),col(d)]));C.drawRect(sk.Rect.MakeXYWH(x,y,w,h),a)
def ease(t,a,b):
    v=max(0,min(1,(t-a)/(b-a)));return v*v*(3-2*v)
def room(t):
    grad(-100,-100,920,1460,'201C47','645080')
    begin(-12*sin(.49*t),0)
    rr(-90,10,645,690,18,'3F305D',14)
    grad(-70,38,595,635,'5746BB','FFAE6A')
    el(105,405,104,104,'FFDD95')
    glow(110,400,277,'FFB764',.45)
    for i in range(18):
        x=i*35-72;y=548+54*sin(i*2.6)
        rr(x,y,43,200,1,'8D538A')
        for k in range(4): rr(x+9,y+18+k*24,15,9,1,'FFB07C')
    for i in range(12):
        x=i*55-92;y=617+52*cos(i*4.6)
        rr(x,y,68,145,1,'534177')
        for k in range(3): rr(x+9,y+15+k*20,27,6,1,'C6778D')
    for y in [175,658]:rr(-90,y,630,25,3,'312854')
    for x in [198,509]:rr(x,15,22,668,3,'312854')
    for y in [262,486,710]:
        rr(570,y,239,21,4,ink)
        for i in range(6):
            x=582+31*i
            rr(x,y-95-i*9,28,92+i*9,4,[coal,'425880','B95269'][i%3],3)
            rr(x+5,y-42,17,5,2,'F3B387')
        rr(583,y+21,220,4,2,'FFB368');glow(661,y+26,128,'FF8844',.2)
    end()
    line(599,-90,599,105,ink,9)
    path([(559,91),(639,91),(686,148),(512,148)],'F06847',6)
    el(599,148,87,14,'FFE5A1',5)
    glow(597,160,190,'FFAB60',.43)
    rr(-100,807,950,290,20,'97555F',9)
    rr(-100,822,950,139,8,'DB8965')
    for i in range(3):line(0,850+i*48,720,850+i*48,'C77660',3)
    grad(-100,970,940,460,'5C3955',ink)
    for i in range(18):el((i*131+t*11)%760,180+(i*123+t*15)%575,1,1,ivory)
from hosts_v1 import hero
def hand(x,y,s,r,side=1,track=True):
    begin(x,y,s,r,side)
    path([(0,0),(20,0,21,24),(21,105),(49,92,59,118),(86,106,96,138),(125,137,126,163),(128,234,94,269),(95,306),(-14,306),(-15,256),(-83,178),(-101,139,-66,145),(-22,174),(-20,21),(-18,0,0,0)],'E79B68',7)
    for i in range(3):
        u=21+i*38;y0=108+15*i
        path([(u,y0),(u-5,y0+63,u+29,y0+39)],None,5,'9F4F3C')
    rr(-24,315,133,660,13,'744437' if side>0 else '7ECDAD',7)
    rr(-25,265,132,72,18,ivory,7)
    if track:
        glow(0,16,74,aqua,.65)
        for i,j in [(0,16),(0,80),(1,179),(42,249)]:el(i,j,8,8,aqua,3)
        path([(0,16),(0,80),(1,179),(42,249)],None,4,aqua)
    end()
def cursor(x,y,s=1):
    begin(x,y,s,-12)
    path([(0,0),(7,96),(30,74),(50,116),(72,105),(51,65),(88,63)],ivory,8)
    end()
def panel(x,y,w,h):
    rr(x-14,y-16,w+28,h+35,32,'474165',8)
    rr(x,y,w,h,20,'191A36',5)
    for i in range(1,int(w/40)):line(x+40*i,y+6,x+40*i,y+h-6,'313059',2)
    for i in range(1,int(h/40)):line(x+6,y+40*i,x+w-6,y+40*i,'313059',2)
def board(x,y,s,r,fill=1):
    begin(x,y,s,r)
    for i in range(10): rr(-100+i*21,131,11,46,2,gold,3)
    rr(-134,-150,268,300,17,'297F87',8)
    for a in [-1,1]:
        for b in [-1,1]:el(115*a,131*b,8,8,gold,3)
    rr(-111,-124,222,248,6,ink,5)
    rr(-98,111-fill*222,196,max(0,222*fill),3,aqua)
    if fill>.98:
        path([(-55,1),(-9,42),(58,-47)],None,20,ink)
    end()
def desk(y):
    rr(-50,y,820,223,10,'D68E71',8)
    for i in range(4):
        line(0,y+20+i*35,720,y+20+i*35,'BB6F5D',3)
    grad(0,y+74,720,1300-y,'674058','231932')
    line(0,y+74,720,y+74,ink,6)
def frame(t, art_only=False):
    room(t)
    if t<5.58:
        m=ease(t,1.25,1.76)
        z=1.79-.79*m+.055*sin(2*t)
        begin(360,559,z);begin(-360,-512-48*m)
        el(352,857,273,44,'79445D')
        rr(285,624,150,201,21,'554764',9)
        rr(173,807,372,48,22,'726488',8)
        panel(62,298,596,404)
        rr(292,262,136,43,17,ink)
        el(360,282,15,15,'3F5674');el(360,282,8,8,aqua)
        txt(360,350,'A I R C U R S O R',24,aqua,0,1)
        def xy(u):return (310+161*sin(u*3.3-1),500+78*sin(u*4.4))
        for i in range(18,0,-1):
            line(*xy(t-i*.017),*xy(t-(i-1)*.017),aqua,9,1-i/19)
        cursor(*xy(t))
        path([(512,820),(514,755,682,788,719,704)],None,7)
        rr(439,798,147,145,62,'D4D0D9',8)
        rr(440,781,145,138,61,'FBF4E3',7)
        line(512,784,512,846,ink,5);rr(503,811,18,39,7,coal)
        if m>.93:
            if 2.6<t<4.33:
                u=ease(t,2.6,2.81)
                txt(508,730,'?',int(20+58*u),gold,10,2)
                for a in [-1,1]:line(510+a*36,726,510+a*(38+24*u),726-18*u,gold,6)
            for a in [-1,1]:
                for b in [-1,1]:
                    x,y=512+101*a,863+106*b
                    line(x,y,x-30*a,y,gold,6);line(x,y,x,y-25*b,gold,6)
        end();end()
    elif t<9.14:
        k=ease(t,5.58,6.43)
        hero(357-146*k,540,1.42-.30*k,0,t,k*.87,'smirk',5*k)
        u=523+58*sin(t*3);v=652+78*cos(t*3.7)
        if k>.8:
            begin(0,0)
            C.translate(300*(1-ease(t,6.23,6.56)),0)
            panel(427,279,225,202)
            cursor(531+(u-523)*.98,354+(v-652)*.57,.57)
            line(u,v,531+(u-523)*.98,354+(v-652)*.57,aqua,3,.74)
            hand(u,v,.87,-9+13*sin(t*3),1)
            end()
        txt(264,183,'AARON',78,gold,12,2)
        txt(259,247,'C S E',31,ivory,8,1)
    elif t<10.87:
        k=ease(t,9.4,10.35)
        hero(410+64*k,567,1.43-.29*k,1,t,-.83,'smile',-6)
        bx=182;by=676+26*sin(t*5)
        if k>.1:
            line(340,818,201,by+70,ink,90)
            line(340,818,201,by+70,'75C6AD',75)
            board(bx,by,.85*k+.12,-8+6*sin(3*t))
            el(182+106*k,by+61*k,26*k,44*k,'D88D61',5)
        txt(295,178,'JAYANT',78,aqua,12,2)
        txt(290,241,'E C E',31,ivory,8,1)
    elif t<13.19:
        grad(0,0,720,1280,coal,'302762')
        glow(518,590,468,'2846AD',.6)
        txt(360,236,'SCREEN FILL',42,ivory,0,1)
        for i in range(2):
            x=201+i*318
            pct=ease(t,11.03,11.03+[1.59,.263][i])
            board(x,533,1,0,pct)
            txt(x,797,['340 ms','56 ms'][i],53,[ivory,aqua][i])
        if t>11.68:
            begin(358,356,.05+ease(t,11.68,11.89),-7)
            rr(-89,-51,178,102,21,gold,7)
            txt(0,0,'6x',67,ink,0,2)
            end()
        txt(360,901,'SLOW MOTION',22,'B6B7DC',0,1)
    elif t<16.38:
        k=ease(t,14.74,15.81)
        hero(159,500,.96,0,t,1,'smirk',-4)
        hero(556,493,.97,1,t,-1,'smile',2)
        desk(817)
        el(351,874,245,25,'7C4657')
        cursor(139+172*k,695-120*sin(pi*k),1.31)
        board(544-175*k,765,.69,8*(1-k))
        if k>.98: glow(358,752,455,gold,min(1,(t-15.63)*2))
    elif t<19.75:
        # The animated mock-up is explicitly labelled as a proposed build.
        grad(0,0,720,1280,'241B45','0A193A')
        glow(313,532,580,'34509B',.55)
        txt(360,187,'BUILD IDEA  /  01',27,gold,0,1)
        panel(73,307,574,456)
        for i in range(12):line(360,326+36*i,360,341+36*i,'756AA8',5)
        q=max(0,(t-17.42)/.54)
        u=abs(q%2-1)
        ballx=138+445*u
        bally=536+131*sin(q*1.76)
        for j in (0,1):
            x=114+j*492
            pos=536+131*sin(q*1.76)+(1-u if j else u)*95*cos(q*2.1+j)
            if t>=17.4:rr(x-10,pos-67,20,134,9,[aqua,gold][j])
            hand(111+j*485,807+(pos-535)*.32,.62,7-14*j,1-2*j)
            line(111+j*485,807+(pos-535)*.32,x,pos,[aqua,gold][j],2,.58)
        if t>=17.42:
            glow(ballx,bally,86,gold,.6);el(ballx,bally,13,13,ivory)
    elif t<21.88:
        k=ease(t,19.75,20.54)-ease(t,21.12,21.8)
        hero(268,552,1.39,0,t,.6,'gasp' if k>.65 else 'smirk',-6)
        hand(528-240*k,836-216*k,1,8-35*k,1,False)
        if t>20.58:
            begin(520,326,.25+.75*ease(t,20.58,20.75),-10)
            txt(0,0,'MISS!',64,coral,12,2)
            end()
    else:
        k=ease(t,21.88,22.42)
        hero(182,628-20*k,1,0,t,.4,'smile',-3)
        hero(542,625-21*k,1,1,t,-.52,'laugh' if t<22.55 else 'smile',3)
        desk(884)
        begin(360,226+75*(1-k),.79+.21*k,-4)
        txt(0,0,'TWO ENGINEERS',78,ivory,13,2,642)
        txt(0,110,'ONE LAB',116,gold,14,2)
        end()
    if 5.58<=t<10.87 or 16.38<=t<21.88:
        q=p(ink);q.setShader(sk.GradientShader.MakeLinear([(0,850),(0,1180)],[col(ink)&0xffffff,col(ink)]))
        C.drawRect(sk.Rect.MakeXYWH(0,850,720,430),q)
