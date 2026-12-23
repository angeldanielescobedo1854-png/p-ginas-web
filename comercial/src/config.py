import os
BASE=os.environ.get('SPOT_BASE','/tmp/claude-0/s/392183274867/scratchpad')
MODELS=os.environ.get('SPOT_MODELS','/home/user/chamikacsa/3d-tesla-workshop/public')
ASSETS=BASE+'/assets'
FPS=24
FRAMES=720
FONT=ASSETS+'/font/mont900.ttf'
# nombre: (t_inicio, t_fin)
SHOTS={
 's1' :(0.75,4.0),
 's2a':(4.0,4.75),'s2b':(4.75,5.5),'s2c':(5.5,6.25),'s2d':(6.25,7.0),'s2e':(7.0,9.0),
 's3a':(9.0,10.25),'s3b':(10.25,11.25),'s3c':(11.25,12.0),'s3d':(12.0,13.0),'s3e':(13.0,15.0),
 's4a':(15.0,15.75),'s4b':(15.75,16.75),'s4c':(16.75,17.5),'s4d':(17.5,18.25),'s4e':(18.25,21.0),
 's5a':(21.0,23.5),'s5b':(23.5,26.5),
}
