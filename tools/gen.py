# Генератор модели, текстуры и превью. Запуск из корня проекта: python tools/gen.py (нужен Pillow)
import os, math, random
from PIL import Image, ImageDraw, ImageFilter
random.seed(11)
A='src/main/resources/assets/kisya'
for d in ('model','textures/entity','textures/item'): os.makedirs(f'{A}/{d}',exist_ok=True)
AW=2048
def C(h): return tuple(int(h[i:i+2],16) for i in (0,2,4))
HAIR=[C(c) for c in ('231514','2c1b1a','382321','1c1112','432b26')]
SKIN=C('e3c6bd'); SKIN2=C('d7b3aa'); BLACK=C('191317'); LEATH=C('33221f'); LEATH2=C('4a3026')
TEAL=C('1c363a'); TEAL2=C('2a4c50'); TEALD=C('12262a'); GOLD=C('a5854f'); GOLDL=C('cfb078'); GOLDD=C('6b5232'); WHITE=C('f3eeea')
def cl(c,m=1.0,a=4):
    d=random.randint(-a,a); return tuple(max(0,min(255,int(v*m)+d)) for v in c)+(255,)

atlas=Image.new('RGBA',(AW,AW)); cur=[0,0,0]; quads=[]
def alloc(w,h):
    if cur[0]+w+1>AW: cur[0]=0; cur[1]+=cur[2]+1; cur[2]=0
    p=(cur[0],cur[1]); cur[0]+=w+1; cur[2]=max(cur[2],h)
    assert cur[1]+h<=AW,'atlas full'; return p
def sub(a,b): return [a[i]-b[i] for i in range(3)]
def lerp(a,b,t): return [a[k]+(b[k]-a[k])*t for k in range(3)]
def norm(v):
    L=math.hypot(*v) or 1; return [x/L for x in v]
def mesh(part,P,paint,w,h,N=None,TU=None,TV=None):
    """P[j][i]: точки сетки; на всю сетку один кусок текстуры."""
    ny,nx=len(P)-1,len(P[0])-1
    u,v=alloc(w,h)
    TU=TU or [i/nx for i in range(nx+1)]; TV=TV or [j/ny for j in range(ny+1)]
    def cell(T,t):
        k=0
        while k<len(T)-2 and t>T[k+1]: k+=1
        return k,(t-T[k])/(T[k+1]-T[k])
    for j in range(h):
        for i in range(w):
            a=(i+.5)/w; b=(j+.5)/h; gx,fx=cell(TU,a); gy,fy=cell(TV,b)
            p=lerp(lerp(P[gy][gx],P[gy][gx+1],fx),lerp(P[gy+1][gx],P[gy+1][gx+1],fx),fy)
            col=paint(a,b,p,i,j,w,h)
            if col: atlas.putpixel((u+i,v+j),col)
    if N is None:
        N=[[None]*(nx+1) for _ in range(ny+1)]
        for j in range(ny+1):
            for i in range(nx+1):
                e1=sub(P[min(ny,j+1)][i],P[max(0,j-1)][i]); e2=sub(P[j][min(nx,i+1)],P[j][max(0,i-1)])
                N[j][i]=norm([e1[1]*e2[2]-e1[2]*e2[1],e1[2]*e2[0]-e1[0]*e2[2],e1[0]*e2[1]-e1[1]*e2[0]])
    for j in range(ny):
        for i in range(nx):
            ids=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            quads.append((part,[N[y][x] for x,y in ids],[(list(P[y][x]),((u+TU[x]*w)/AW,(v+TV[y]*h)/AW)) for x,y in ids]))
def sub(a,b): return [a[i]-b[i] for i in range(3)]
def quad(part,c,paint,S=4):
    w=max(1,round(max(math.dist(c[0],c[1]),math.dist(c[3],c[2]))*S)); h=max(1,round(math.dist(c[0],c[3])*S))
    mesh(part,[[list(c[0]),list(c[1])],[list(c[3]),list(c[2])]],paint,w,h)
def corners(x0,y0,z0,x1,y1,z1):
    return {'n':[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)],'s':[(x1,y0,z1),(x0,y0,z1),(x0,y1,z1),(x1,y1,z1)],
            'w':[(x0,y0,z1),(x0,y0,z0),(x0,y1,z0),(x0,y1,z1)],'e':[(x1,y0,z0),(x1,y0,z1),(x1,y1,z1),(x1,y1,z0)],
            'u':[(x0,y0,z1),(x1,y0,z1),(x1,y0,z0),(x0,y0,z0)],'d':[(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)]}
def box(part,x0,y0,z0,x1,y1,z1,paint,faces='nsweud',rz=0,S=4,rad=None):
    F=corners(x0,y0,z0,x1,y1,z1); cx,cy=(x0+x1)/2,(y0+y1)/2; a_=math.radians(rz)
    lo=(x0,y0,z0); hi=(x1,y1,z1); m=min(x1-x0,y1-y0,z1-z0)
    if rad is None: rad=min(.9,m*.3) if m>.8 else 0
    def rot(q): return [cx+(q[0]-cx)*math.cos(a_)-(q[1]-cy)*math.sin(a_), cy+(q[0]-cx)*math.sin(a_)+(q[1]-cy)*math.cos(a_), q[2]]
    def rotn(n): return [n[0]*math.cos(a_)-n[1]*math.sin(a_), n[0]*math.sin(a_)+n[1]*math.cos(a_), n[2]]
    FN={'n':[0,0,-1],'s':[0,0,1],'w':[-1,0,0],'e':[1,0,0],'u':[0,-1,0],'d':[0,1,0]}
    for f in faces:
        c=F[f]; lu=math.dist(c[0],c[1]); lv=math.dist(c[0],c[3])
        def ts(L):
            if not rad: return [0,1]
            e=min(.5,rad/L); return sorted({0,e*.35,e,1-e,1-e*.35,1})
        P=[];N=[]
        for tv in ts(lv):
            pr=[];nr=[]
            for tu in ts(lu):
                q=lerp(lerp(c[0],c[1],tu),lerp(c[3],c[2],tu),tv); n=FN[f]
                if rad:
                    inner=[min(max(q[k],lo[k]+rad),hi[k]-rad) for k in range(3)]; d=sub(q,inner)
                    if math.hypot(*d)>1e-6: n=norm(d); q=[inner[k]+n[k]*rad for k in range(3)]
                pr.append(rot(q)); nr.append(rotn(n))
            P.append(pr); N.append(nr)
        mesh(part,P,paint,max(1,round(lu*S)),max(1,round(lv*S)),N,ts(lu),ts(lv))
