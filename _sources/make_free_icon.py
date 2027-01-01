from PIL import Image, ImageDraw, ImageFont, ImageChops
import os, math
S=1024
bg=(9,9,9,255); white=(255,255,255,255); black=(8,8,8,255)
img=Image.new("RGBA",(S,S),bg)
d=ImageDraw.Draw(img)
cx,cy,r=512,512,330
# globe white disc
d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=white)
# grid mask
mask=Image.new("L",(S,S),0); md=ImageDraw.Draw(mask)
# horizontal latitude lines clipped by chords
for frac in (-0.66,-0.33,0.33,0.66):
    yy=cy+int(r*frac); half=int(r*math.sqrt(max(0,1-frac*frac)))
    md.line([cx-half,yy,cx+half,yy],fill=255,width=10)
# meridians as ellipses clipped to globe via mask circle
circ=Image.new("L",(S,S),0); ImageDraw.Draw(circ).ellipse([cx-r,cy-r,cx+r,cy+r],fill=255)
g2=Image.new("L",(S,S),0); gd=ImageDraw.Draw(g2)
for rx in (110,220,330):
    gd.ellipse([cx-rx,cy-r,cx+rx,cy+r],outline=255,width=10)
# combine grid with circle mask
grid=Image.composite(g2,mask,circ)
# apply black grid on globe only where grid mask
img.paste(black,(0,0),grid)
# text Free with white stroke
font_path=None
for p in [r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arial.ttf"]:
    if os.path.exists(p): font_path=p; break
size=240
while size>60:
    font=ImageFont.truetype(font_path,size)
    box=d.textbbox((0,0),"Free",font=font,stroke_width=18)
    if box[2]-box[0] <= 560: break
    size-=10
d.text((cx,cy+10),"Free",font=font,fill=black,anchor="mm",stroke_width=18,stroke_fill=white)
out=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\xtool\AppIcon.png"
img.convert("RGB").save(out)
img.convert("RGB").save(r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\codemagic\Assets.xcassets\AppIcon.appiconset\AppIcon.png")
print("saved",out,"size",img.size,"font",os.path.basename(font_path))
