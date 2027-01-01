from PIL import Image, ImageDraw, ImageFont
import os
S=1024
src=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources\globe_try_3.png"
emoji=Image.open(src).convert("RGBA")
print("emoji size", emoji.size)
img=Image.new("RGBA",(S,S),(9,9,9,255))
g=760
emoji=emoji.resize((g,g),Image.LANCZOS)
img.alpha_composite(emoji,((S-g)//2,(S-g)//2))
d=ImageDraw.Draw(img)
fp=r"C:\Windows\Fonts\arialbd.ttf"
size=240
while size>60:
    font=ImageFont.truetype(fp,size)
    bb=d.textbbox((0,0),"Free",font=font,stroke_width=20)
    if bb[2]-bb[0] <= 560: break
    size-=10
d.text((S//2,S//2+10),"Free",font=font,fill=(255,255,255,255),anchor="mm",stroke_width=20,stroke_fill=(8,8,8,255))
out=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\xtool\AppIcon.png"
img.convert("RGB").save(out)
img.convert("RGB").save(r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\codemagic\Assets.xcassets\AppIcon.appiconset\AppIcon.png")
print("saved",out)
