from PIL import Image, ImageDraw, ImageFont, ImageOps
S=1024
src=r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\_sources\globe_try_3.png"
emoji=Image.open(src).convert("RGBA")
r,g,b,a=emoji.split()
gray=ImageOps.autocontrast(ImageOps.grayscale(Image.merge("RGB",(r,g,b))), cutoff=1)
emoji=Image.merge("RGBA",(gray,gray,gray,a))
img=Image.new("RGBA",(S,S),(9,9,9,255))
g=760
emoji=emoji.resize((g,g),Image.LANCZOS)
img.alpha_composite(emoji,((S-g)//2,(S-g)//2))
d=ImageDraw.Draw(img)
word="FREE"; tracking=20; font=None
for size in range(310,150,-5):
    f=ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf",size)
    adv=[d.textlength(ch,font=f) for ch in word]
    total=sum(adv)+tracking*(len(word)-1)
    if total<=710:
        font=f; break
adv=[d.textlength(ch,font=font) for ch in word]
total=sum(adv)+tracking*(len(word)-1)
bbox=d.textbbox((0,0),word,font=font,anchor="ls",stroke_width=20)
y0=S//2+10
baseline=y0-(bbox[1]+bbox[3])/2
x=(S-total)/2
for ch,w in zip(word,adv):
    d.text((x,baseline),ch,font=font,fill=(8,8,8,255),anchor="ls",stroke_width=20,stroke_fill=(255,255,255,255))
    x+=w+tracking
img.convert("RGB").save(r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\xtool\AppIcon.png")
img.convert("RGB").save(r"C:\Users\tzx\Documents\deepseek-harness\default-workspace\glassvpn\codemagic\Assets.xcassets\AppIcon.appiconset\AppIcon.png")
print("saved",size,"total",total)
