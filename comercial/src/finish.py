"""Acabado y codificación: EXR -> etalonaje -> 4K -> H.264 + AAC. uso: finish.py cuadros/ audio.wav salida.mp4 [ancho] [crf]"""
import sys,os,subprocess,numpy as np,cv2,multiprocessing as mp
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from post import look,read
D,AU,OUT=sys.argv[1:4]; W=int(sys.argv[4]) if len(sys.argv)>4 else 3840; CRF=sys.argv[5] if len(sys.argv)>5 else '17'; H=W*9//16; s=W/3840
HITS={26:.5,64:1,100:1.1,140:.8,180:.8,200:.8,220:.8,260:.8,300:.8,330:.8,370:.8,410:.8,450:1,480:1,536:1.3,550:.6,560:.6,570:.6,580:.6,590:.6,600:.6,610:.6,620:.8,660:1.4,680:.9}
SWEEP={100:(.5,1,.25),115:(.9,.35,1),160:(1,.6,.7),220:(1,.35,.8),240:(.4,.6,1),260:(.8,.95,1),300:(.25,.6,1),330:(1,.55,.2),350:(1,.6,.25),370:(1,.8,.5),410:(1,.6,.7),550:(.5,1,.25),580:(1,.3,.8),600:(1,.55,.2),620:(.5,1,.25)}   # RGB del barrido
def frame(f):
    cv2.setNumThreads(1); p=f'{D}/{f:04d}.exr'
    if not os.path.exists(p): return np.zeros((H,W,3),np.uint8).tobytes()
    x=read(p); g=1.
    if f<7: g=0
    if 646<=f<654: g=max(0,1-(f-645)/6.)**1.5                       # corte de luces antes del logotipo
    fl=sum(a*np.exp(-(f-h)*1.1) for h,a in HITS.items() if 0<=f-h<6); x=x*(g*(1+.34*fl))
    y=look(x,f); h,w=y.shape[:2]
    for c,col in SWEEP.items():                                       # barrido de luz diagonal
        k=f-c
        if -3<=k<=4:
            u=(k+3.5)/8; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); q=xx/w+.28*yy/h-(-.25+1.75*u); e=np.exp(-(q/.055)**2)*.95+np.exp(-(q/.26)**2)*.38; e*=np.sin(np.pi*u)**.6
            y=1-(1-y)*(1-np.clip(e[...,None]*np.array(col[::-1],np.float32),0,1))
    z=1+sum(.045*a*np.exp(-(f-t)*.55) for t,a in HITS.items() if 0<=f-t<10); sh=sum(a*np.exp(-(f-t)*.5) for t,a in HITS.items() if 0<=f-t<9 and t not in(680,)); r=np.random.default_rng(f)
    dx,dy=r.normal(0,1,2)*7*sh*s; S=W/w*z; M=np.float32([[S,0,W/2-w/2*S+dx],[0,S,H/2-h/2*S+dy]]); y=cv2.warpAffine(y.astype(np.float32),M,(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REFLECT)
    y+=.45*(y-cv2.GaussianBlur(y,(0,0),2.6*s))
    ca=1+.0011*(1+1.5*min(sh,1.2))                                    # aberración cromática leve
    for c,k in ((2,ca),(0,2-ca)): y[...,c]=cv2.warpAffine(y[...,c],np.float32([[k,0,W/2*(1-k)],[0,k,H/2*(1-k)]]),(W,H),borderMode=cv2.BORDER_REFLECT)
    n=cv2.resize(r.normal(0,1,(H//2,W//2)).astype(np.float32),(W,H),interpolation=cv2.INTER_LINEAR); l=y.mean(-1); y+=(n*.016*(np.clip(l,0,1)*(1.15-np.clip(l,0,1))*2.6+.03*(g>0)))[...,None]
    return (np.clip(y,0,1)*255+r.random((H,W,1))).clip(0,255).astype(np.uint8).tobytes()
if __name__=='__main__':
    enc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-','-i',AU,'-af','volume=-4.6dB,alimiter=limit=0.80:level=false','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf',CRF,'-maxrate','45M','-bufsize','60M','-profile:v','high','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','320k','-movflags','+faststart','-t','30',OUT],stdin=subprocess.PIPE)
    with mp.Pool(int(os.environ.get('JOBS',4))) as P:
        for b in P.imap(frame,range(720),chunksize=2): enc.stdin.write(b)
    enc.stdin.close(); sys.exit(enc.wait())