def tube(part,path,paint,sides=6,S=4):
    """path: [(центр, rx, rz)] сверху вниз."""
    P=[];N=[]
    for c,rx,rz in path:
        pr=[];nr=[]
        for k in range(sides+1):
            an=k/sides*math.tau
            pr.append([c[0]+math.cos(an)*rx,c[1],c[2]+math.sin(an)*rz]); nr.append(norm([math.cos(an)/max(rx,.05),0,math.sin(an)/max(rz,.05)]))
        P.append(pr); N.append(nr)
    L=abs(path[-1][0][1]-path[0][0][1])
    mesh(part,P,paint,max(6,round((path[0][1]+path[0][2])*3.14*S)),max(2,round(L*S)),N)
def flat(c,m=1.0,edge=1.18):
    # мягкая объёмная заливка: светлый верхний край, тёмный низ
    def p(a,b,q,i,j,w,h):
        k=m*(1.08-.18*b)
        if j==0: k*=edge
        if j==h-1 or i==w-1: k*=.82
        return cl(c,k,3)
    return p
def gold(c=GOLD):
    def p(a,b,q,i,j,w,h):
        return cl(GOLDL if i==0 or j==0 else GOLDD if i==w-1 or j==h-1 else c,1,7)
    return p

# ---------- ЛИЦО ----------
INK=C('1d0f12')+(255,)
def soft(img,shape,color,alpha,blur):
    m=Image.new('L',img.size,0); ImageDraw.Draw(m).ellipse(shape,fill=alpha)
    img.paste(Image.new('RGBA',img.size,color+(255,)),(0,0),m.filter(ImageFilter.GaussianBlur(blur)))
face=Image.new('RGBA',(128,128),SKIN+(255,))
for y in range(64):
    k=(1-y/64)*.2
    for x in range(128): face.putpixel((x,y),tuple(int(v*(1-k)) for v in SKIN)+(255,))
for x in (8,120): soft(face,(x-14,30,x+14,130),C('b9857c'),90,7)     # объём по краям
soft(face,(44,116,84,140),C('b9857c'),70,5)
for cx in (24,104): soft(face,(cx-17,94,cx+17,114),C('d8807e'),105,6)
soft(face,(65,86,72,100),C('c28f84'),110,2); soft(face,(59,95,69,102),C('ffffff'),70,2)
for cx in (32,96): soft(face,(cx-21,70,cx+21,92),C('b98079'),120,4)
def almond(cx):
    top=[(cx-16+k*2.67,88-11*math.sin(math.pi*min(1,k/12)**.85)) for k in range(13)]
    bot=[(cx+16-k*2.67,88+8*math.sin(math.pi*k/12)) for k in range(13)]
    return top+bot
d=ImageDraw.Draw(face)
for cx in (32,96):
    d.polygon(almond(cx),fill=C('eee5e1')+(255,))
    d.line(almond(cx)[13:],fill=C('b77f77')+(255,),width=1)
    d.arc((cx-19,66,cx+19,96),215,325,fill=C('b0796f')+(255,),width=1)
for sgn,cx in ((-1,32),(1,96)):   # брови из волосков
    for k in range(26):
        t=k/25; x=cx+sgn*(-15+t*33); y=62-3*math.sin(t*3.0)+t*2+random.uniform(-.5,.5)
        d.line((x,y+1,x+sgn*4,y),fill=C('4a2d27')+(255,),width=1)
d.arc((60,94,68,101),30,150,fill=C('b98278')+(255,),width=1)
d.polygon([(55,108),(60,105),(64,106),(68,105),(73,108),(68,109),(60,109)],fill=C('b05f62')+(255,))
d.polygon([(56,109),(72,109),(68,113),(60,113)],fill=C('c87a7a')+(255,))
d.line((56,108,64,109,72,108),fill=C('7d3f45')+(255,),width=1); d.line((61,111,66,111),fill=C('e3a7a2')+(255,),width=1)

def make_iris(c0,c1,c2):
    W=72; g=Image.new('RGBA',(W,W),(0,0,0,0)); d=ImageDraw.Draw(g); m=W/2
    for y in range(W):
        for x in range(W):
            rr=math.hypot(x+.5-m,y+.5-m)/m
            if rr>1: continue
            t=y/W; a,b,u=(c0,c1,t/.55) if t<.55 else (c1,c2,(t-.55)/.45)
            k=(1+.16*math.sin(math.atan2(y-m,x-m)*23)*(rr>.4))*(.45 if rr>.84 else 1)
            g.putpixel((x,y),tuple(max(0,min(255,int((a[i]+(b[i]-a[i])*u)*k))) for i in range(3))+(255,))
    d.ellipse((m-14,m-14,m+14,m+14),fill=C('0c0705')+(255,))
    d.ellipse((14,13,31,29),fill=(255,255,255,255)); d.ellipse((46,48,54,55),fill=(255,245,230,255))
    return g.resize((22,23),Image.LANCZOS).point(lambda v:v) 
