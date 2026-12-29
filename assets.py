# hero.png -> page images, link preview and icons in dist/
import os
from PIL import Image,ImageDraw
os.makedirs("dist/img",exist_ok=True)
h=Image.open("hero.png").convert("RGB");S=lambda i,w,t:i.resize((w,t),Image.LANCZOS)
for w in(800,1400,2200):S(h,w,round(w*.4)).save(f"dist/img/liberty-keyboard-{w}.webp",quality=78,method=6)
S(h,1400,560).save("dist/img/liberty-keyboard-1400.jpg",quality=80,progressive=True,optimize=True)
W=round(h.height*1200/630);x=(h.width-W)//2
S(h.crop((x,0,x+W,h.height)),1200,630).save("dist/img/og.jpg",quality=86,progressive=True,optimize=True)
def ico(n):
    s=n*4;i=Image.new("RGBA",(s,s),(0,0,0,0));d=ImageDraw.Draw(i)
    d.rounded_rectangle((0,0,s-1,s-1),s*.2,fill="#84a90c");d.rounded_rectangle((s*.06,s*.03,s*.94,s*.84),s*.16,fill="#c6f51a")
    d.polygon([(s*a,s*b)for a,b in((.32,.2),(.47,.2),(.47,.55),(.71,.55),(.71,.68),(.32,.68))],fill="#0c0f04");return S(i,n,n)
ico(48).save("dist/favicon.ico",sizes=[(16,16),(32,32),(48,48)])
a=Image.new("RGB",(180,180),"#0b0912");k=ico(148);a.paste(k,(16,16),k);a.save("dist/apple-touch-icon.png")
open("dist/favicon.svg","w").write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="20" fill="#84a90c"/><rect x="6" y="3" width="88" height="81" rx="16" fill="#c6f51a"/><path d="M32 20h15v35h24v13H32z" fill="#0c0f04"/></svg>')
