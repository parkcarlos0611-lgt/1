# Trial sheet (docs/systems/129): photograph | current bumper | Blender bumper | lines on the photograph.
#   python3 tools/blender/trial_sheet.py <gate dir: current> <gate dir: bumperF=blender> <out.png> [texture.png]   (both dirs drawn plain and with form)
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
A=sys.argv[1]; B=sys.argv[2]; OUT=sys.argv[3]; BG=(206,202,192)
F=ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',22)
def lab(im,t):
    o=Image.new('RGB',(im.width,im.height+32),BG); o.paste(im,(0,32)); ImageDraw.Draw(o).text((8,3),t,fill=(25,25,25),font=F); return o
def cut(path,size,crop,W):
    r=Image.open(path).convert('RGB'); k=r.width/size[0]; return r.crop(tuple(round(v*k) for v in crop)).resize((W,round((crop[3]-crop[1])*W/(crop[2]-crop[0]))),Image.LANCZOS)
def over(pc,rc):
    g=np.array(rc.convert('L')).astype(float); e=(np.abs(np.diff(g,axis=1,prepend=g[:,:1]))+np.abs(np.diff(g,axis=0,prepend=g[:1])))>40; a=np.array(pc).astype(float); a[e]=[255,225,0]; return Image.fromarray(a.astype('uint8'))
W=760; rows=[]
p=Image.open('docs/reference/bnr33/photo_front34_silver_museum.jpg').convert('RGB'); crop=(150,330,820,640); pc=cut('docs/reference/bnr33/photo_front34_silver_museum.jpg',p.size,crop,W)
a=cut(A+'/v4_museum.png',p.size,crop,W); b=cut(B+'/v4_museum.png',p.size,crop,W)
rows.append([lab(pc,'박물관 사진'),lab(a,'지금의 v4 범퍼 (TypeScript 정점 목록)'),lab(b,'Blender 범퍼 (같은 카메라)')])
rows.append([lab(over(pc,b),'Blender 범퍼의 선(노랑)을 사진 위에'),lab(cut(A+'/v4form_museum.png',p.size,crop,W),'v4: 연속 음영'),lab(cut(B+'/v4form_museum.png',p.size,crop,W),'Blender: 연속 음영')])
p=Image.open('docs/reference/bnr33/photo_front_straight_red.jpg').convert('RGB'); crop=(140,190,450,360)
rows.append([lab(cut('docs/reference/bnr33/photo_front_straight_red.jpg',p.size,crop,W),'정면 사진 (범퍼는 순정이 아님: 배치만 참고)'),lab(cut(A+'/v4_red.png',p.size,crop,W),'v4 정면'),lab(cut(B+'/v4_red.png',p.size,crop,W),'Blender 정면')])
if len(sys.argv)>4:
    def ref(f,box,h):
        i=Image.open('docs/reference/frl_style/'+f).convert('RGB').crop(box); return i.resize((round(i.width*h/i.height),h),Image.LANCZOS)
    rows.append([lab(ref('frl_finish_gt86_red_face.jpg',(300,330,1080,600),300),'FR Legends 기준 (GT86 얼굴)'),lab(ref('frl_e36_front34.webp',(10,300,700,620),300),'FR Legends 기준 (E36)'),lab(Image.open(sys.argv[4]).convert('RGB').resize((300,300)),'구운 텍스처 512² (UV)')])
Wd=max(sum(i.width for i in r)+12*(len(r)+1) for r in rows); H=sum(max(i.height for i in r) for r in rows)+12*(len(rows)+1); o=Image.new('RGB',(Wd,H),BG); y=12
for r in rows:
    x=12
    for i in r: o.paste(i,(x,y)); x+=i.width+12
    y+=max(i.height for i in r)+12
o.save(OUT); print(OUT,o.size)