IR=make_iris(C('1d0d06'),C('623518'),C('c08448')); IG=make_iris(C('0b2112'),C('2f6b3a'),C('a9d06a'))
for im in (IR,IG): im.putalpha(im.getchannel('A').point(lambda a:255 if a>110 else 0))

def eyeimg(mode):
    im=Image.new('RGBA',(128,64),(0,0,0,0)); d=ImageDraw.Draw(im); Y=56   # строки 56..119 лица
    for sgn,cx in ((-1,32),(1,96)):
        top=[(x,y-Y) for x,y in almond(cx)[:13]]; o=(cx+sgn*16,88-Y)
        if mode=='lash':
            d.line(top,fill=INK,width=3)
            for k in range(3,13,2):
                q=top[k if sgn>0 else 12-k]; d.line((q[0],q[1],q[0]+sgn*(2+k*.3),q[1]-3-k*.15),fill=INK,width=1)
            d.line((o[0],o[1],o[0]+sgn*5,o[1]-4),fill=INK,width=2)
            continue
        low={'half':89,'closed':101,'happy':101}[mode]-Y
        d.polygon([(cx-21,17),(cx+21,17),(cx+20,low),(cx-20,low)] if mode!='half' else [(x,y) for x,y in top]+[(cx+18,low-2),(cx,low),(cx-18,low-2)],fill=SKIN+(255,))
        if mode=='half':
            d.line([(cx-18,low-2),(cx,low),(cx+18,low-2)],fill=INK,width=3)
        else:
            d.arc((cx-19,62-Y,cx+19,97-Y),40,140,fill=INK,width=3) if mode=='closed' else d.arc((cx-17,82-Y,cx+17,108-Y),210,330,fill=INK,width=4)
            if mode=='closed':
                for k in (-12,-5,3,11): d.line((cx+k,96-Y-abs(k)*.3,cx+k+sgn*2,100-Y-abs(k)*.3),fill=INK)
            else:
                for k in range(4): d.line((cx-12+k*7,104-Y,cx-9+k*7,98-Y),fill=C('cf6f76')+(255,),width=2)
    return im
def img_paint(im):
    W,H=im.size
    def p(a,b,q,i,j,w,h):
        c=im.getpixel((min(W-1,int(a*W)),min(H-1,int(b*H)))); return c if c[3] else None
    return p
HR=1.5
box('head',-4,-8,-4,4,0,4,img_paint(face),'n',S=16,rad=HR)
box('head',-4,-8,-4,4,0,4,flat(HAIR[0]),'sweu',rad=HR)
box('head',-4,-8,-4,4,0,4,flat(SKIN2),'d',rad=HR)
for cx,im in ((-2,IR),(2,IG)): quad('iris',corners(cx-.7,-3.36,-4.04,cx+.7,-1.9,-4.04)['n'],img_paint(im),S=16)
quad('head',corners(-4,-4.5,-4.08,4,-.5,-4.08)['n'],img_paint(eyeimg('lash')),S=16)
for mode in ('half','closed','happy'):
    quad('lid_'+mode,corners(-4,-4.5,-4.12,4,-.5,-4.12)['n'],img_paint(eyeimg(mode)),S=16)

# ---------- ВОЛОСЫ ----------
def hairpaint(base,hl):
    streak=[random.uniform(.72,1.25) for _ in range(64)]
    def p(a,b,q,i,j,w,h):
        k=streak[(i+int(q[1]*.6))%64]
        k*=1+.45*math.exp(-((q[1]-hl-math.sin(a*9)*.4)/.7)**2)
        return cl(base,k*(1.05-.2*b),3)
    return p
def strand(part,x,z,y0,y1,phase,wd=1.25,th=1.2,amp=.45,hl=-7,zstep=.0):
    base=random.choice(HAIR); n=max(3,int((y1-y0)/.7)); path=[]
    for k in range(n+1):
        y=y0+(y1-y0)*k/n; left=y1-y; t=1.0 if left>3 else .08+.92*(max(0,left)/3)**.7
        ox=math.sin(y*1.15+phase)*amp*.8; oz=math.cos(y*1.15+phase)*amp*.45+zstep*(y-y0)/1.1
        path.append(([x+ox,y,z+oz],wd*.56*t,th*.52*t))
    tube(part,path,hairpaint(base,hl))
    for off in (-.34,.36):   # тонкие пряди поверх основной
        sp=[([c[0]+off*wd+math.sin(c[1]*2+phase+off*9)*.12,c[1],c[2]+off*th*.7],rx*.3,rz*.3) for c,rx,rz in path]
        tube(part,sp,hairpaint(random.choice(HAIR),hl),4)
# макушка
box('head',-4.75,-9.45,-4.6,4.75,-6.7,4.9,hairpaint(HAIR[2],-8.4),rad=1.9,S=6)
# чёлка с пробором
for x,yb,z in [(-4.3,-3.2,-4.75),(-3.35,-4.5,-4.6),(-2.4,-4.9,-4.95),(-1.45,-5.1,-4.65),(-.6,-6.1,-4.8),(.6,-5.9,-4.55),(1.45,-4.7,-4.9),(2.4,-4.6,-4.6),(3.35,-4.2,-4.95),(4.3,-2.8,-4.65)]:
    strand('head',x,z,-8.7,yb,x*2,1.05,.7,.12)
for sx in (-1,1):
    strand('head',sx*4.55,-3.9,-8,1.2,sx,1.2,1.1,.3)
    for k in range(6): strand('head',sx*(4.55+(k%2)*.35),-2.7+k*1.25,-8.4,[-1,.5,1.4,.2,1.8,1][k],k*1.7+sx,1.1,1.25,.35)
