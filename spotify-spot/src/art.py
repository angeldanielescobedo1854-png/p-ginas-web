# Portadas abstractas originales, interfaz del móvil y texturas de ventanas
import numpy as np, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
S=640; K=2; N=S*K
G=(30,215,96)
pal=[((255,70,90),(255,190,60),(40,10,60)),((90,40,255),(255,80,200),(255,235,220)),((0,200,190),(10,20,60),(255,240,90)),((255,120,20),(20,20,30),(255,220,190)),
(G,(8,24,16),(230,255,120)),((240,235,220),(230,40,60),(20,20,20)),((20,60,255),(120,230,255),(255,90,60)),((255,90,170),(80,0,80),(255,220,60)),
((10,10,14),G,(255,255,255)),((255,210,0),(255,60,40),(30,0,60)),((130,255,210),(40,40,200),(255,120,160)),((200,170,255),(60,20,120),(255,170,40))]
def grad(a,b,ang):
    y,x=np.mgrid[0:N,0:N]/N; t=np.clip((x-.5)*math.cos(ang)+(y-.5)*math.sin(ang)+.5,0,1)[...,None]
    return Image.fromarray((np.array(a)*(1-t)+np.array(b)*t).astype(np.uint8))
def cover(i):
    R=random.Random(i*7+3); a,b,c=pal[i]; im=grad(a,tuple(int(.55*x+.45*y) for x,y in zip(a,b)),R.random()*6.28); d=ImageDraw.Draw(im); k=i%6
    if k==0:
        for r in range(9,0,-1): q=r*N*.07; d.ellipse([N*.5-q,N*.62-q,N*.5+q,N*.62+q],fill=b if r%2 else c)
        d.rectangle([0,N*.62,N,N],fill=c)
        for j in range(7): y=N*(.66+.05*j); d.rectangle([0,y,N,y+N*.012*(j+1)*.5],fill=b)
    elif k==1:
        for j in range(26):
            x0=j*N/26; pts=[(x0+math.sin(t*.09+j*.35)*N*.09,t*N/60) for t in range(-2,64)]; d.line(pts,fill=b if j%2 else c,width=int(N*.018))
    elif k==2:
        for j in range(5):
            for l in range(5):
                x,y=j*N/5,l*N/5; q=N/5; m=R.randrange(4); col=R.choice([b,c]); 
                if m<3: d.pieslice([x-(q if m==1 else 0),y-(q if m==2 else 0),x+q+(q if m!=1 else 0),y+q+(q if m!=2 else 0)],(90 if m==1 else 0) if m!=1 else 270,360,fill=col)
                else: d.ellipse([x+q*.2,y+q*.2,x+q*.8,y+q*.8],fill=col)
    elif k==3:
        d.ellipse([N*.18,N*.14,N*.82,N*.78],fill=c); d.polygon([(0,N),(N*.38,N*.42),(N*.62,N*.72),(N*.78,N*.52),(N,N*.85),(N,N)],fill=b)
        for j in range(5): d.rectangle([N*.18,N*(.2+j*.075),N*.82,N*(.2+j*.075)+N*.006*(j+1)],fill=a)
    elif k==4:
        for j in range(15): h=N*(.12+.7*abs(math.sin(j*.9)*math.cos(j*.37))); x=N*(.08+j*.058); d.rounded_rectangle([x,N/2-h/2,x+N*.038,N/2+h/2],N*.019,fill=c if j%4 else b)
    else:
        for j in range(12,0,-1): q=N*.06*j; an=j*.26; pts=[(N/2+q*math.cos(an+m*2.0944),N*.52+q*math.sin(an+m*2.0944)) for m in range(3)]; d.polygon(pts,fill=(b,c,a)[j%3])
    im=im.resize((S,S),Image.LANCZOS); n=np.array(im).astype(float)+np.random.default_rng(i).normal(0,5,(S,S,1)); im=Image.fromarray(np.clip(n,0,255).astype(np.uint8)); im.save(f'assets/cover{i}.png'); return im
