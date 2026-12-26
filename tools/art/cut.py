"""사진(A~D.png)에서 cutdefs.py에 적은 자리의 그림을 잘라 cut/*.png로 저장한다"""
import cv2, numpy as np, sys
from cutdefs import V,C,O
P={k:cv2.imread(f'/home/claude/{k}.png',0) for k in 'ABCD'}
# background-normalised darkness, whole photo
DK={}
for k,g in P.items():
    s=cv2.resize(g,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA)
    bg=cv2.morphologyEx(s,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
    bg=cv2.GaussianBlur(bg,(0,0),6); bg=cv2.resize(bg,(g.shape[1],g.shape[0]),interpolation=cv2.INTER_LINEAR)
    DK[k]=np.clip(1-g.astype(np.float32)/np.maximum(bg,1),0,1)
UP=4
def cut(id,lo=0.13,hi=0.26,gap=5):
    v,inc,exc=C[id]; ph,ox,oy,s=V[v]; T=lambda p:np.array([[x/s+ox,y/s+oy] for x,y in p],np.float32)
    inc=T(inc); x0,y0=np.floor(inc.min(0)).astype(int)-2; x1,y1=np.ceil(inc.max(0)).astype(int)+2
    dk=DK[ph]; H,W=dk.shape; x0=max(0,x0);y0=max(0,y0);x1=min(W,x1);y1=min(H,y1)
    d=cv2.resize(dk[y0:y1,x0:x1],None,fx=UP,fy=UP,interpolation=cv2.INTER_CUBIC); d=cv2.GaussianBlur(d,(0,0),1.6)
    m=np.zeros(d.shape,np.uint8); f=lambda p:np.round((p-[x0,y0])*UP).astype(np.int32)
    cv2.fillPoly(m,[f(inc)],1)
    for e in exc: cv2.fillPoly(m,[f(T(e))],0)
    d=d*m
    lowm=(d>lo).astype(np.uint8); n,lab,st,_=cv2.connectedComponentsWithStats(lowm,connectivity=8)
    strong=np.bincount(lab[d>hi],minlength=n)
    edge=cv2.morphologyEx(m,cv2.MORPH_GRADIENT,np.ones((5,5),np.uint8))>0
    edge[:3]=edge[-3:]=True; edge[:,:3]=edge[:,-3:]=True
    te=np.bincount(lab[edge&(lowm>0)],minlength=n)
    big=st[1:,4].max(); keep=np.zeros(n,bool)
    for i in range(1,n):
        a=st[i,4]
        if strong[i]<25 or a<60: continue
        if te[i]>0 and a<big*0.35: continue      # frame line / neighbouring text cut by the polygon
        keep[i]=True
    ink=keep[lab]
    d=np.where(ink,d,0)
    # silhouette
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*gap+1,2*gap+1))
    cl=cv2.copyMakeBorder(ink.astype(np.uint8),20,20,20,20,cv2.BORDER_CONSTANT); c2=cv2.dilate(cl,k)
    ff=c2.copy(); mm=np.zeros((ff.shape[0]+2,ff.shape[1]+2),np.uint8); cv2.floodFill(ff,mm,(0,0),2)
    sil=(ff!=2).astype(np.uint8); sil=cv2.erode(sil,k); sil=np.maximum(sil,cl)[20:-20,20:-20]
    if id in('life','star','dragon_b','hole'):       # finish outlines the pencil left open
        ring=cv2.morphologyEx(sil,cv2.MORPH_GRADIENT,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))&sil
        near=cv2.dilate(((d>0.12)&ink).astype(np.uint8),np.ones((7,7),np.uint8))
        r=cv2.GaussianBlur((ring&(1-near)).astype(np.float32),(0,0),1.2); d=np.maximum(d,r*0.4)
    ys,xs=np.where(sil>0); p=6; a,b,c,e=max(0,ys.min()-p),ys.max()+p,max(0,xs.min()-p),xs.max()+p
    return d[a:b,c:e],sil[a:b,c:e],ink[a:b,c:e]
def tone(d):  # darkness -> grey line, contrast stretched to each drawing's own pencil pressure
    v=d[d>0.12]; top=float(np.clip(np.percentile(v,70),0.2,0.46)); lo=min(0.09,top*0.3)
    return np.clip((d-lo)/(top-lo),0,1)
if __name__=='__main__':
    ids=sys.argv[1:] or list(C); cells=[]
    for id in ids:
        d,s,ink=cut(id,**O.get(id,{})); t=tone(d); g=(255-t*238).astype(np.uint8); rgba=np.dstack([g,g,g,s*255])
        cv2.imwrite(f'cut/{id}.png',rgba); cells.append((id,rgba))
    c=230;Wc=8; im=np.full(((len(cells)+Wc-1)//Wc*c,Wc*c,3),(200,225,190),np.uint8)
    for i,(id,r) in enumerate(cells):
        q=min((c-10)/r.shape[1],(c-28)/r.shape[0]); r=cv2.resize(r,None,fx=q,fy=q,interpolation=cv2.INTER_AREA); x,y=i%Wc*c+4,i//Wc*c+4
        a=r[...,3:]/255.; im[y:y+r.shape[0],x:x+r.shape[1]]=(r[...,:3]*a+im[y:y+r.shape[0],x:x+r.shape[1]]*(1-a)); cv2.putText(im,id,(x,y+c-12),0,.5,(0,0,200),1)
    cv2.imwrite('cutsheet.png',im); print(len(cells))