for k in range(9): strand('head',-4.4+k*1.1,4.5+(k%2)*.35,-8.5,[.5,1.5,0,1.8,.8,1.6,.2,1.4,.6][k],k*1.3,1.2,1.1,.3)
# спина (качается при ходьбе)
for k in range(9):
    x=-4.4+k*1.1; strand('hair',x,3.0+(k%2)*.4,-.3,[7.4,9.6,8.6,10.8,9.4,11,8.8,9.8,7.2][k],k*.8,1.2,1.2,.55,3.5)
for k in range(8):
    strand('hair',-3.9+k*1.12,4.0+(k%3)*.25,.2,[6,8,5.5,9,7,8.5,5,7][k],k*1.9+2,.85,.8,.55,3)
# пряди на плечах и груди
for sx in (-1,1):
    for k,(x,z,yb,wd) in enumerate([(2.7,-3.0,7.2,1.0),(3.55,-3.45,10.2,1.15),(4.45,-2.9,6.2,1.1),(4.9,-1.4,4.2,1.0),(4.6,1.8,7.5,1.2)]):
        strand('locks',sx*x,z,-.6,yb,k*1.6+(0 if sx<0 else 2),wd,1.0,.42,3)

for sx in (-1,1):
    strand('head',sx*3.75,-4.85,-6.5,1.6,sx*2,.4,.4,.35,3)
    strand('locks',sx*1.9,-3.3,.5,6.4,sx*3,.45,.45,.55,3)
    strand('locks',sx*5.2,-2.3,-.2,8.2,sx*5,.45,.5,.6,3)

# ---------- УКРАШЕНИЯ ГОЛОВЫ ----------
def moon(cx,cy,z,r):
    st=.3
    for iy in range(-9,10):
        for ix in range(-9,10):
            x=ix*st; y=iy*st
            if math.hypot(x,y)<=r and math.hypot(x-r*.45,y+r*.25)>r*.92:
                box('headglow',cx+x-st/2,cy+y-st/2,z,cx+x+st/2,cy+y+st/2,z+.55,lambda a,b,p,i,j,w,h:cl(GOLDL if p[1]<cy else GOLD,1.04,6))
def chain(part,p0,p1,sag,n):
    for k in range(n+1):
        t=k/n; x=p0[0]+(p1[0]-p0[0])*t; y=p0[1]+(p1[1]-p0[1])*t+math.sin(t*math.pi)*sag; z=p0[2]+(p1[2]-p0[2])*t
        s=.16 if k%2 else .11
        box(part,x-s,y-s,z-s,x+s,y+s,z+s,gold(GOLDL if k%2 else GOLD))
def charm(part,x,y,z):
    box(part,x-.12,y,z-.12,x+.12,y+.5,z+.12,gold()); box(part,x-.35,y+.5,z-.2,x+.35,y+1.2,z+.2,gold(GOLDL),rz=45)
