import cv2, numpy as np, potrace, glob, os, sys, json
import pathlib
A=str(pathlib.Path(__file__).resolve().parents[2]/'assets')+'/'
def path(mask,S,turd=12,alpha=1.15,opt=0.5):
    bm=potrace.Bitmap(~mask.astype(bool)); pl=bm.trace(turdsize=turd,alphamax=alpha,opticurve=True,opttolerance=opt)
    f=lambda p:f"{p.x*S:.1f} {p.y*S:.1f}".replace('.0','')
    o=[]
    for c in pl:
        o.append('M'+f(c.start_point))
        for s in c.segments:
            o.append(('L'+f(s.c)+'L'+f(s.end_point)) if s.is_corner else ('C'+f(s.c1)+' '+f(s.c2)+' '+f(s.end_point)))
        o.append('Z')
    return ''.join(o)
def kmeans(px,k):
    px=px.astype(np.float32); _,l,c=cv2.kmeans(px,k,None,(3,20,1.0),3,cv2.KMEANS_PP_CENTERS); return l.ravel(),c
def svg(rgba,H=300,blur=1.0):
    h,w=rgba.shape[:2]; target=max(420,min(900,520 if max(h,w)<1000 else 700)); z=target/max(h,w)
    pad=6; rgba=cv2.copyMakeBorder(rgba,pad,pad,pad,pad,cv2.BORDER_CONSTANT,value=(0,0,0,0))
    a=rgba[...,3].astype(np.float32)/255; bgr=rgba[...,:3].astype(np.float32)*a[...,None]+255*(1-a[...,None])
    it=cv2.INTER_CUBIC if z>1 else cv2.INTER_AREA
    a=cv2.resize(a,None,fx=z,fy=z,interpolation=it); bgr=np.clip(cv2.resize(bgr,None,fx=z,fy=z,interpolation=it),0,255)
    sg=blur*max(0.8,min(2.6,z*0.55)); a=cv2.GaussianBlur(a,(0,0),sg*1.2); g=cv2.GaussianBlur(bgr,(0,0),sg)
    lum=g@np.array([.114,.587,.299],np.float32); mx=bgr.max(2); mn=bgr.min(2); sat=cv2.GaussianBlur((mx-mn),(0,0),sg)
    S=1; out=[]
    sil=a>0.5
    out.append(f'<path fill="#fff" d="{path(sil,S)}"/>')
    colored=(sat>40)&sil; layers=0
    if colored.sum()>120:
        px=g[colored]; k=4 if colored.mean()>.05 else 2; l,c=kmeans(px,k); lab=np.full(sil.shape,-1); lab[colored]=l
        order=np.argsort([-(l==i).sum() for i in range(k)])
        for i in order:
            m=cv2.dilate((lab==i).astype(np.uint8),np.ones((3,3),np.uint8)); 
            if m.sum()<60: continue
            b,gg,r=c[i]; 
            if max(b,gg,r)<70: continue
            out.append(f'<path fill="#{int(r):02x}{int(gg):02x}{int(b):02x}" d="{path(m>0,S,20)}"/>'); layers+=1
    neutral=~(sat>46)
    mid=(lum<176)&sil&neutral; ink=(lum<112)&sil&(neutral|(lum<60))
    out.append(f'<path fill="#a3a2a0" d="{path(mid,S,16)}"/>'); out.append(f'<path fill="#1c1b1e" d="{path(ink,S,10)}"/>')
    H_,W_=sil.shape
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W_}" height="{H_}" viewBox="0 0 {W_} {H_}">'+''.join(out)+'</svg>'
