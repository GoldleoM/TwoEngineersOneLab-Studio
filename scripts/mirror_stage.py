"""One continuous overhead puzzle, punctuated by original noir TV cutaways."""
from math import atan2, degrees, hypot, sin, cos, pi
import pilot as P
from pilot import begin,end,rr,el,path,txt,line,grad,glow,white,ivory,aqua,gold,ink,coal,coral,ease

SCENES='spoiler corner blocked options choose miss equal short ghost aim bounce detective muted'.split()
M=366
WALL_X,WALL_TOP,WALL_WIDTH=285,654,47
ORIGIN=(140,816)
TV=(560,516)
IMAGE=(TV[0],2*M-TV[1])
A=(350,M)
B=(ORIGIN[0]+(TV[0]-ORIGIN[0])*(ORIGIN[1]-M)/(ORIGIN[1]-IMAGE[1]),M)
OTHER=(TV[0],ORIGIN[1])
MISS=(A[0]+(A[0]-ORIGIN[0])*(TV[1]-M)/(ORIGIN[1]-M),TV[1])

def lerp(a,b,k):return tuple(x+(y-x)*k for x,y in zip(a,b))
def trace(a,b,k,c,dots=False,w=6):
    k=min(1,max(0,k))
    if not k:return
    dest=lerp(a,b,k)
    if dots:
        n=max(1,int(hypot(b[0]-a[0],b[1]-a[1])/17))
        for i in range(n):
            if i/n>=k:break
            line(*lerp(a,b,i/n),*lerp(a,b,min(k,(i+.48)/n)),c,w,.82)
    else:
        line(*a,*dest,c,w*3,.09)
        line(*a,*dest,c,w)
    if k<1:
        glow(*dest,46,c,.9)
        el(*dest,8,8,white)

def badge(x,y,s,c=gold,z=1):
    begin(x,y,z)
    rr(-29,-29,58,58,18,c,5)
    txt(0,-1,s,36,ink)
    end()

def fish(x,y,z,t):
    begin(x,y,z,-6*sin(3*t))
    path([(-31,1),(-71,-33),(-60,0),(-71,31)],'FF8651',5)
    el(0,0,49,31,'F97A42',5)
    el(-13,6,16,9,gold,3)
    el(24,-7,15,15,ivory,4)
    el(29,-8,6,7,ink)
    line(12,-22,33,-17,ink,5)
    end()

def television(sc,t,u,cues,remote):
    # A hand-drawn mystery show. Plant the fish in the opening shot.
    first=sc=='spoiler'
    muted=sc=='muted' or (sc=='detective' and t>2.16)
    P.room(t*.25)
    rr(0,0,720,138,0,'211B3C')
    txt(360,86,'THE LAST ALIBI',35,gold,5,1)
    begin(360,504,1.0+.024*u)
    rr(-323,-247,646,500,31,ink,9,'8D7999')
    rr(-304,-224,608,445,23,'19405C')
    for i in range(12):
        x=-280+i*49
        h=33+95*abs(sin(i*78))
        rr(x,44-h,44,h,0,'253454')
        for j in range(int(h/24)):rr(x+11,56-h+23*j,11,5,1,'C7816E')
    el(168,-119,66,66,'FFD994')
    glow(168,-119,126,'FCC75E',.35)
    for i in range(33):
        x=-268+(i*83)%544
        y=-204+(i*91+t*220)%284
        line(x,y,x-9,y+22,'B7DAFB',2,.36)
    begin(-80,-45+4*sin(t*3),1,-4)
    path([(-158,225),(-158,130,-74,103),(-50,82),(57,80),(86,117),(156,133,161,218)],'664660',7)
    path([(-71,97),(-42,218),(0,170),(41,218),(86,96)],'D19565',6)
    rr(-93,-89,186,214,71,'D7845F',8)
    for sign in [-1,1]:
        el(43*sign,20,30,23,ivory,5)
        el(43*sign+8,19,8,14,ink)
        line(16*sign,-1,68*sign,-14,ink,11)
    path([(4,16),(-21,61),(13,59)],'AD514C',5)
    el(0,87,24,4 if muted else 6+9*abs(sin(t*16)),ink)
    for sign in [-1,1]:
        begin(0,0,1,0,sign)
        path([(0,63),(26,47,51,70),(68,75),(42,89,0,76)],ink,2)
        end()
    path([(-105,-57),(-81,-157),(-62,-166),(-32,-155),(45,-168),(74,-158),(99,-57)],'824E58',7)
    rr(-99,-95,194,50,4,ink)
    rr(-143,-64,286,29,11,'B57252',8)
    end()
    rr(-303,132,606,84,9,'573952')
    el(186,103,78,60,'90DCE3',6)
    el(186,110,70,47,'57BCCA')
    rr(130,43,110,13,5,'B7F1F1',4)
    fish(189+6*cos(t*4),105,.66,t)
    if muted:
        if sc=='muted':
            rr(-259,143,518,62,6,ink)
            txt(0,174,'[ It was the goldfish. ]',36,white)
        begin(213,-152,.96)
        rr(-66,-33,132,66,15,coral,5)
        txt(0,0,'MUTE',31,ink)
        end()
    elif first:
        rr(-291,-212,198,55,12,coral,4)
        txt(-192,-185,'FINALE',32,ink)
    else:
        txt(0,174,'And the killer is...',32,white,6)
    end()
    if first:
        k=ease(t,cues[1]-.18,cues[1]+.12)
        rr(97,798,526,88,21,ink,4,gold)
        txt(360,841,'YOU   /   EPISODE 1' if k>.5 else 'ROOMMATE   /   FINALE',31,gold,0,1)
        remote(640,814-72*k,.39,18,0,0)
    elif sc=='muted':
        rr(105,802,510,79,22,ink,5,gold)
        txt(360,840,'CC   /   SUBTITLES ON',34,gold,0,1)
    else:
        remote(383,816,.49,13,0,1)