moon(-3.3,-7.4,-5.8,1.75)
chain('head',(-2.4,-8.2,-5.6),(1.2,-9.0,-5.2),1.1,12); chain('head',(-4.3,-6.4,-5.5),(-5.9,-7.0,.5),1.5,14)
chain('dangle',(-3.6,-5.8,-5.5),(-3.6,-2.6,-5.5),0,7); charm('dangle',-3.6,-2.5,-5.5); charm('head',-5.9,-5.6,-2)
moon(1.6,-7.2,5.3,1.4); chain('head',(-4.5,-7.4,5.3),(1,-7.6,5.4),1.3,14); chain('head',(2.4,-7.4,5.4),(4.6,-6.6,5.2),.6,6); charm('head',-4.2,-6.6,5.5)
# бант
def ribbon(a,b,p,i,j,w,h):
    if i==0 or i==w-1: return cl(TEAL2,1.15)
    return cl(TEAL,1.15-.35*b+(.18 if i==w//2 else 0))
for sx in (-1,1):
    box('head',sx*2.4-1.6,-6.1,5.2,sx*2.4+1.6,-4.1,6.3,ribbon,rz=sx*-16)
    box('head',sx*2.6-1.1,-5.5,6.0,sx*2.6+1.1,-4.6,6.5,flat(TEALD),rz=sx*-16)
    box('head',sx*1.2-.75,-4.6,5.5,sx*1.2+.75,1.4+sx*.5,6.1,ribbon,rz=sx*-9)
    box('head',sx*1.9-.75,1.2+sx*.5,5.6,sx*1.9+.75,1.8+sx*.5,6.0,gold(),rz=sx*-9)
box('head',-.9,-5.8,5.3,.9,-4.2,6.8,flat(TEAL2))
for sx in (-1,1): box('head',sx*5.4-.5,-5.8,-.4,sx*5.4+.5,-4.4,1.4,ribbon); box('head',sx*5.5-.3,-4.5,.2,sx*5.5+.3,-.8,1.1,ribbon,rz=sx*-7)

# ---------- ТОРС ----------
def torso(a,b,p,i,j,w,h):
    x,y,z=p; ax=abs(x); front=z<-1.9
    if front and y<3.4:
        if ax<2.7-y*.55: 
            if y>2.2 and ax<.3: return cl(TEAL2)
            return cl(SKIN,1,2)
        if y<4 and ax<3.3-y*.55: return cl(WHITE if (i+j)%2 else C('cfc6c4'),1,2)
    if y<1.2 and ax<3.2: return cl(SKIN,1,2)
    k=1.0
    if front and abs(ax-2.2)<.2: k=1.45
    if front and ax<.7 and y>3.4:
        if int(y*4)%5<2 and ax<.55: return cl(GOLD if ax>.2 else BLACK)
        k=.8
    return cl(BLACK if ax<2.2 else LEATH,k*(1.1-.02*y),3)
box('body',-4,0,-2,4,12,2,torso)
box('body',-1.5,-1.2,-1.4,1.5,1,1.4,flat(SKIN),'nswe',rad=.6)
box('body',-4.15,3.6,-2.3,4.15,9,2.3,torso,'nswe')
for sx in (-1,1):
    box('body',sx*2.1-.3,2.6,-2.55,sx*2.1+.3,9,-2.3,flat(TEALD),rz=sx*7)
    box('body',sx*1.6-.75,2.9,-2.6,sx*1.6+.75,3.9,-2.2,flat(BLACK,1.3),rz=sx*-22)
chain('body',(-1.6,.6,-2.35),(1.6,.6,-2.35),1.3,12); charm('body',0,1.7,-2.4)
box('body',-4.35,8.8,-2.55,4.35,10.3,2.55,flat(LEATH2),'nswe')
box('body',-4.4,10.3,-2.5,4.4,11.3,2.5,flat(LEATH),'nswe',rz=0)
def buckle(part,cx,cy,z,w,h,t=.35):
    for x0,y0,x1,y1 in ((-w,-h,w,-h+t),(-w,h-t,w,h),(-w,-h,-w+t,h),(w-t,-h,w,h),(-.15,-h,.15,.3)):
        box(part,cx+x0,cy+y0,z,cx+x1,cy+y1,z+.45,gold())
buckle('body',0,9.55,-3.0,1.5,1.15)
# компас
def compass(a,b,p,i,j,w,h):
    dx=a*2-1; dy=b*2-1; r=math.hypot(dx,dy)
    if r>1: return None
    if r>.76: return cl(GOLDL if dy<0 else GOLD)
    if r>.66: return cl(GOLDD)
    if abs(dx)*3+abs(dy)<.72 or abs(dy)*3+abs(dx)<.72: return cl(GOLDL)
    if abs(abs(dx)-abs(dy))<.09 and r<.45: return cl(GOLD)
    return cl(TEALD,1.2-.3*r)
for z in (-3.75,-3.55,-3.35): quad('compass',corners(1.2,11.0,z,5.0,14.8,z)['n'],compass,S=10)
for k in range(28):
    an=k/28*math.tau; x=3.1+math.cos(an)*1.95; y=12.9+math.sin(an)*1.95
    box('compass',x-.24,y-.24,-3.9,x+.24,y+.24,-3.3,gold(GOLDL if math.sin(an)<0 else GOLD),rad=.2)
box('compass',2.75,10.4,-3.7,3.45,11.2,-3.2,gold())
chain('body',(.4,10.2,-3.1),(2.9,10.4,-3.4),.9,9); chain('compass',(3.3,10.6,-3.3),(4.9,11.2,-3.3),.5,5)
chain('compass',(3.1,14.9,-3.5),(3.1,16.6,-3.5),0,6); charm('compass',3.1,16.6,-3.5)

# ---------- ПАЛЬТО С ДРАКОНОМ ----------
N=320
dr=Image.new('L',(N,N),0); d=ImageDraw.Draw(dr)
def bpt(pts,t):
    q=list(pts)
    while len(q)>1: q=[(q[i][0]*(1-t)+q[i+1][0]*t,q[i][1]*(1-t)+q[i+1][1]*t) for i in range(len(q)-1)]
    return q[0]
def V(l): return [(x*2,y*2) for x,y in l]
SEG=[([(76,40),(108,38),(116,66),(92,74)],8,9),([(92,74),(66,84),(44,96),(68,110)],9,8),([(68,110),(90,124),(118,110),(104,136)],8,4.5),([(104,136),(94,154),(66,148),(68,132)],4.5,1)]
def bez(pts,r0,r1):
    for k in range(241):
        t=k/240; x,y=bpt(pts,t); rr=r0+(r1-r0)*t; d.ellipse((x-rr,y-rr,x+rr,y+rr),fill=255)
for pts,r0,r1 in SEG:   # гребень
    pts=V(pts)
    for k in range(1,9):
        t=k/9; x,y=bpt(pts,t); x2,y2=bpt(pts,t+.03); L=math.hypot(x2-x,y2-y) or 1; tx,ty=(x2-x)/L,(y2-y)/L; rr=(r0+(r1-r0)*t)*2
        d.polygon([(x+ty*rr*.7-tx*6,y-tx*rr*.7-ty*6),(x+ty*(rr+11)+tx*5,y-tx*(rr+11)+ty*5),(x+ty*rr*.7+tx*9,y-tx*rr*.7+ty*9)],fill=255)
for pts,r0,r1 in SEG: bez(V(pts),r0*2,r1*2)
d.polygon(V([(82,30),(72,26),(62,30),(54,37),(36,39),(34,44),(40,46),(58,44),(52,49),(40,54),(46,57),(60,54),(72,50),(86,46)]),fill=255)
for poly in ([(70,28),(80,14),(96,8),(84,20),(80,30)],[(80,32),(98,22),(112,22),(96,30),(86,40)],[(84,44),(100,48),(108,58),(92,52),(82,50)],[(36,41),(24,36),(20,44),(28,42),(36,45)],[(68,134),(52,126),(56,140),(46,142),(66,146),(72,138)]): d.polygon(V(poly),fill=255)
for leg in ([(100,72),(118,84),(108,96),(120,104)],[(62,92),(42,82),(36,96),(26,86)]):
    bez(V(leg),7,3); cx,cy=V(leg)[-1]
    for ex,ey in ((-14,12),(0,18),(14,10),(16,-6)): d.line((cx,cy,cx+ex,cy+ey),fill=255,width=5)
for w in ([(38,46),(20,50),(14,66),(22,74)],[(46,56),(36,66),(40,76),(32,84)]):
    pts=V(w)
    for k in range(81):
        x,y=bpt(pts,k/80); d.ellipse((x-2,y-2,x+2,y+2),fill=255)
d.ellipse(V([(64,33),(71,39)]),fill=0); d.ellipse(V([(66,35),(69,38)]),fill=255)
d.line(V([(36,43),(58,42)]),fill=110,width=3)
for pts,r0,r1 in SEG:   # чешуя
    pts=V(pts)
    for k in range(1,14):
        t=k/14; x,y=bpt(pts,t); rr=(r0+(r1-r0)*t)*1.3
        if rr<5: continue
        x2,y2=bpt(pts,min(1,t+.02)); an=math.degrees(math.atan2(y2-y,x2-x))
        d.arc((x-rr,y-rr,x+rr,y+rr),an-70,an+70,fill=110,width=2)
def star(s,t,cx,cy,r):
    dx=abs(s-cx); dy=abs(t-cy)*1.3; return (dx<r*.18 and dy<r) or (dy<r*.18 and dx<r)
STARS=[(.14,.3,.03),(.86,.22,.025),(.1,.66,.022),(.9,.58,.035),(.24,.82,.025),(.8,.84,.02),(.2,.12,.018),(.93,.8,.02)]
def cloth(s,t,a,b,pleat,end_b,back=True):
    zig=abs(a*2-1)*.14
    if b>end_b-zig: return None
    edge=end_b-zig-b
    if edge<.045 or .075<edge<.092: return cl(GOLD if edge<.022 else GOLDL,1,6)
    if back:
        gx=int((s-.5)*1.12*N+N*.52); gy=int((t-.22)/.76*N)
        v=dr.getpixel((gx,gy)) if 0<=gx<N and 0<=gy<N else 0
        if v>180: return cl(GOLDL if gy<N*.3 else GOLD,1.12-.18*t,5)
        if v>60: return cl(GOLDD,1,4)
    if any(star(s,t,*q) for q in STARS): return cl(GOLDL)
    base=[TEAL2,TEAL,TEALD,TEAL][int(s*16)%4] if not back else TEAL
    return cl(base,(1.16 if pleat else .9)*(1.1-.35*t),3)
def drape(P,back,end,S=8):
    for off,flip in ((.06,False),(-.06,True)):
        Q=[[[x,y,z+off] for x,y,z in row] for row in P]
        if flip: Q=[row[::-1] for row in Q]
        def pt(a,b,p,i,j,w,h,flip=flip):
            aa=1-a if flip else a
            return cloth(aa,b,aa,b,math.cos(aa*16*math.pi/2)>0,end(aa),back)
        w=round(math.dist(P[-1][0],P[-1][len(P[-1])//2])*2*S) if back else 56
        mesh('tail',Q,pt,w,round(math.dist(P[0][0],P[-1][0])*S))
G=[]
for j in range(11):
    t=j/10
    G.append([[ (4.5-9*s)*(1-t)+(8.2-16.4*s)*t, -.6+12.6*t, .25+1.8*t+math.sin(s*8*math.pi)*.6*t ] for s in [i/32 for i in range(33)]])
drape(G,True,lambda a:1.0-.07*abs(a*2-1))
for sx in (-1,1):
    tp=[(sx*4.5,-.7,.2),(sx*4.75,-1,-1.4),(sx*4.5,-1.2,-2.7),(sx*3.0,-1.4,-2.9)]
    bt=[(sx*8.2,11.4,1.9),(sx*7.6,10,-.9),(sx*6.6,9,-3.6),(sx*3.9,7.2,-4.2)]
    G=[]
    for j in range(9):
        t=j/8; row=[]
        for i in range(13):
            s=i/12*3; k=min(2,int(s)); u=s-k
            q=lerp(lerp(tp[k],tp[k+1],u),lerp(bt[k],bt[k+1],u),t); q[0]+=sx*math.sin(i/12*math.pi*5)*.4*t; row.append(q)
        G.append(row)
    drape(G,False,lambda a:1.0)
chain('tail',(-4.2,-.4,.7),(4.2,-.4,.7),.3,18)

# ---------- РУКИ ----------
for part,x0,out in (('rarm',-2,-1),('larm',-1,1)):
    x1=x0+3; cx=x0+1.5
    box(part,x0,-2,-2,x1,10,2,flat(SKIN,1.0,1.04))
    def sleeve(a,b,p,i,j,w,h):
        if j<2: return cl(GOLD if j==0 else TEALD)
        k=(1.2,1,.8,1)[(i//2)%4]*(1.1-.25*b)
        return cl(TEAL,k,3)
    box(part,x0-.45,1.8,-2.45,x1+.45,3.4,2.45,sleeve)
    box(part,x0-.25,3.4,-2.25,x1+.25,4.6,2.25,flat(BLACK,1.2))
    box(part,x0-.6,4.6,-2.6,x1+.6,5.8,2.6,sleeve)
    box(part,x0-.95,5.8,-2.95,x1+.95,7.2,2.95,sleeve)
    box(part,x0-1.05,7.0,-3.05,x1+1.05,7.45,3.05,gold())
    box(part,x0-.15,8.3,-2.15,x1+.15,9.2,2.15,flat(LEATH))
    box(part,x0-.3,3.6,-2.45,x1+.3,4.2,2.45,flat(LEATH2))
    buckle(part,cx,3.9,-2.75,.65,.55,.22)
    ox=cx+out*2.0
    box(part,ox-.45,1.9,-.6,ox+.45,3.1,.6,gold(GOLDL),rz=45)

# ---------- НОГИ ----------
for part,off in (('rleg',0),('lleg',1)):
    def leg(a,b,p,i,j,w,h):
        x,y,z=p; o=x*(1 if off else -1)
        if y<1.8: return cl(BLACK,1.1)
        if 1.8+off*1.2<=y<4.6+off*1.2 and o>-1.4+off*.6: return cl(SKIN,1.02-.02*y,2)
        k=1.3 if abs(x)<.3 and z<-1.9 and int(y*2)%2 else 1
        return cl(BLACK,k*(1.25 if i%5==0 else 1),3)
    box(part,-2,0,-2,2,12,2,leg)
    box(part,-2.25,1.2,-2.25,2.25,2.0,2.25,flat(BLACK,1.3))
    box(part,-2.2,3.0+off*1.2,-2.2,2.2,3.5+off*1.2,2.2,flat(LEATH2)); buckle(part,(1 if off else -1)*1.0,3.25+off*1.2,-2.6,.6,.55,.2)
    s=5.4+off*.5
    box(part,-2.35,s-.5,-2.4,2.35,s,2.35,flat(LEATH2,1.15))
    box(part,-2.2,s,-2.25,2.2,12,2.2,flat(BLACK,1.15))
    for y in (s+.7,9.0):
        box(part,-2.45,y,-2.5,2.45,y+1.0,2.45,flat(LEATH)); buckle(part,0,y+.5,-2.9,.75,.65,.2)
    box(part,-2.45,10.4,-2.6,2.45,10.9,2.45,flat(LEATH2))
    box(part,-2.5,10.9,-3.3,2.5,12.0,2.5,flat(C('241a1b'),1.1))
    box(part,-2.55,11.7,-3.35,2.55,12.1,2.55,flat(BLACK,.7))

# ---------- КОТИК (сидит рядом, когда стоишь) ----------
CG=C('77727a'); CW=C('e8e3e2'); CD=C('55505a'); CP=C('d8989c')
def fur(c):
    def p(a,b,q,i,j,w,h): return cl(c,(1.12-.22*b)*(.93 if (i*3+j*5)%7==0 else 1),5)
    return p
CX=10.0
box('cat',CX-2.3,19.2,-.6,CX+2.3,24,3.6,fur(CG)); box('cat',CX-1.6,19.8,-1.0,CX+1.6,23.2,0,fur(CW))
for sx in (-1,1):
    box('cat',CX+sx*1.0-.7,22.6,-1.9,CX+sx*1.0+.7,24,-.4,fur(CW))
    box('cat',CX+sx*2.3-.8,21.5,1.2,CX+sx*2.3+.8,24,3.8,fur(CD))
    box('cat',CX+sx*1.8-.9,13.3,-.7,CX+sx*1.8+.9,14.8,.5,fur(CD))
    box('cat',CX+sx*1.8-.45,12.6,-.6,CX+sx*1.8+.45,13.4,.4,fur(CD))
    box('cat',CX+sx*1.8-.4,13.7,-.78,CX+sx*1.8+.4,14.8,-.72,flat(CP),'n')
kf=Image.new('RGBA',(40,32),CG+(255,)); d=ImageDraw.Draw(kf)
d.polygon([(20,6),(9,31),(31,31)],fill=CW+(255,)); d.ellipse((8,19,32,36),fill=CW+(255,))
for x0 in (7,25): d.line([(x0,16),(x0+4,13),(x0+8,16)],fill=INK,width=2)
d.polygon([(18,21),(22,21),(20,23)],fill=CP+(255,)); d.line([(16,26),(18,27),(20,24),(22,27),(24,26)],fill=INK)
for x in (3,32): d.ellipse((x,20,x+5,23),fill=CP+(255,))
for x in (15,20,25): d.line((x,1,x,6),fill=CD+(255,),width=2)
box('cat',CX-2.6,14.4,-1.4,CX+2.6,19.4,2.0,fur(CG),'sweud')
box('cat',CX-2.6,14.4,-1.4,CX+2.6,19.4,2.0,img_paint(kf),'n',S=8)
box('cat',CX-2.0,19.0,-1.1,CX+2.0,19.8,2.4,flat(TEAL2)); box('cat',CX-.5,19.5,-1.5,CX+.5,20.6,-1.0,gold(GOLDL))
for k,(x,y,z) in enumerate([(2.2,22.8,3.4),(3.0,22.4,2.6),(3.4,22.0,1.4),(3.4,21.4,.4),(3.2,20.4,.1)]):
    box('cat',CX+x-.65,y,z-.65,CX+x+.65,y+1.2,z+.65,fur(CD if k%2 else CG))

# голова чуть крупнее, как на референсе
def waist(v):
    return [v[0]*(1-.11*math.sin(math.pi*max(0,min(1,(v[1]-2.5)/9)))),v[1],v[2]]
quads=[(p,n,[(waist(v),uv) for v,uv in vs] if p=='body' else vs) for p,n,vs in quads]
quads=[(p,n,[([c*1.08 for c in v],uv) for v,uv in vs] if p in('iris','dangle') or p.startswith(('head','lid_')) else vs) for p,n,vs in quads]
atlas.save(f'{A}/textures/entity/girl.png')
with open(f'{A}/model/girl.txt','w') as o:
    for part,ns,vs in quads:
        o.write(part+''.join(f' {p[0]:.3f} {p[1]:.3f} {p[2]:.3f} {uv[0]:.6f} {uv[1]:.6f} {n[0]:.3f} {n[1]:.3f} {n[2]:.3f}' for (p,uv),n in zip(vs,ns))+'\n')
ic=Image.new('RGBA',(32,32))
for y in range(32):
    for x in range(32):
        if math.hypot(x-15.5,y-16)<13 and math.hypot(x-21,y-12)>10.5: ic.putpixel((x,y),cl(GOLDL if y<16 else GOLD,1,5))
d=ImageDraw.Draw(ic); d.polygon([(21,7),(23,11),(27,13),(23,15),(21,19),(19,15),(15,13),(19,11)],fill=C('7fc0bd')+(255,))
ic.save(f'{A}/textures/item/kisya.png')
print(len(quads),'quads, atlas rows',cur[1]+cur[2])

# ---------- превью ----------
import numpy as np
PIV={'tail':(0,11,2.4),'rarm':(-5,2.5,0),'larm':(5,2.5,0),'rleg':(-1.9,12,0),'lleg':(1.9,12,0)}
T=np.array(atlas)
def sample(n,d):
    f=max(0,min(1,d))*len(n); k=min(len(n)-1,int(f)); a=n[k-1] if k else 0; return a+(n[k]-a)*(f-k)
def deform(part,v,ph):
    x,y,z=v
    if ph is None: return v
    hz,cz=ph
    if part=='hair': o=sample(hz,y/11); return [x,y-.03*o*o,z+o]
    if part=='tail': o=sample(cz,(y+.6)/12.6); return [x,y-.04*o*o,z+o]
    return v
def view(yaw,pitch=7,sc=17,W=400,H=660,ss=2,cyv=5.6,lid=None,look=(0,0),cat=False,cxv=0,ph=None,legs=0):
    W2,H2,sc2=W*ss,H*ss,sc*ss
    cy,sy=math.cos(math.radians(yaw)),math.sin(math.radians(yaw)); cp,sp=math.cos(math.radians(pitch)),math.sin(math.radians(pitch))
    t=np.linspace(0,1,H2)[:,None,None]; img=(np.array([48,46,68])-t*np.array([20,20,28]))*np.ones((H2,W2,3))
    zb=np.full((H2,W2),1e9)
    def rot(x,y,z):
        x,z=x*cy+z*sy,-x*sy+z*cy; y,z=y*cp+z*sp,-y*sp+z*cp; return x,y,z
    for part,ns,vs in quads:
        if part.startswith('lid_') and part!='lid_'+str(lid): continue
        if part=='cat' and not cat: continue
        c=[]
        for (p,uv),n in zip(vs,ns):
            p=deform(part,p,ph)
            if part=='iris': p=[p[0]+look[0],p[1]+look[1],p[2]]
            if part in('rleg','lleg'):
                a=legs*(1 if part=='rleg' else -1); p=[p[0],p[1]*math.cos(a)-p[2]*math.sin(a),p[1]*math.sin(a)+p[2]*math.cos(a)]
            x,y,z=rot(*[p[k]+PIV.get(part,(0,0,0))[k] for k in range(3)])
            rn=rot(*n)
            if rn[2]>0: rn=[-q for q in rn]
            sh=1.08 if part in('headglow','iris') or part.startswith('lid_') else max(.55,min(1.14,.66-.45*rn[2]-.22*rn[1]-.16*rn[0]))
            if part=='head' and n[2]<-.95: sh=1.06
            c.append((W2/2+(x-cxv)*sc2,H2/2+(y-cyv)*sc2,z,uv[0]*AW,uv[1]*AW,sh))
        c=np.array(c)
        for tri in (c[[0,1,2]],c[[0,2,3]]):
            o,a,b=tri
            det=(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
            if abs(det)<1e-6: continue
            x0,x1=max(0,int(tri[:,0].min())),min(W2,int(tri[:,0].max())+1); y0,y1=max(0,int(tri[:,1].min())),min(H2,int(tri[:,1].max())+1)
            if x0>=x1 or y0>=y1: continue
            X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5); dx,dy=X-o[0],Y-o[1]
            s=(dx*(b[1]-o[1])-dy*(b[0]-o[0]))/det; u=((a[0]-o[0])*dy-(a[1]-o[1])*dx)/det
            m=(s>=-1e-4)&(u>=-1e-4)&(s+u<=1.0001)
            if not m.any(): continue
            V=o+s[m][:,None]*(a-o)+u[m][:,None]*(b-o)
            yy,xx=np.nonzero(m); yy+=y0; xx+=x0
            col=T[np.clip(V[:,4].astype(int),0,AW-1),np.clip(V[:,3].astype(int),0,AW-1)]
            keep=(col[:,3]>0)&(V[:,2]<zb[yy,xx])
            yy,xx=yy[keep],xx[keep]; zb[yy,xx]=V[keep,2]; img[yy,xx]=np.minimum(255,col[keep,:3]*V[keep,5:6])
    return Image.fromarray(img.astype(np.uint8)).resize((W,H),Image.LANCZOS)
sheet=Image.new('RGB',(2040,660))
sheet.paste(view(0,cat=True,W=440,cxv=2.5),(0,0))
for k,a in enumerate((-32,90,180,0)): sheet.paste(view(a),(440+k*400,0))
sheet.save('preview.png')
view(0,0,48,480,460,2,-3.6).save('face.png')
# бег и остановка: пружины как в Physics.java
hz,hv,cz,cv=[0]*4,[0]*4,[0]*4,[0]*4; fr=[]
for tick in range(48):
    run=tick<28
    for n,v,amp in ((hz,hv,4.5),(cz,cv,6.5)):
        for i in range(4):
            tg=(amp if run else 0)*((i+1)/4)**1.3
            v[i]=v[i]*.76+(tg-n[i])*(.2-.03*i); n[i]=max(0,n[i]+v[i])
    if tick%2==0: fr.append(view(72,5,15,420,480,1,7,cxv=1,ph=(hz[:],cz[:]),legs=math.sin(tick*.66)*.7 if run else 0))
fr[0].save('physics.gif',save_all=True,append_images=fr[1:],duration=100,loop=0)
