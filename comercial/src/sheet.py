"""hoja de contacto rápida con el mismo tonemapping que el final"""
import sys,os,glob; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'; import cv2,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from post import look,read
d,out,cols=sys.argv[1],sys.argv[2],int(sys.argv[3]); r=[int(x) for x in sys.argv[4].split('-')] if len(sys.argv)>4 else (0,9999)
ims=[]
for p in sorted(glob.glob(d+'/[0-9]*.exr')):
    f=int(os.path.basename(p)[:4])
    if not r[0]<=f<r[1]: continue
    im=(look(read(p),f)*255).astype(np.uint8); im=cv2.resize(im,(640,360)); cv2.putText(im,str(f),(8,24),0,.8,(255,255,255),2); ims.append(im)
while len(ims)%cols: ims.append(ims[0]*0)
cv2.imwrite(out,np.vstack([np.hstack(ims[i:i+cols]) for i in range(0,len(ims),cols)]),[1,90])
