import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
ref=cv2.imread('work/ref.png'); z=lambda x,y:(60+x/6,200+y/6)
SW,SH=2048,1318; S=SW/2048
# lienzo de la ilustracion, rectificado desde la referencia
cx0,cy0,cx1,cy1=150,128,1590,1262
src=np.float32([z(456,276),z(1294,334),z(1382,832),z(508,814)])
aw,ah=cx1-cx0,cy1-cy0
big=cv2.resize(ref,None,fx=8,fy=8,interpolation=cv2.INTER_LANCZOS4)
M=cv2.getPerspectiveTransform(src*8+3.5,np.float32([[0,0],[aw,0],[aw,ah],[0,ah]]))
art=cv2.warpPerspective(big,M,(aw,ah),flags=cv2.INTER_CUBIC)
for _ in range(3): art=cv2.bilateralFilter(art,15,22,9)
f=art.astype(np.float32); 
for s,a in((14,.9),(5,.7)): f=f+a*(f-cv2.GaussianBlur(f,(0,0),s))
# hebras finas de seda siguiendo el flujo de color
g=cv2.GaussianBlur(cv2.cvtColor(np.clip(f,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32),(0,0),12)
gx,gy=cv2.Sobel(g,5,1,0),cv2.Sobel(g,5,0,1); n=np.hypot(gx,gy)+1e-3; tx,ty=-gy/n,gx/n
rs=np.random.RandomState(1); nz=cv2.GaussianBlur(rs.randn(ah,aw).astype(np.float32),(0,0),1.6); X,Y=np.meshgrid(np.arange(aw,dtype=np.float32),np.arange(ah,dtype=np.float32)); acc=0
for sgn in(1,-1):
    x,y=X.copy(),Y.copy()
    for i in range(28):
        acc=acc+cv2.remap(nz,x,y,1,borderMode=2); x+=sgn*2*cv2.remap(tx,x,y,1,borderMode=2).astype(np.float32); y+=sgn*2*cv2.remap(ty,x,y,1,borderMode=2).astype(np.float32)
acc=acc/acc.std(); sat=f.max(2)/255; pass
art=np.clip(f,0,255).astype(np.uint8)
im=Image.new('RGB',(SW,SH),(58,60,66)); d=ImageDraw.Draw(im)
fp='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
try: fo=ImageFont.truetype(fp,17); fs=ImageFont.truetype(fp,14)
except OSError: fo=fs=ImageFont.load_default(17)
im.paste(Image.fromarray(art[...,::-1]),(cx0,cy0))
d.rectangle([0,0,SW,34],fill=(74,76,82)); d.rectangle([0,34,SW,92],fill=(66,68,74)); d.rectangle([cx0,92,cx1,cy0-1],fill=(50,52,57)); d.line([0,92,SW,92],fill=(40,41,45),width=2)
d.rounded_rectangle([14,8,34,27],4,fill=(120,170,240))
x=54
for t in['Archivo','Edición','Imagen','Capa','Texto','Selección','Filtro','3D','Vista','Ventana','Ayuda']: d.text((x,8),t,fill=(215,217,222),font=fo); x+=d.textlength(t,font=fo)+24
r=np.random.RandomState(3); x=24
for i in range(26):
    c=(200,202,207); y=63; k=i%5
    if k==0:d.ellipse([x-9,y-9,x+9,y+9],outline=c,width=3)
    elif k==1:d.rectangle([x-9,y-8,x+9,y+8],outline=c,width=3)
    elif k==2:d.line([x-9,y+8,x+9,y-8],fill=c,width=4)
    elif k==3:d.rounded_rectangle([x-20,y-12,x+26,y+12],5,fill=(46,47,52),outline=(95,97,103)); d.text((x-12,y-9),str(r.randint(10,99)),fill=c,font=fs)
    else: d.polygon([(x-8,y+8),(x,y-9),(x+8,y+8)],fill=c)
    x+=44+(k==3)*22
for i in range(3): d.ellipse([SW-150+i*46,54,SW-130+i*46,74],outline=(210,212,216),width=3)
d.rounded_rectangle([cx0+6,96,cx0+330,126],4,fill=(70,72,78)); d.text((cx0+18,101),'seda-abstracta.psd @ 66,7%',fill=(220,222,226),font=fs)
# herramientas
d.rectangle([0,94,cx0-1,SH],fill=(62,64,70)); d.line([72,94,72,SH],fill=(48,49,54),width=2)
for c0 in(38,112):
    for i in range(18):
        y=140+i*46; c=(205,207,212); k=(i*3+c0)%6
        if c0==38 and i>9: break
        if k==0:d.line([c0-10,y+10,c0+10,y-10],fill=c,width=5)
        elif k==1:d.rectangle([c0-10,y-9,c0+10,y+9],outline=c,width=3)
        elif k==2:d.ellipse([c0-10,y-10,c0+10,y+10],outline=c,width=3)
        elif k==3:d.polygon([(c0-7,y-11),(c0+9,y+3),(c0,y+4),(c0-6,y+12)],fill=c)
        elif k==4:d.line([c0,y-10,c0,y+10],fill=c,width=4);d.line([c0-9,y-10,c0+9,y-10],fill=c,width=4)
        else:d.arc([c0-10,y-10,c0+10,y+10],20,300,fill=c,width=4)
d.rectangle([108,990,136,1018],fill=(250,250,250)); d.rectangle([92,972,122,1002],fill=(225,120,215),outline=(240,240,240),width=2)
# panel derecho
px=cx1+14; pw=SW-px-12
d.rectangle([cx1,94,SW,SH],fill=(62,64,70)); d.rectangle([cx1,94,SW,860],fill=(74,76,82)); d.line([cx1,94,cx1,SH],fill=(42,43,47),width=4)
d.text((px+10,104),'Color',fill=(235,236,240),font=fo); d.text((px+90,104),'Muestras',fill=(170,172,178),font=fo); d.text((px+200,104),'Degradados',fill=(170,172,178),font=fo)
cxw,cyw,R1,R0=px+pw//2,330,172,140
yy,xx=np.mgrid[cyw-180:cyw+180,cxw-180:cxw+180]; ang=(np.degrees(np.arctan2(-(yy-cyw),xx-cxw))+20)%360
hsv=np.stack([ang/2,np.full_like(ang,190),np.full_like(ang,250)],-1).astype(np.uint8); ring=cv2.cvtColor(hsv,cv2.COLOR_HSV2RGB)
rr=np.hypot(xx-cxw,yy-cyw); a=np.clip(R1-rr,0,1)*np.clip(rr-R0,0,1); arr=np.array(im).astype(np.float32); sl=(slice(cyw-180,cyw+180),slice(cxw-180,cxw+180)); arr[sl]=arr[sl]*(1-a[...,None])+ring*a[...,None]
q=92; s,v=np.meshgrid(np.linspace(0,1,2*q),np.linspace(1,0,2*q)); sq=np.stack([v*(1-s*0+0*s),v*(1-s),v*(1-s)],-1)*225; arr[cyw-q:cyw+q,cxw-q:cxw+q]=sq
def grad(x0,y0,w,h,cols):
    t=np.linspace(0,len(cols)-1,w); c=np.array(cols,float); i=np.minimum(t.astype(int),len(cols)-2); arr[y0:y0+h,x0:x0+w]=(c[i]*(1-(t-i))[:,None]+c[i+1]*(t-i)[:,None])[None]
grad(px+70,560,pw-140,20,[(70,60,170),(220,80,200),(255,235,250)]); grad(px+70,606,pw-140,20,[(60,60,90),(200,70,190),(255,150,220)]); grad(px+70,652,pw-140,20,[(40,40,50),(230,90,190),(255,255,255)])
im=Image.fromarray(np.clip(arr,0,255).astype(np.uint8)); d=ImageDraw.Draw(im)
for i,t in enumerate('HSB'): d.text((px+36,560+46*i),t,fill=(225,226,230),font=fo); d.text((px+pw-54,560+46*i),['291','68','92'][i],fill=(225,226,230),font=fo)
d.line([px,694,SW-12,694],fill=(50,51,56),width=3)
d.text((px+10,700),'Capas',fill=(235,236,240),font=fo)
for i,(c,n) in enumerate([((60,140,235),'Brillo'),((40,110,210),'Seda azul'),((90,150,230),'Fondo')]):
    y=728+44*i; d.rectangle([px+30,y,px+pw-10,y+38],fill=(38,92,150) if i==1 else (68,96,130)); d.rectangle([px+40,y+4,px+92,y+34],fill=(235,238,245)); d.rectangle([px+58,y+4,px+92,y+34],fill=c); d.text((px+108,y+9),n,fill=(240,240,245),font=fo); d.ellipse([px+6,y+12,px+20,y+26],outline=(215,216,220),width=3)
d.rectangle([0,1264,SW,SH],fill=(56,58,64)); d.text((24,1282),'66,7 %    Doc: 48,2 M / 212 M',fill=(205,207,212),font=fo)
for i in range(7): x=cx1+60+i*56; d.rounded_rectangle([x-11,1280,x+11,1302],4,outline=(215,216,220),width=3)
a=np.asarray(im).astype(np.float32)/255; a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4); mn=a.min(-1,keepdims=True); a=a+np.where(mn<.04,np.sqrt(np.maximum(mn,0)/6.25)-mn,.04)
a=np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055); Image.fromarray(np.round(np.clip(a,0,1)*255).astype(np.uint8)).save('work/screen.png')
im.resize((1024,659)).save('work/screen_s.png')