C=[cover(i) for i in range(12)]
W,HH=1080,2280; ui=Image.new('RGB',(W,HH),(10,12,11)); g=grad((20,120,66),(10,12,11),math.pi/2).resize((W,1300)); ui.paste(g,(0,0)); d=ImageDraw.Draw(ui)
F=lambda n,s:ImageFont.truetype(f'fonts/Archivo{n}.ttf',s)
d.text((70,120),'Your mix',font=F('Norm',92),fill='white'); 
for i,(x,w) in enumerate(((70,190),(280,250),(550,210))): d.rounded_rectangle([x,260,x+w,336],38,fill=G if i==0 else (44,52,48)); d.rounded_rectangle([x+45,290,x+w-45,306],8,fill=(8,20,12) if i==0 else (190,200,195))
def rc(im,sz,r): 
    m=Image.new('L',(sz,sz),0); ImageDraw.Draw(m).rounded_rectangle([0,0,sz,sz],r,fill=255); return im.resize((sz,sz),Image.LANCZOS),m
p,m=rc(C[4],940,40); ui.paste(p,(70,390),m)
d.text((70,1370),'Neon Hours',font=F('Norm',78),fill='white'); d.text((70,1465),'Lumen Drift',font=ImageFont.truetype('fonts/ArchivoNorm.ttf',44),fill=(170,185,176))
d.ellipse([930,1385,1010,1465],fill=G); d.line([(952,1427),(966,1441),(990,1411)],fill=(8,20,12),width=10)
R=random.Random(4)
for j in range(63): h=14+80*abs(math.sin(j*.33)*math.cos(j*.12))+R.random()*18; x=70+j*15; d.rounded_rectangle([x,1610-h/2,x+8,1610+h/2],4,fill=G if j<26 else (92,104,98))
cy=1800; d.ellipse([440,cy-100,640,cy+100],fill='white'); d.rounded_rectangle([500,cy-42,526,cy+42],6,fill=(8,12,10)); d.rounded_rectangle([554,cy-42,580,cy+42],6,fill=(8,12,10))
for s,x in((-1,280),(1,800)): d.polygon([(x-s*36,cy-42),(x-s*36,cy+42),(x+s*28,cy)],fill='white'); d.rounded_rectangle([x+s*32-6,cy-42,x+s*32+6,cy+42],4,fill='white')
for i,k in enumerate((0,1,6,3)): p,m=rc(C[k],220,22); ui.paste(p,(70+i*240,1990),m)
ui.save('assets/ui.png')
# ventanas (emisión), 32x32 celdas
r=np.random.default_rng(5); T=1024; w=np.zeros((T,T,3),np.float32); cs=np.array([[1,.62,.28],[1,.8,.5],[.25,.75,1],[1,.18,.6],[.5,.3,1],[.75,.9,1]])
for i in range(32):
    for j in range(32):
        if r.random()<.42:
            c=cs[r.choice(6,p=[.3,.2,.18,.12,.08,.12])]*r.uniform(.25,1); y,x=i*32,j*32; w[y+7:y+25,x+5:x+27]=c; 
            if r.random()<.5: w[y+7:y+25,x+15:x+17]*=.1
            if r.random()<.4: w[y+7:y+7+r.integers(3,12),x+5:x+27]*=.35
Image.fromarray((np.clip(w,0,1)**(1/2.2)*255).astype(np.uint8)).save('assets/win.png')
sh=Image.new('RGB',(4*320,3*320)); [sh.paste(c.resize((320,320)),((i%4)*320,(i//4)*320)) for i,c in enumerate(C)]; u=ui.resize((455,960)); s2=Image.new('RGB',(1280+455,960)); s2.paste(sh,(0,0)); s2.paste(u,(1280,0)); s2.save('out/art.jpg')
print('art ok')