def receiver(p,ghost=False):
    x,y=p
    k='709CB3' if ghost else aqua
    flip=-1 if y<M else 1
    rr(x-79,y+flip*31-22,158,44,10,'203048',4,k)
    el(x,y,13,13,ink,4,k)
    el(x,y,5,5,white)
    txt(x,y+flip*32,'TV',24,k,0,1)

def close_up(t,remote):
    grad(0,0,720,1280,'1A1333','492556')
    glow(375,542,465,'7F3CD3',.52)
    txt(360,155,'UNDER THE PLASTIC',41,ivory,4,1)
    txt(360,242,'INFRARED',79,gold,7,2)
    begin(360,648,1+.09*t,-10)
    for j in range(4):
        k=(t*1.6+j*.25)%1
        for i in range(16):
            def pt(n):
                a=(n-8)*.048
                return 330*k*sin(a),-52-285*k*cos(a)
            line(*pt(i),*pt(i+1),'E7A1FF',6,1-k)
    remote(0,0,1.95,0,.55+.4*sin(10*t)**2,1)
    end()
    txt(360,859,'INVISIBLE TO YOUR EYES',24,aqua,5,1)

def angle_detail(t,cues):
    grad(0,0,720,1280,'14213F','352151')
    glow(361,452,440,'394B95',.8)
    txt(360,144,'REPLAY   /   A',32,white,0,1)
    txt(360,223,'THE BOUNCE',60,gold,5,2)
    rr(42,312,633,42,12,'6996B1',6)
    line(52,354,660,354,white,7)
    for j in range(13):line(62+j*48,344,80+j*48,323,'96DCF0',6)
    origin=(360,354)
    trace(origin,(360,866),1,'A2B7D1',True,4)
    for side,start in ((-1,0),(1,cues[1])):
        k=ease(t,start,start+.59)
        endpoint=(360+side*224,834)
        if side==-1:trace(endpoint,origin,k,gold)
        else:trace(origin,endpoint,k,gold)
        for j in range(23):
            def pt(n):return (360+side*249*sin(n*.019*k),354+249*cos(n*.019*k))
            line(*pt(j),*pt(j+1),aqua,7)
        if k>.6:
            txt(360+side*73,688,'25°',37,white,6)
            txt(360+side*213,886,'IN' if side<0 else 'OUT',30,aqua,3,1)
    glow(360,354,61,gold,.9)
    el(360,354,10,10,white)

