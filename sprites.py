"""Pixel-art cast, drawn in code."""
from PIL import Image,ImageDraw
import numpy as np
R=(214,40,48);RD=(160,24,40);RL=(240,84,80);W=(250,250,246);WS=(206,216,230);K=(38,30,44);G=(255,204,64);GD=(204,140,36)
S=(246,190,152);SD=(222,150,118);B=(156,98,58);BD=(116,68,42);BL=(196,140,92);OUT=(36,18,34);HS_=(214,158,120);HD_=(178,120,88)
def new(w,h):
    i=Image.new('RGBA',(w,h));d=ImageDraw.Draw(i);d.fontmode='1';return i,d
def outline(i):
    a=np.array(i);m=a[...,3]>0;p=np.pad(m,1);o=(p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:])&~m
    a[o]=(*OUT,255);return Image.fromarray(a)
def head(d,x,y,blink=False,side=0):
    # x,y = centre of face
    d.ellipse((x-7,y-6,x+7,y+7),fill=S)
    d.ellipse((x-9,y+1,x+9,y+17),fill=W); d.rectangle((x-9,y-5,x-7,y+8),fill=W); d.rectangle((x+7,y-5,x+9,y+8),fill=WS)
    d.polygon([(x+2,y+17),(x+9,y+9),(x+8,y+14)],fill=WS); d.point([(x-3,y+11),(x-2,y+12),(x+3,y+10),(x+2,y+13),(x-5,y+8)],fill=WS)
    d.rectangle((x-5,y+3,x+5,y+4),fill=W); d.point([(x-6,y+5),(x+6,y+5)],fill=W)
    d.rectangle((x-1+side,y+5,x+1+side,y+6),fill=(176,60,60))
    e=side
    for ex in (-4,3):
        if blink: d.line((x+ex+e,y,x+ex+1+e,y),fill=K)
        else: d.rectangle((x+ex+e,y-1,x+ex+1+e,y+1),fill=K); d.point((x+ex+e,y-1),fill=W)
    d.line((x-5+e,y-3,x-2+e,y-3),fill=W); d.line((x+2+e,y-3,x+5+e,y-3),fill=W)
    d.rectangle((x-1+e,y+1,x+1+e,y+3),fill=(236,128,110)); d.point((x-6,y+2),fill=(240,150,130)); d.point((x+6,y+2),fill=(240,150,130))
    d.polygon([(x-8,y-6),(x-5,y-14),(x+1,y-18),(x+8,y-15),(x+13,y-8),(x+11,y-6),(x+8,y-10),(x+8,y-6)],fill=R)
    d.polygon([(x+3,y-7),(x+4,y-13),(x+8,y-10),(x+8,y-6)],fill=RD); d.line((x-4,y-13,x,y-16),fill=RL)
    d.ellipse((x+10,y-8,x+15,y-3),fill=W); d.point((x+14,y-4),fill=WS)
    d.rounded_rectangle((x-10,y-8,x+10,y-4),2,fill=W); d.line((x-8,y-4,x+9,y-4),fill=WS)
