import cv2,numpy as np,sys
sys.path.insert(0,'scripts')
src=cv2.imread('assets/sky/kloofendal_48d_partly_cloudy.jpg').astype(np.float32)[...,::-1]
H,W=4096,8192; ref=cv2.imread('work/ref.png')[...,::-1].astype(np.float32)
el=(H/2-np.arange(H)-.5)/H*180
col=np.array([np.median(ref[y:y+3,235:420].reshape(-1,3),0) for y in range(0,215,3)]); ce=8+np.degrees(np.arctan((308.5-np.arange(0,215,3)-1)/1067))
top=col[0]; print(col[::12],ce[::12])
E_=np.array([-90,0,6,*ce[::-1],40,90]); 
C_=np.array([[120,150,120],[186,212,236],[165,200,234],*col[::-1],[22,104,205],[12,72,165]],np.float32)
from scipy.ndimage import gaussian_filter1d
base=np.stack([np.interp(el,E_,C_[:,k]) for k in range(3)],-1); base=gaussian_filter1d(base,40,axis=0)
out=np.repeat(base[:,None],W,1).astype(np.float32)
def alpha(s):
    r=(s[...,0]+4)/(s[...,2]+4); a=np.clip((r-.60)/(.86-.60),0,1); return a*a*(3-2*a)
def ccol(s):
    l=s.mean(-1,keepdims=True); l=np.clip((l-150)/(243-150),0,1)**1.25
    return np.array([158,180,210])*(1-l)+np.array([254,253,251])*l
def put(sx0,sx1,sy0,sy1,az,elv,anchor,scale=1,flip=False,op=1.):
    """pega un recorte; anchor=(px,py) de la fuente que cae en (az,el)"""
    s=src[sy0:sy1,sx0:sx1]; a=alpha(s); c=ccol(s); h,w=a.shape
    fx=np.minimum(np.arange(w),np.arange(w)[::-1])/60.; fy=np.minimum(np.arange(h),np.arange(h)[::-1]*1.0)/50.
    a=a*np.clip(fx,0,1)[None]*np.clip(fy,0,1)[:,None]*op; ax,ay=anchor[0]-sx0,anchor[1]-sy0
    if flip: a,c,ax=a[:,::-1],c[:,::-1],w-ax
    a=cv2.resize(a.astype(np.float32),None,fx=scale,fy=scale,interpolation=3); c=cv2.resize(c.astype(np.float32),(a.shape[1],a.shape[0]),interpolation=3); ax*=scale;ay*=scale; h,w=a.shape
    X=int(W/2+az/360*W-ax); Y=int(H/2-elv/180*H-ay); xi=(X+np.arange(w))%W; yi=Y+np.arange(h); ok=(yi>=0)&(yi<H); 
    a=np.clip(a,0,1)[ok][...,None]; ix=np.ix_(yi[ok],xi); out[ix]=out[ix]*(1-a)+c[ok]*a
# banda baja de cumulos de fondo (cielo real), girada para dejar libre el encuadre final
lo=src[640:2048]; a=alpha(lo); c=ccol(lo); eb=el[640:2048]
a=a*np.interp(eb,[-1,1.5,7,40,50],[0,.12,1,1,0])[:,None]
roll=int(W*.5-1500)            # azimut 0 <- zona limpia
a=np.roll(a,roll,1); c=np.roll(c,roll,1)
azs=(np.arange(W)+.5)/W*360-180; a=a*(1-np.exp(-(azs/19)**8)*np.clip((eb-3)/2,0,1)[:,None])
out[640:2048]=out[640:2048]*(1-a[...,None])+c*a[...,None]
# nubes de la composicion de referencia
put(2880,3560,1180,1640,-19.2,17.6,(3180,1200),1.12)
put(2880,3560,1180,1640,-20.5,11.0,(3180,1200),.8,True)
put(2880,3560,1180,1640,18.8,13.6,(3180,1200),1.0,True)
put(1360,2300,1240,1560,13.5,5.4,(1470,1400),.8)
# version ampliada: por encima de 31 grados conserva las nubes reales hasta el cenit (arranque mirando al cielo)
hi=np.roll(src,roll,1); a2=alpha(hi)[...,None]; c2=ccol(hi); a2=a2*(1-np.clip((np.abs(azs-150)*-1+45)/15,0,1))[None,:,None]
full=base[:,None]*(1-a2)+c2*a2; k=np.clip((el-30.5)/4,0,1)[:,None,None]; k=k*k*(3-2*k); out2=out*(1-k)+full*k
g=np.clip((3-el)/5,0,1)[:,None,None]*.5*(el>-1)[:,None,None]
out=np.clip(out+np.random.RandomState(0).normal(0,.6,out.shape[:2])[...,None],0,255)
out[H//2+60:]=np.array([70,105,40])   # rebote verde bajo el horizonte
# precompensa el 'toe' del tonemapper (Khronos PBR Neutral) para que el cielo salga con su color real
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); inv=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.clip(c,0,None)**(1/2.4)-.055)
q=lin(out/255); mn=q.min(-1,keepdims=True); add=np.where(mn<.04,np.sqrt(np.maximum(mn,0)/6.25)-mn,.04); q=np.clip(inv(q+add),0,1)*255
cv2.imwrite('work/sky.png',np.round(q[...,::-1]).astype(np.uint8))
h_=H//2-int(29/180*H); m2=out2[:h_]+np.random.RandomState(0).normal(0,.6,out2.shape[:2])[:h_,:,None]; m2=lin(np.clip(m2,0,255)/255); mn=m2.min(-1,keepdims=True); m2=np.clip(inv(m2+np.where(mn<.04,np.sqrt(np.maximum(mn,0)/6.25)-mn,.04)),0,1)*255
q2=q.copy(); q2[:h_]=m2; cv2.imwrite('work/sky2.png',np.round(q2[...,::-1]).astype(np.uint8))
# vista previa del encuadre final
import geo
v,u=np.mgrid[0:617,0:600]; d=(u[...,None]-300)/geo.F*geo.R-(v[...,None]-308.5)/geo.F*geo.UP+geo.FW
az=np.degrees(np.arctan2(d[...,0],d[...,1])); e=np.degrees(np.arctan2(d[...,2],np.hypot(d[...,0],d[...,1])))
p=cv2.remap(out.astype(np.float32),((az+180)/360*W).astype(np.float32),((90-e)/180*H).astype(np.float32),1)
cv2.imwrite('work/skyprev.png',np.hstack([p,ref])[...,::-1]); cv2.imwrite('work/skypano.png',cv2.resize(out[1000:2100,...,::-1],(2048,275)))