def mirror(s,t,u,remote):
    sc=s['scene'];cues=s['cues']
    if sc in ('spoiler','detective','muted'):
        television(sc,t,u,cues,remote)
        return
    if sc=='blocked' and t<cues[-1]:
        close_up(t,remote)
        return
    if sc=='equal':
        angle_detail(t,cues)
        return
    idx=SCENES.index(sc)
    grad(0,0,720,1280,'101930','2B214E')
    glow(370,560,470,'393D91',.6)
    for x in range(14,720,38):line(x,149,x,943,'BDECF9',1,.09)
    for y in range(164,941,38):line(10,y,710,y,'BDECF9',1,.09)
    texts={'corner':'ONE REMOTE. ONE WALL.','blocked':'THE DIRECT SHOT','options':'BANK SHOT','choose':'A  OR  B?','miss':'A   /   CENTER','equal':'EQUAL ANGLES','short':'TOO FAR LEFT','ghost':'REFLECT THE TV','aim':'FIND THE TARGET','bounce':'B   /   BANK SHOT'}
    txt(354,108,texts[sc],45,ivory,6,0,595)
    rr(36,371,626,548,24,'1C2E46',4,'364569')
    for y in range(407,920,38):line(42,y,656,y,'6793AA',1,.17)
    rr(WALL_X,WALL_TOP+5,WALL_WIDTH,915-WALL_TOP,9,ink,6)
    rr(WALL_X+1,WALL_TOP,WALL_WIDTH-6,909-WALL_TOP,7,'B58DAD',5)
    for i in range(7):line(290,WALL_TOP+18+i*34,324,WALL_TOP+18+i*34,'936E94',3)
    begin(307,798,1,-90)
    txt(0,0,'WALL',28,ink,0,1)
    end()
    if sc=='corner':
        txt(505,747,'SPOILER',34,coral,5)
        for i in range(3):line(515+i*12,622,515+i*12,628+29*abs(sin(8*t+i)),coral,6)
    receiver(TV)
    if idx>=3:
        k=ease(t,.15,.55) if sc=='options' else 1
        rr(350-304*k,341,608*k,25,7,'75A1BA',4)
        line(350-302*k,M,350+302*k,M,'D6FFFF',7)
        for i in range(12):
            x=69+i*50
            if abs(x-350)<294*k:line(x,359,x+13,347,'CEFFFF',5,.9)
        if idx<8:txt(350,215,'HALL MIRROR',25,aqua,0,1)
    target=TV if idx<3 else (A if idx<8 else B)
    if sc=='choose':
        target=A if t<cues[-1] else B
    theta=degrees(atan2(target[0]-ORIGIN[0],ORIGIN[1]-target[1]))
    begin(*ORIGIN,1,theta)
    remote(0,7,.30,0,0,1)
    end()
    txt(205,887,'YOU',23,ivory,0,1)
    if idx<=2:
        stop=lerp(ORIGIN,TV,(WALL_X-ORIGIN[0])/(TV[0]-ORIGIN[0]))
        start=0 if sc=='corner' else cues[-1]
        trace(ORIGIN,stop,ease(t,start+.05,start+.86),coral,False,7)
        if t>start+.8:
            for k in [-1,1]:line(stop[0]-14,stop[1]-14*k,stop[0]+14,stop[1]+14*k,coral,7)
        return
    if sc in ('options','choose'):
        for j,dest in enumerate([A,B]):
            active=sc=='choose' and dest==target
            trace(ORIGIN,dest,1,gold if j==0 else aqua,True,5 if active else 3)
            badge(dest[0],290,'AB'[j],[gold,aqua][j],1.11 if active else .87)
        if sc=='choose':
            txt(494,742,'YOUR PICK',28,white,4,1)
            rr(385,790,220,9,4,'536587')
            rr(385,790,220*(1-u),9,4,gold)
    elif sc in ('miss','short'):
        badge(A[0],293,'A')
        k=ease(t,.58,1.32) if sc=='miss' else 1
        trace(ORIGIN,A,k,gold)
        trace(A,MISS,ease(t,1.3,2.09) if sc=='miss' else 1,gold)
        trace(MISS,TV,1,coral,True,3)
        if sc=='short':
            trace(MISS,OTHER,ease(t,0,cues[1]),gold,True,4)
            receiver(OTHER,True)
            txt(483,706,'IF IT WERE HERE',23,gold,4,1)
            if t>cues[-1]:glow(*TV,62,aqua,.78)
        el(*MISS,9,9,coral)
    else:
        if sc=='ghost':
            k=ease(t,cues[1]-.22,cues[2]+.18)
            dest=lerp(TV,IMAGE,k)
            if k>0:receiver(dest,True)
            trace(TV,IMAGE,k,'84B7D5',True,3)
            txt(232,247,'VIRTUAL IMAGE',26,aqua,3,1)
        else:
            receiver(IMAGE,True)
            if sc=='aim':
                badge(A[0],295,'A',gold,.83)
                badge(B[0],295,'B',aqua,.83)
                k=ease(t,.06,cues[-1]+.28)
                trace(ORIGIN,IMAGE,k,aqua,True,6)
                if k>.75:el(*B,11,11,white,5,aqua)
            else:
                badge(B[0],290,'B',aqua)
                trace(ORIGIN,B,1,aqua)
                trace(B,IMAGE,1,'80B0CA',True,3)
                k=ease(t,.35,cues[-1]+.13)
                trace(B,lerp(IMAGE,TV,k),1,aqua)
                if k>.98:
                    glow(*TV,94,aqua,.85)
                    txt(494,741,'DIRECT HIT',42,aqua,6)
        if sc in ('ghost','aim'):
            txt(491,722,'SENSOR',28,ivory,4,1)
            line(502,680,553,582,ivory,3)
    if idx>=3:
        txt(495,880,'CENTER RAY',18,'C1D4F7',0,1)
