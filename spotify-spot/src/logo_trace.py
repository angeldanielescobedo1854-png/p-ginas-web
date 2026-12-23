# Contornos del logotipo a partir del archivo aportado por el usuario
import sys,numpy as np,cv2
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter1d as g1
from skimage.measure import find_contours
im=Image.open(sys.argv[1]).convert('RGBA'); print(im.size); bg=Image.new('RGBA',im.size,(255,255,255,255)); bg.alpha_composite(im); a=np.asarray(bg)[...,:3].astype(np.float32)
K=6; a=cv2.resize(a,None,fx=K,fy=K,interpolation=cv2.INTER_CUBIC); a=cv2.GaussianBlur(a,(0,0),K*.45)
dark=a.max(-1)<118                      # arcos
solid=(a.min(-1)<140)                   # disco completo
n,l,st,_=cv2.connectedComponentsWithStats(dark.astype(np.uint8)); ids=[i for i in range(1,n) if st[i,4]>2000*1]; ids.sort(key=lambda i:st[i,1]); print('arcos',len(ids),[tuple(st[i]) for i in ids])
ys,xs=np.nonzero(solid); cx,cy=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2; R=((xs.max()-xs.min())+(ys.max()-ys.min()))/4; print('centro',cx/K,cy/K,'radio',R/K)
g=[np.median(a[int(cy+R*.8),int(cx)-40:int(cx)+40],0)]; print('verde',g)
out={}
for j,i in enumerate(ids):
    m=l==i; sd=edt(~m)-edt(m)
    for nm,off in(('hole',.012),('inlay',-.016)):   # en radios
        c=max(find_contours(sd,off*R),key=len); s=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]; t=np.linspace(0,s[-1],241)[:-1]; p=np.stack([np.interp(t,s,c[:,1]),np.interp(t,s,c[:,0])],1); p=g1(p,1.2,axis=0,mode='wrap'); out[f'{nm}{j}']=np.stack([(p[:,0]-cx)/R,-(p[:,1]-cy)/R],1)
np.savez('assets/logo.npz',**out)
c=np.nonzero(l[:,int(cx)]==ids[0])[0]; print('ranura superior z=',-((c.min()+c.max())/2-cy)/R,'grosor',(c.max()-c.min())/R)
