import os,sys,OpenEXR
import cv2,numpy as np
d,out,cols=sys.argv[1],sys.argv[2],int(sys.argv[3]); T=[]
for f in sys.argv[4:]:
    p=f'{d}/{int(f):04d}.exr'; i=OpenEXR.File(p).channels()['RGBA'].pixels.astype(np.float32)[...,[2,1,0,3]] if os.path.exists(p) else None
    if i is None: print('falta',f); i=np.zeros((270,480,4),np.float32)
    c=i[...,:3]; a=i[...,3:] if i.shape[2]==4 else 1; c=c+(1-a)*.18; c=np.clip((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0,1)**(1/2.2)
    c=(cv2.resize(c.astype(np.float32),(480,270))*255).astype(np.uint8); cv2.putText(c,str(f),(6,18),0,.5,(255,255,255),1); T.append(c)
while len(T)%cols: T.append(T[0]*0)
cv2.imwrite(out,np.vstack([np.hstack(T[i:i+cols]) for i in range(0,len(T),cols)]))
