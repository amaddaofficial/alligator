"""새 그래픽판 그림 굽기: python3 bake.py [이름...] (먼저 cut.py로 cut/*.png를 만든다. 필요: potracer, opencv, Pillow, playwright)"""
import hd,cv2,numpy as np,glob,os,base64,json,sys,re
from PIL import Image
from playwright.sync_api import sync_playwright
import cutdefs
A=hd.A; os.makedirs(A+'hd',exist_ok=True)
NAME={'dragon_s':'dragonS','dragon_b':'dragonB','yong_s':'yongS','yong_b':'yongB'}
# 1) classic sprites for the new drawings (same grey-pencil PNG style as the old ones)
for id in cutdefs.C:
    im=cv2.imread(f'cut/{id}.png',-1); h,w=im.shape[:2]; z=min(1,0.42*max(1,min(1.8,360/max(h,w)))); z=min(z,300/max(h,w))
    im=cv2.resize(im,None,fx=z,fy=z,interpolation=cv2.INTER_AREA); im[...,3]=np.where(im[...,3]>110,255,0); im[im[...,3]==0]=0
    Image.fromarray(np.dstack([im[...,0],im[...,3]]),'LA').save(A+f'sprites/{NAME.get(id,id)}.png',optimize=True)
src={}
for f in glob.glob(A+'sprites/*.png'): src[os.path.basename(f)[:-4]]=f
for f in glob.glob(A+'bosses/*.png'): src[os.path.basename(f)[:-4]]=f
for id in cutdefs.C: src[NAME.get(id,id)]=f'cut/{id}.png'
src.pop('title_hand',None)
t=open(A+'../src/game.template.html').read()
elem=dict(re.findall(r"spr:'(\w+)'[^\n]*?elem:'(.)",t))
SH={'불':(255,214,190),'물':(196,222,246),'나':(206,232,196),'돌':(226,214,196)}
def finish(rgba,name,boss):   # 종이 인형: 납작한 도화지 + 가위로 오린 흰 테두리 + 두께 한 줄. 음영은 넣지 않는다
    a=rgba[...,3].astype(np.float32)/255; H,W=a.shape
    sil=(a>0.5).astype(np.uint8); ow=5 if not boss else 7
    big=cv2.dilate(sil,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*ow+1,2*ow+1)))
    cs,_=cv2.findContours(big,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cutm=np.zeros((H,W),np.uint8)   # 가위질: 곡선을 짧은 직선으로
    for c in cs:
        p=cv2.approxPolyDP(c,1.5 if not boss else 2.2,True); cv2.fillPoly(cutm,[p],1,lineType=cv2.LINE_8)
    big=np.maximum(cutm,cv2.dilate(sil,np.ones((3,3),np.uint8)))
    sm=lambda m:np.clip((cv2.GaussianBlur(m.astype(np.float32),(0,0),0.9)-.3)*2.5,0,1)
    top=sm(big); M=np.float32([[1,0,2],[0,1,3]]); th=sm(cv2.warpAffine(big,M,(W,H)))
    col=rgba[...,:3].astype(np.float32)/255; paper=np.array([1,.992,.965],np.float32); edge=np.array([.70,.63,.55],np.float32)
    face=(col*paper)*a[...,None]+paper*(1-a[...,None]); A=np.maximum(top,th)
    out=face*top[...,None]+edge*(1-top[...,None]); return np.dstack([out*255,A*255]).clip(0,255).astype(np.uint8)
only=sys.argv[1:]
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(); tot=0
    for n,f in sorted(src.items()):
        if only and n not in only: continue
        boss=n.startswith('boss_'); im=cv2.imread(f,-1)
        if im.ndim==2: im=cv2.cvtColor(im,cv2.COLOR_GRAY2BGRA)
        h,w=im.shape[:2]; M=620 if boss else (420 if w/h>1.7 else 330)
        if n in('huge','castle','mountain','mecha','pyramid','mall'): M=520
        z=M/max(h,w); w2,h2=round(w*z),round(h*z); pad=11
        if n=='colored':
            r=Image.open(f).convert('RGBA').resize((w2,h2),Image.LANCZOS); r=np.array(r)
        else:
            s=hd.svg(im); s=s.replace('<svg ',f'<svg preserveAspectRatio="none" ',1)
            s=re.sub(r'width="\d+" height="\d+"',f'width="{w2}" height="{h2}"',s,1)
            d=g.evaluate("""async([s,w,h])=>{const i=new Image();i.src='data:image/svg+xml;base64,'+btoa(s);await i.decode();const c=document.createElement('canvas');c.width=w;c.height=h;c.getContext('2d').drawImage(i,0,0,w,h);return c.toDataURL('image/png')}""",[s,w2,h2])
            r=cv2.imdecode(np.frombuffer(base64.b64decode(d.split(',')[1]),np.uint8),-1); r=cv2.cvtColor(r,cv2.COLOR_BGRA2RGBA)
        r=cv2.copyMakeBorder(r,pad,pad,pad,pad,cv2.BORDER_CONSTANT,value=(0,0,0,0)); o=finish(r,n,boss)
        Image.fromarray(o).save(A+f'hd/{n}.webp',quality=72,alpha_quality=80,method=6); tot+=os.path.getsize(A+f'hd/{n}.webp')
    b.close(); print('KB',tot//1024,len(src))