def limb(d,pts,c,w):
    d.line(pts,fill=c,width=w)
    for p in pts: d.ellipse((p[0]-w//2,p[1]-w//2,p[0]+w//2,p[1]+w//2),fill=c)
def santa(arm=0,blink=False):
    i,d=new(68,76); x=32
    for s in (-1,1):
        c=x+s*7; d.rectangle((c-5,56,c+4,64),fill=R if s<0 else RD); d.rectangle((c-5,63,c+4,65),fill=W)
        d.rounded_rectangle((c-6-(s<0),66,c+5+(s>0),73),2,fill=K); d.line((c-4,68,c-1,68),fill=(90,80,104))
    limb(d,[(x-13,38),(x-19,46),(x-18,53)],R,7); d.rectangle((x-22,52,x-14,54),fill=W); d.ellipse((x-22,54,x-14,61),fill=K)
    d.ellipse((x-17,30,x+17,62),fill=R); d.pieslice((x-17,30,x+17,62),-70,70,fill=RD); d.ellipse((x-15,31,x+11,60),fill=R)
    d.rectangle((x-2,34,x+2,60),fill=W); d.rectangle((x-16,48,x+16,52),fill=K); d.rectangle((x-4,47,x+4,53),fill=G); d.rectangle((x-2,49,x+2,51),fill=K)
    d.rounded_rectangle((x-16,58,x+16,62),2,fill=W); d.line((x-8,62,x+15,62),fill=WS); d.line((x-11,38,x-8,35),fill=RL)
    head(d,x,24,blink)
    P=[[(x+13,38),(x+19,46),(x+18,53)],[(x+13,38),(x+23,38),(x+26,30)],[(x+13,38),(x+26,33),(x+17,20)]][arm]
    limb(d,P,RD,7); 
    if arm==0: d.rectangle((x+14,52,x+22,54),fill=W); d.ellipse((x+14,54,x+22,61),fill=K)
    if arm==1: d.rectangle((x+22,26,x+30,28),fill=W); d.ellipse((x+22,18,x+30,26),fill=K)
    if arm==2:
        d.polygon([(x+13,24),(x+20,18),(x+23,21),(x+16,27)],fill=W); d.polygon([(x+8,17),(x+13,12),(x+21,16),(x+15,23)],fill=K); d.line((x+10,16,x+14,14),fill=(90,80,104))
    return outline(i)
def deer(f=0,red=False,lift=0):
    i,d=new(60,52); L=[[(16,34,8,42),(20,35,14,45),(34,34,42,42),(37,33,47,38)],[(16,34,14,45),(20,35,21,46),(34,34,33,45),(37,33,39,45)],[(16,34,20,43),(20,35,27,42),(34,34,27,43),(37,33,33,44)],[(16,34,12,44),(20,35,16,46),(34,34,38,44),(37,33,44,42)]][f]
    for n,l in enumerate(L):
        c=BD if n%2==0 else B; d.line(l,fill=c,width=4); d.rectangle((l[2]-1,l[3]-1,l[2]+2,l[3]+2),fill=K)
    d.ellipse((9,20,41,37),fill=B); d.ellipse((13,29,37,37),fill=BL); d.ellipse((5,19,12,26),fill=W)
    d.polygon([(30,24),(39,10),(46,13),(41,32)],fill=B); d.line((36,30,41,16),fill=BD)
    d.ellipse((37,5,50,17),fill=B); d.rounded_rectangle((44,9,56,17),3,fill=BL); d.ellipse((33,6,40,11),fill=BD)
    d.rectangle((45,8,46,10),fill=K); d.point((45,8),fill=W)
    c=(236,48,48) if red else K; d.ellipse((53,8,58,13),fill=c); 
    if red: d.point((55,9),fill=W)
    A=(226,190,130)
    d.line([(41,6),(38,0),(33,0)],fill=A,width=2); d.line([(39,3),(35,4)],fill=A); d.line([(44,5),(45,0),(49,0)],fill=A,width=2); d.line((45,3,48,3),fill=A)
    d.line((34,22,42,27),fill=R,width=3); d.rectangle((38,26,40,28),fill=G); d.rectangle((20,20,25,34),fill=R); d.line((20,20,20,34),fill=G)
    return outline(i)
def sleigh():
    i,d=new(84,70)
    d.ellipse((4,14,34,48),fill=(150,104,62)); d.ellipse((8,18,24,40),fill=(178,130,80)); d.rectangle((15,10,24,16),fill=(150,104,62)); d.line((13,16,27,16),fill=G,width=2)
    d.rectangle((26,16,34,24),fill=(60,160,110)); d.line((30,16,30,24),fill=G)
    d.ellipse((34,30,60,58),fill=R); limb(d,[(52,38),(60,42),(67,40)],RD,6); d.ellipse((66,36,72,42),fill=K); d.rectangle((62,37,65,43),fill=W)
    head(d,47,22,side=2)
    d.polygon([(0,30),(6,28),(12,40),(34,44),(58,44),(66,38),(76,34),(81,38),(76,44),(74,54),(66,60),(12,60),(5,52)],fill=R)
    d.polygon([(5,52),(12,60),(66,60),(74,54),(72,52),(12,52)],fill=RD); d.line([(0,30),(6,28),(12,40),(34,44),(58,44),(66,38),(76,34),(81,38)],fill=G,width=2)
    for k in range(18,66,12): d.polygon([(k,47),(k+3,50),(k,53),(k-3,50)],fill=G)
    for k in (18,58): d.line((k,60,k-2,66),fill=GD,width=2)
    d.line([(4,66),(72,66),(79,62),(80,57)],fill=G,width=2)
    return outline(i)
def hat():
    i,d=new(44,30); d.polygon([(8,22),(12,10),(20,3),(30,6),(38,16),(36,18),(30,13),(33,22)],fill=R); d.polygon([(23,22),(25,10),(30,13),(33,22)],fill=RD); d.line((14,10,19,6),fill=RL,width=1)
    d.ellipse((34,15,41,22),fill=W); d.rounded_rectangle((4,20,36,27),3,fill=W); d.line((7,27,34,27),fill=WS); return outline(i)
def phone():
    i,d=new(26,26); d.ellipse((1,1,24,24),fill=(64,200,120)); d.line([(7,8),(9,14),(12,17),(18,19)],fill=W,width=3); d.rectangle((6,6,10,10),fill=W); d.rectangle((16,16,20,20),fill=W); return outline(i)

