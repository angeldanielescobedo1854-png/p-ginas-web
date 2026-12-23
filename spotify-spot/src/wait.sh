# termina al llegar a N fotogramas o si algún proceso de render muere
cd /tmp/claude-0/s/286039422077/scratchpad/w
while :; do n=$(ls out/fin/????.exr | wc -l); [ $n -ge $1 ] && break; p=$(pgrep -fc "render.py final"); [ $p -lt 1 ] && break; sleep 10; done
echo "$n fotogramas"; grep -hE "Error|Traceback" out/fA.txt out/fB.txt; tail -n 1 out/fA.txt; tail -n 1 out/fB.txt
