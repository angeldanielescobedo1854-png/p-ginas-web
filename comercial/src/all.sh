# all.sh salida modo   (modo: anim | final)
P=${SPOT_BASE:-/tmp/claude-0/s/392183274867/scratchpad}; cd "$(dirname "$0")"
for x in s1 s5b s2a s2b s2c s2d s2e s4e s4a s4b s4c s4d s3a s3b s3c s3d s3e s5a; do
 if [ $2 = anim ]; then o="--w 480 --spp 6 --thr .1 --step 2"; else
  case $x in s1|s5b) o="--w 1920 --spp 26 --thr .03";; s2*) o="--w 1920 --spp 20 --thr .04";; s4e) o="--w 1920 --spp 18 --thr .04";; s4*) o="--w 1600 --spp 18 --thr .04";; *) o="--w 1536 --spp 12 --thr .04";; esac; fi
 $P/v/bin/python render.py $x $o --out $1 2>&1 | grep -E "FRAME|DONE|Error|line "
done; echo ALLDONE
