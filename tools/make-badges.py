# Paints the family's lettered badges: media/badge_<initials>.tga (64x64, 32-bit).
# Font: Cinzel (SIL OFL 1.1, only the painted letters ship, not the font):
#   curl -sSL -o /tmp/fonts/Cinzel.ttf "https://raw.githubusercontent.com/google/fonts/main/ofl/cinzel/Cinzel%5Bwght%5D.ttf"
# Run: python3 tools/make-badges.py BN PYB PP TR GS   (writes to /tmp/badge/, copy the .tga files to media/)
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
FONT='/tmp/fonts/Cinzel.ttf'
S=4; N=64*S
def font(px):
    f=ImageFont.truetype(FONT,px)
    try: f.set_variation_by_name('Black')
    except Exception: f.set_variation_by_name(b'Black')
    return f
def radial(size,c0,c1):
    im=Image.new('RGB',(size,size)); px=im.load(); r=size/2
    for y in range(size):
        for x in range(size):
            d=min(1,(((x-r)**2+(y-r*0.85)**2)**.5)/r)
            px[x,y]=tuple(int(c0[i]+(c1[i]-c0[i])*d) for i in range(3))
    return im
def vgrad(w,h,top,bot):
    im=Image.new('RGB',(w,h)); d=ImageDraw.Draw(im)
    for y in range(h):
        t=y/max(1,h-1); d.line([(0,y),(w,y)],fill=tuple(int(top[i]+(bot[i]-top[i])*t) for i in range(3)))
    return im
def badge(text,out):
    m=2*S; R=N-m
    disc=Image.new('L',(N,N),0); ImageDraw.Draw(disc).ellipse([m,m,R,R],fill=255)
    img=Image.new('RGBA',(N,N),(0,0,0,0))
    # gold ring
    ring=vgrad(N,N,(250,220,140),(150,100,40))
    img.paste(ring,(0,0),disc)
    inner=Image.new('L',(N,N),0); k=m+int(3.2*S); ImageDraw.Draw(inner).ellipse([k,k,N-k,N-k],fill=255)
    dark=Image.new('L',(N,N),0); k2=m+int(2.2*S); ImageDraw.Draw(dark).ellipse([k2,k2,N-k2,N-k2],fill=255)
    img.paste((20,15,10,255),(0,0),dark)
    img.paste(radial(N,(52,45,38),(16,13,10)),(0,0),inner)
    # letters
    box=(N-2*k)*(0.84 if len(text)<3 else 0.94)
    size=int(N*0.6)
    while True:
        f=font(size); l,t,r,b=f.getbbox(text)
        if r-l<=box and b-t<=N*0.46: break
        size-=2
    l,t,r,b=f.getbbox(text); w,h=r-l,b-t
    x=(N-w)/2-l; y=(N-h)/2-t+S
    mask=Image.new('L',(N,N),0); ImageDraw.Draw(mask).text((x,y),text,font=f,fill=255)
    stroke=Image.new('L',(N,N),0); ImageDraw.Draw(stroke).text((x,y),text,font=f,fill=255,stroke_width=int(1.6*S),stroke_fill=255)
    shadow=stroke.filter(ImageFilter.GaussianBlur(2*S))
    sh=Image.new('RGBA',(N,N),(0,0,0,0)); sh.putalpha(ImageChops.multiply(shadow,inner).point(lambda v:int(v*0.9)))
    img=Image.alpha_composite(img,ImageChops.offset(sh,0,S))
    img.paste((12,8,4,255),(0,0),ImageChops.multiply(stroke,inner))
    gold=vgrad(N,N,(255,236,170),(196,138,52))
    # vertical gradient across the letter height only
    gold=vgrad(N,int(h)+1,(255,238,175),(190,130,48)); g=Image.new('RGB',(N,N),(190,130,48)); g.paste(gold,(0,int(y+t)))
    img.paste(g,(0,0),mask)
    # top highlight edge
    hl=ImageChops.subtract(mask,ImageChops.offset(mask,0,S)); img.paste((255,250,220),(0,0),hl.point(lambda v:int(v*0.6)))
    img=img.resize((64,64),Image.LANCZOS)
    img.save(out+'.png'); img.save(out+'.tga')
    return img
names=sys.argv[1:]
ims=[badge(n,'/tmp/badge/badge_'+n) for n in names]
# preview: big row and small rows on dark bg
pv=Image.new('RGBA',(len(ims)*80+20,160),(28,22,16,255))
for i,im in enumerate(ims):
    pv.alpha_composite(im.resize((64,64)),(20+i*80,10))
    pv.alpha_composite(im.resize((28,28),Image.LANCZOS),(38+i*80,90))
    pv.alpha_composite(im.resize((20,20),Image.LANCZOS),(42+i*80,128))
pv.resize((pv.width*2,pv.height*2),Image.NEAREST).save('/tmp/badge/preview.png')
