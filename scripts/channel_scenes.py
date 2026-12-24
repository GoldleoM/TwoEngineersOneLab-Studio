"""Channel story beats. All coordinates are in the 720 by 1280 design space."""
from math import sin,cos,pi
from pilot import rr,el,line,txt,grad,glow,ink,ivory,white,gold,coral,aqua,coal,ease,begin,end
import pilot as A

NEW={'track','pause','dispute','rally','freeze','verdict','signature','vote',
     'twins','battery','commands','pulses','working','control','dark'}

def mug(x,y,z=1):
    begin(x,y,z)
    el(67,4,34,38,ink)
    el(67,4,26,30,gold)
    el(67,4,13,17,'534265')
    rr(-54,-46,117,115,26,gold,6)
    el(4,-42,58,17,ivory,6)
    el(4,-41,49,11,'663B37')
    txt(4,14,'LAB',25,ink,0,1)
    end()

def cell(x,y,tilt):
    begin(x,y,1,tilt)
    rr(-15,-90,30,36,7,'CFD5ED',4)
    rr(-37,-77,74,166,14,coal,5,'929ECB')
    rr(-36,-76,72,51,10,'F9A04F')
    txt(0,-51,'+',33,ink)
    txt(0,21,'AA',31,white,0,1)
    end()

def field(t,phase,scene,paused=True):
    x=360
    y=530
    rr(60,316,600,448,26,'0E4F5A',7,'7ADFCC')
    for k in range(12):line(360,331+35*k,360,347+35*k,'71A79F',4)
    for j in (0,1):
        pos=519+115*sin(phase*2.18+j)
        if scene in ('freeze','verdict'):pos=410 if not j else 439
        rr(98+502*j,pos-61,20,122,8,aqua if not j else gold)
    def ball(t):
        if scene=='verdict':
            k=ease(t,1.0,2.39)
            return 588-553*k,439+204*k
        if scene=='freeze':
            return 588,439
        q=t/.74
        return 132+453*abs(q%2-1),519+103*sin(2.18*q+abs(q%2-1))
    for i in range(8,0,-1):
        line(*ball(t-i*.013),*ball(t-(i-1)*.013),gold,11,1-i/8)
    x,y=ball(t)
    glow(x,y,63,gold,.8)
    el(x,y,14,14,ivory)
    if scene in ('verdict','freeze') and paused:
        rr(202,774,316,65,20,ink,3,coral)
        txt(360,805,'PADDLE PAUSED',30,coral,0,1)
    if scene=='verdict' and t>2.28:
        begin(381,520,.6+.4*ease(t,2.28,2.44),-8)
        txt(0,0,'MISS!',105,coral,15,2)
        end()

def finger(x,y,lift):
    # Draw the extended middle finger behind the index finger.
    begin(x,y,.74,-4)
    if lift>.01:
        rr(15,150-164*lift,45,122+164*lift,21,'EAA16D',7)
    A.hand(0,0,1,0,1,False)
    el(0,20,13,13,aqua,4)
    if lift>.9:el(37,9,12,12,gold,3)
    end()

def draw(s,t,u,phone,remote):
    sc=s['scene']
    cues=s['cues']
    if sc=='signature':
        A.frame(21.881+u*3.5,True)
        return
    if sc=='dispute':
        if t<cues[-1]:
            grad(0,0,720,1280,'24204E','0E1637')
            txt(360,193,'MATCH POINT',65,gold,6,2)
            field(t,t/.74,'rally')
            txt(360,858,'AARON  09    /    10  JAYANT',31,ivory,0,1)
        else:A.frame(19.78+1.77*ease(t,cues[-1],s['end']-s['start']),True)
        return
    if sc=='vote':
        A.room(t)
        A.hero(185,554,.92,0,t,.55,'gasp',-5)
        A.hero(523,552,.94,1,t,-.67,'smirk',6)
        A.desk(824)
        txt(355,207,'YOUR CALL',70,ivory,10,2)
        for j,label in enumerate(['REPLAY','POINT']):
            k=ease(t,cues[2-j],cues[2-j]+.17)
            if k>0:
                begin(182+343*j,775,k,-4+8*j)
                rr(-133,-46,266,92,24,ink,6,[gold,aqua][j])
                txt(0,0,label,41,white)
                end()
        return
    if sc in ('rally','freeze','verdict'):
        field(t,t/.74,sc,sc!='freeze' or t>=cues[1]+.24)
        if sc=='freeze':
            finger(119,739,ease(t,cues[1],cues[1]+.28))
        return
    if sc in ('pause','track'):
        pause=sc=='pause'
        k=ease(t,cues[1],cues[1]+.32) if pause else 0
        rr(92,334,536,321,29,ink,6,'8D94C8')
        rr(305,307,110,48,19,ink)
        el(360,330,11,11,aqua)
        mug(547,814,.85)
        x=248+190*ease(u,.14,.78)+32*sin(t*5)
        anchor=248+190*ease((cues[1]+.32)/(s['end']-s['start']),.14,.78)+32*sin((cues[1]+.32)*5)
        dest=x*(1-k)+anchor*k
        A.cursor(dest,500+35*sin(3*t)*(1-k),1.08)
        line(x,700,dest,527,gold if k>.5 else aqua,3,.65)
        finger(x,687,k)
        txt(360,398,'PAUSED' if k>.7 else 'TRACKING',29,gold if k>.7 else aqua,0,1)
        return
    pulse=.78+.22*sin(9*t)
    if sc=='twins':
        for i in range(2):
            x=191+i*338
            phone(x,567,.87,t,pulse if i==0 else 0)
            txt(x,873,['CAMERA A','CAMERA B'][i],31,[aqua,gold][i],4,1)
    elif sc=='battery':
        phone(515,561,.82,t,0)
        for j in range(2):
            cell(143+93*j,535+17*sin(3*t+j),-13+20*j)
        txt(192,739,'?',85,gold,6)
    elif sc in ('pulses','commands'):
        multi=sc=='commands'
        if not multi:remote(354,607,.68,0,0,1)
        for j,bits in enumerate(['101100101101','110010110010'][:2 if multi else 1]):
            y=493+232*j
            txt(360,y-124,('POWER' if j==0 else 'VOLUME +') if multi else 'INFRARED',34,gold if j==0 else aqua,5,1)
            line(87,y,632,y,'8077AF',3)
            for i,bit in enumerate(bits):
                h=80*ease(t,.1+.086*i+j*.57,.19+.086*i+j*.57)
                if h:rr(92+i*45,y-h,13 if bit=='0' else 34,h,4,[gold,aqua][j])
            x=85+538*((t/2)%1)
            line(x,y-91,x,y+12,white,3)
        if multi:txt(360,841,'ILLUSTRATION',21,ivory,0,1)
    elif sc in ('working','control'):
        remote(187,469,.84,-8,0,1)
        phone(522,567,.83,t,0)
        txt(179,883,'REMOTE',30,gold,3,1)
        txt(523,883,'CAMERA',30,aqua,3,1)
        x=518 if sc=='control' and t>=cues[1] else 182
        txt(x,295,'?' if sc=='control' else 'OK',44,gold if x==518 else aqua,5)
    elif sc=='dark':
        phone(187,564,.84,t,0)
        for j in range(2):cell(456+96*j,568+40*(1-ease(t,cues[1],cues[1]+.45)),0)
        txt(510,741,'AA + AA',32,aqua,4,1)
