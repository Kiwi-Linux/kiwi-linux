#!/usr/bin/env python3
# Regenerates files/usr/share/kiwi/fastfetch/kiwi.txt (kiwi slice; $1 rim, $2 flesh, $3 seeds, $4 core).
# Usage: tools/fastfetch-logo.py > files/usr/share/kiwi/fastfetch/kiwi.txt
import math
W,H=38,19
cx,cy=(W-1)/2,(H-1)/2
rx,ry=W/2-0.5,H/2-0.25
grid=[[(" ",None)]*W for _ in range(H)]
for y in range(H):
    for x in range(W):
        dx=(x-cx)/rx; dy=(y-cy)/ry; r=math.hypot(dx,dy)
        if r>1.0: continue
        if r>0.86: grid[y][x]=("#",1)
        elif r<0.26: grid[y][x]=("@",4)
        else:
            ang=math.degrees(math.atan2(-dy,dx))%360
            d=(ang+22.5)%180
            ch="-" if d<45 else "/" if d<90 else "|" if d<135 else "\\"
            grid[y][x]=(ch if r>0.36 else ":",2)
for k in range(12):
    a=math.radians(k*30+15)
    x=round(cx+0.56*rx*math.cos(a)); y=round(cy-0.56*ry*math.sin(a))
    grid[y][x]=("O",3)
out=[]
for row in grid:
    line="";cur=None
    for ch,c in row:
        if c and c!=cur: line+=f"${c}"; cur=c
        line+=ch
    out.append(line.rstrip())
print("\n".join(out))
