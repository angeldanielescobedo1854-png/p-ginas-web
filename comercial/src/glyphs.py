from PIL import Image,ImageDraw,ImageFont
from config import FONT
_F={}
def font(px):
    if px not in _F: _F[px]=ImageFont.truetype(FONT,px)
    return _F[px]
PX=1000
def cap_px(): 
    b=font(PX).getbbox('H',anchor='ls'); return -b[1]
def layout(tx,track=-.012):
    """devuelve letras: ch, x0 (m, borde izq. de la celda), z0 (línea base), escala m/px, índice"""
    f=font(PX);c=cap_px();m=tx['cap']/c
    L=tx['lines'];H=len(L)*tx['cap']+(len(L)-1)*tx['gap']
    widths=[];rows=[]
    for s in L:
        x=0;row=[]
        for j,ch in enumerate(s):
            row.append((ch,x))
            adv=f.getlength(s[j:j+2])-f.getlength(s[j+1:j+2]) if j+1<len(s) else f.getlength(ch)
            x+=adv+track*PX
        rows.append(row);widths.append((x-track*PX)*m)
    out=[];i=0
    for r,(row,w) in enumerate(zip(rows,widths)):
        z=(len(L)-1-r)*(tx['cap']+tx['gap'])
        for ch,x in row:
            if ch!=' ': out.append(dict(ch=ch,x=x*m-w/2,z=z,m=m,i=i))
            i+=1
    return out,max(widths),H
def mask(ch,px=PX,pad=None):
    f=font(px);b=f.getbbox(ch,anchor='ls');pad=pad if pad is not None else max(4,px//50)
    W=b[2]-b[0]+2*pad;H=b[3]-b[1]+2*pad
    im=Image.new('L',(W,H),0);ImageDraw.Draw(im).text((pad-b[0],pad-b[1]),ch,font=f,fill=255,anchor='ls')
    # rect en px relativo a (celda, línea base), z hacia arriba
    return im,(b[0]-pad,-(b[3]+pad),b[2]+pad,-(b[1]-pad))
