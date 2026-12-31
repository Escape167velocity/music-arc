"""Procedural artwork for Music Arc. No asset downloads or bundled fonts."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

pi, sin, cos = math.pi, math.sin, math.cos
SCENES = ("night", "record", "wall", "clock", "bands", "hills", "dawn")
IVORY = '#ffefd0'
GOLD = '#dd9956'
NAVY = '#0d2840'


def rgb(c):
    return tuple(bytes.fromhex(c.lstrip("#")))


def fade(a, b, f):
    return tuple(int(x*(1-f)+y*f) for x, y in zip(rgb(a),rgb(b)))


def choose_font(custom, texts):
    """Prefer a CJK font for bilingual projects. Never silently print missing boxes."""
    faces = [
        "C:/Windows/Fonts/NotoSerifSC-VF.ttf","C:/Windows/Fonts/simsun.ttc", "C:/Windows/Fonts/msyh.ttc",
        "/System/Library/Fonts/Supplemental/Songti.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "NotoSansCJK-Regular.ttc", "DejaVuSerif.ttf", "Times New Roman.ttf",
        "C:/Windows/Fonts/georgia.ttf"
    ]
    chars=set("".join(texts).replace(" ","").replace("\u3000",""))
    def stamp(f, x):
        m=f.getmask(x)
        return m.size,bytes(m)
    for path in ([str(custom)] if custom else faces):
        try:
            f=ImageFont.truetype(path,40)
        except OSError:
            continue
        missing=stamp(f,'\U0010ffff')
        if all(stamp(f,x)!=missing and f.getmask(x).getbbox() for x in chars):
            return path
    raise ValueError("找不到覆盖所有题字的字体。请用 --font 指定支持相应语言的 TTF、OTF 或 TTC。")


def paper(size, stops, seed, light=None):
    w,h=size
    y=np.linspace(0,1,h,dtype=np.float32)
    grad=np.stack([np.interp(y,[t for t,col in stops],[rgb(col)[i] for t,col in stops]) for i in range(3)],-1).astype('float32')
    arr=np.repeat(grad[:,None,:],w,axis=1)
    if light:
        x0,y0,radius,tint=light
        xx=np.arange(w,dtype=np.float32)
        yy=np.arange(h,dtype=np.float32)
        dist=((xx-x0*w)[None,:]**2+(yy-y0*h)[:,None]**2)/(radius*min(w,h))**2
        for i,k in enumerate(tint):
            arr[:,:,i]+=k*np.exp(-dist)
    grain=np.random.default_rng(seed).normal(0,2.1,(h,w)).astype('float32')
    arr+=grain[:,:,None]
    return Image.fromarray(np.clip(arr,0,255).astype('uint8'))


def orb(d,x,y,r,color):
    d.ellipse((x-r,y-r,x+r,y+r),fill=color)


def cover_tile(i,n):
    """Fictional abstract sleeve with an inset print mark and its own palette."""
    colors=[('#213d55','#e7af64','#b7dfdf'),('#b34838','#eac694','#362635'),
            ('#26342d','#efa38c','#ebdeb9'),('#ede0bf','#266566','#d7713e'),
            ('#a4c692','#274763','#ffdead'),('#482843','#bc637b','#f5bc65'),
            ('#ce934e','#2c3657','#efe3be'),('#5d8084','#fff1d5','#b54938')]
    a,b,c=colors[(i*7+i//5)%len(colors)]
    q=256
    im=Image.new("RGB",(q,q),a)
    d=ImageDraw.Draw(im)
    if i%5==0:
        for j in range(6):
            orb(d,176,138,113-18*j,[c,b,a][j%3])
        d.rectangle((32,32,44,222),fill=b)
    elif i%5==1:
        orb(d,139,90,58,b)
        for k in range(3):
            pts=[(x,130+27*k-35*sin(x*.021+i+k)) for x in range(0,260,2)]
            d.polygon(pts+[(260,260),(0,260)],fill=[c,a,b][k])
    elif i%5==2:
        for k in range(9):
            x,y=k%3*70+58,k//3*70+58
            d.pieslice((x-35,y-35,x+35,y+35),k*90,k*90+260,fill=b if k%2 else c)
    elif i%5==3:
        for k in range(38):
            x=128+105*sin(k*.078)
            d.line((12,224,x,14),fill=c if k%2 else b,width=3)
        orb(d,60,68,30,b)
    else:
        for j in range(6):
            x,y=140+16*sin(j),28+j*33
            d.ellipse((x-94,y,x+94,y+28),fill=(b if j%2 else c))
    d.rectangle((8,8,248,248),outline=a,width=3)
    return im.resize((n,n),Image.Resampling.LANCZOS)


class Frame:
    def __init__(self, size, story, shot_index, face, getcover):
        self.w,self.h=size
        self.s=min(size)
        self.size=size
        self.portrait=self.w<self.h
        self.f=face
        self.i=shot_index
        self.cfg=story["shots"][shot_index]
        self.story=story
        self.kind=self.cfg['scene']
        self.r=self.w*(.89 if self.portrait else 1.24)
        self.cx=self.w/2
        self.cy=self.h*.505+self.r
        self.getcover=getcover
        self.seed=100+shot_index
        self.unit=lambda x: max(1,round(x*self.s))
        self.bases={"night":self.landscape,"dawn":self.landscape,"hills":self.landscape,
                    "record":self.record,"wall":self.wall,"clock":self.clock,"bands":self.bands}
        self.bg=self.bases[self.kind]()
        self.lettering=self.typeset()

    def xy(self,ang,inset=0):
        rad=self.r-inset
        return (self.cx+rad*sin(ang),self.cy-rad*cos(ang))

    def edge(self,x):
        return self.cy-math.sqrt(max(0,self.r**2-(x-self.cx)**2))

    def rim(self,d,inset,color,width=1):
        a=self.r-inset
        if a>0:
            d.arc((self.cx-a,self.cy-a,self.cx+a,self.cy+a),186,354,fill=color,width=max(1,width))

    def disk(self,d,color):
        r=self.r
        d.ellipse((self.cx-r,self.cy-r,self.cx+r,self.cy+r),fill=color)

    def landscape(self):
        w,h,s=self.w,self.h,self.s
        night=self.kind=='night'
        meadow=self.kind=='hills'
        mx=.745 if self.portrait else .75
        my=.406 if self.portrait else .36
        if night:
            sky=[(0,'#061429'),(.37,'#14365a'),(.64,'#c27c68'),(.82,'#255471'),(1,'#091a33')]
            light=(mx,my,.21,(50,52,49))
        elif meadow:
            sky=[(0,'#317779'),(.35,'#83c4b2'),(.56,'#ffe7b4'),(1,'#ffd385')]
            light=(mx,my,.25,(26,19,10))
        else:
            sky=[(0,'#533756'),(.22,'#b45152'),(.46,'#faa864'),(.66,'#ffdda1'),(1,'#753e48')]
            light=(mx,my,.32,(67,72,36))
        im=paper(self.size,sky,self.seed,light)
        d=ImageDraw.Draw(im)
        rng=random.Random(self.seed)
        if night:
            for _ in range(175):
                x,y=rng.randrange(w),rng.uniform(0,h*.49)
                if .17*w<x<.83*w and .15*h<y<.359*h:continue
                orb(d,x,y,s*rng.uniform(.00042,.00135),fade('#607991','#d0cabc',rng.random()))
        else:
            for _ in range(23):
                x,y=rng.uniform(0,w),rng.uniform(h*.385,h*.49)
                d.line((x,y,x+rng.uniform(.025,.24)*w,y-s*.003),fill='#fbedb3' if meadow else '#fac07e',width=self.unit(.002))
        orb(d,mx*w,my*h,s*(.071 if not self.portrait else .078),'#fff1cd' if night else '#fff2be')
        for i in range(3):
            height=h*(.48+i*.065)
            pts=[]
            for x in range(-2,w+6,3):
                u=x/w
                y=(height+s*(.036*sin(u*15+i*1.4)+.014*sin(u*28+1)+.02*sin(u*9+i)
                              +.009*cos(u*63+i)+.003*sin(u*161)))
                pts.append((x,y))
            palette=('#48617c','#284866','#152f4c') if night else (('#76a98d','#558877','#346060') if meadow else ('#d88059','#ab5150','#6f3444'))
            d.polygon(pts+[(w,h),(0,h)],fill=palette[i])
        if meadow:
            self.disk(d,'#316351')
            self.blades=[]
            for k in range(3400):
                x=rng.uniform(-.01*w,1.01*w)
                bottom=self.edge(x)
                y=rng.uniform(bottom,h+s*.06)
                frac=min(1,(y-bottom)/(.42*h))
                length=min(y-bottom+s*.001,s*rng.uniform(.014,.062))
                color=fade('#efd169','#164936',min(1,frac+rng.random()*.26))
                self.blades.append((x,y,length,color,rng.uniform(0,6.28)))
            for x,y,length,color,t in sorted(self.blades,key=lambda k:k[1]):
                d.line((x,y,x+.31*length,y-length),fill=color,width=self.unit(.003))
            self.rim(d,0,'#e6cd6a',self.unit(.004))
            return im
        line=h*.682
        lake=paper((w,h-int(line)),[(0,'#325673' if night else '#ee9560'),(1,'#0b233c' if night else '#5f344c')],self.seed+20)
        im.paste(lake,(0,int(line)))
        for _ in range(1100):
            y=rng.uniform(line,h)
            x=rng.uniform(0,w)
            n=(y-line)/(h-line)
            if abs(x-w*mx)<s*(.012+.095*n)*rng.random():
                color='#ffe3a9'
            elif night:
                color=fade('#466682','#142b48',min(1,n+rng.random()*.36))
            else:
                color=fade('#ffc580','#6d3349',min(1,n+rng.random()*.5))
            d.line((x,y,x+s*rng.uniform(.008,.067),y),fill=color,width=self.unit(.0018))
        bridge='#0c2035' if night else '#461e32'
        side='#253951' if night else '#813e3f'
        count=6 if self.portrait else 9
        span=w/count
        for j in range(-1,count+1):
            x0=(j+.5)*span
            x1=x0+span
            top=[(x,self.edge(x)) for x in range(int(x0)-2,int(x1)+4,2)]
            pts=top.copy()
            for k in range(61):
                f=1-k/60
                x=x0+span*f
                y=self.edge(x)+s*.033+span*.68*(1-math.sqrt(max(0,1-(2*f-1)**2)))
                pts.append((x,y))
            d.polygon(pts,fill=bridge)
            y=self.edge(x0)
            foot=.783*h+.022*h*abs(j-count*.5)/count
            d.polygon([(x0-span*.055,y+.012*s),(x0+span*.055,y+.012*s),(x0+span*.083,foot),(x0-span*.083,foot)],fill=bridge)
            d.line((x0+span*.07,y+.048*s,x0+span*.082,foot),fill=side,width=self.unit(.004))
            d.rectangle((x0-span*.13,foot,x0+span*.13,foot+.01*h),fill=bridge)
            for k in range(48):
                yf=foot+h*.011+k*.002*h
                xx=x0+s*.007*sin(3.25*k+j)
                dx=span*rng.uniform(.016,.095)
                d.line((xx-dx,yf,xx+dx,yf),fill=bridge,width=self.unit(.0017))
        for off,col,thick in [(0,IVORY,.003),(.004,bridge,.012),(.017,side,.004),(.024,bridge,.006)]:
            self.rim(d,off*s,col,self.unit(thick))
        return im

    def train(self,d,t):
        w,h,s=self.w,self.h,self.s
        size=s*(.137 if self.portrait else .158)
        count=5 if self.portrait else 6
        center=(t-.5)*w*(.70 if self.kind=='night' else .58)
        for i in range(count):
            angle=(center+(i-(count-1)/2)*size)/self.r
            def rect(a,b,c,e,color):
                def p(x,y): return self.xy(angle+(x-.5)*size/self.r,-y*s)
                d.polygon([p(a,b),p(c,b),p(c,e),p(a,e)],fill=color)
            rect(.07,.002,.94,.011,'#281d29')
            rect(.01,.010,.99,.066,'#17324a' if self.kind=='night' else '#472138')
            rect(.01,.063,.99,.069,'#e69451')
            rect(.015,.016,.985,.022,'#c06339')
            for k in range(6):
                left=.058+k*.151
                rect(left,.03,left+.102,.055,['#ffdb8c','#fff1c3','#faba63'][(i+k)%3])
                rect(left,.031,left+.008,.055,'#c9743c')
            if i==count-1:
                x,y=self.xy(angle+size*.51/self.r,-.035*s)
                orb(d,x,y,.006*s,'#fff6c5')
        for i in range(26):
            x=w*((.42*i+.05*sin(i)+t*.055)%1)
            y=h*(.80+.035*(i%5))
            d.line((x,y,x+.018*w,y),fill='#447190' if self.kind=='night' else '#f6a368',width=self.unit(.0018))

    def record(self):
        w,h,s=self.w,self.h,self.s
        im=paper(self.size,[(0,'#e6cfaa'),(.48,'#fff3d2'),(1,'#b07a55')],self.seed)
        d=ImageDraw.Draw(im)
        self.disk(d,'#0b2440')
        for i in range(240):
            a=i*s*.0037
            self.rim(d,a,fade('#123953','#528294',.15+.08*sin(i*.37)+(.6 if i%26==0 else 0)),self.unit(.0016))
        for x in (-.305,-.272,.138,.207,.29,.338):
            d.line((self.xy(x,0),self.xy(x,s*.55)),fill='#456479',width=self.unit(.0013))
        self.rim(d,0,'#4e777f',self.unit(.008))
        self.rim(d,.013*s,'#f4c276',self.unit(.0026))
        n=round(s*(.296 if not self.portrait else .40))
        art=self.getcover(self.cfg.get('cover'),n,0)
        x,y=w//2,round(h*.747)
        orb(d,x,y,n*.535,'#bf8650')
        orb(d,x,y,n*.525,'#f9d797')
        orb(d,x,y,n*.518,NAVY)
        mask=Image.new('L',(n,n),0)
        ImageDraw.Draw(mask).ellipse((0,0,n-1,n-1),fill=255)
        im.paste(art,(x-n//2,y-n//2),mask)
        self.label_disc=(x,y,n,art,mask)
        return im

    def wall(self):
        im=paper(self.size,[(0,'#401c31'),(.43,'#ad413b'),(1,'#cf8749')],self.seed, (.5,.38,.49,(29,11,0)))
        self.disk(ImageDraw.Draw(im),'#15272c')
        self.tiles=[]
        span=self.w/(5.75 if self.portrait else 9.5)
        covers=self.cfg.get('covers',[])
        for row in range(6):
            rad=self.r-span*(row+.53)
            if rad<=span*.45:break
            step=span/rad
            limit=min(pi*.5,math.asin(min(1,(self.w*.5+span)/rad))+.15)
            m=math.ceil(limit/step)
            for col in range(-m,m+1):
                a=(col+.5*(row%2))*step
                if abs(a)>1.67:continue
                x,y=self.xy(a,self.r-rad)
                if y>self.h+span or x < -span or x>self.w+span: continue
                n=max(12,round(span*.943))
                idx=row*13+col
                art=self.getcover(covers[idx%len(covers)] if covers else None,n,idx)
                self.tiles.append((row,a,rad,art))
        return im

    def clock(self):
        im=paper(self.size,[(0,'#d8b580'),(.43,'#fff2ce'),(.76,'#deb775'),(1,'#c48851')],self.seed)
        d=ImageDraw.Draw(im)
        self.disk(d,'#133630')
        s=self.s
        for i,col in enumerate(['#e1a852','#754626','#fff0c0','#b17b44','#775533','#ffdd93']):
            self.rim(d,s*.006*i,col,self.unit(.0063))
        for a in [.041,.104,.124,.205,.219,.333]:
            self.rim(d,s*a,'#c7a06a',self.unit(.0018))
        for i in range(-130,131):
            a=i*.0075
            long=i%10==0
            d.line((self.xy(a,s*.047),self.xy(a,s*(.097 if long else .072))),fill='#f1c886',width=self.unit(.0035 if long else .001))
            if long:
                x,y=self.xy(a,s*.167)
                orb(d,x,y,s*.009,'#c58e4c')
                orb(d,x,y,s*.0065,'#fff2ce')
        return im

    def bands(self):
        im=paper(self.size,[(0,'#15133b'),(.44,'#802957'),(1,'#d67255')],self.seed,(.5,.56,.5,(65,20,27)))
        d=ImageDraw.Draw(im)
        self.disk(d,'#1a1634')
        for j in range(12):
            self.rim(d,self.s*(.01+j*.038),'#593053',self.unit(.0015))
        return im

    def typeset(self):
        im=Image.new('RGBA',self.size)
        d=ImageDraw.Draw(im)
        s,w,h=self.s,self.w,self.h
        dark=self.kind in ('record','clock','hills')
        ink='#142f35' if dark else '#fff6df'
        accent='#143539' if dark else '#ffedcc'
        if self.kind=='dawn':
            ink='#fffada'
            accent='#482234'
        def make_face(px):
            f=ImageFont.truetype(self.f,px)
            if str(self.f).endswith("NotoSerifSC-VF.ttf"):
                f.set_variation_by_axes([540])
            return f

        def line(text,y,size,color,limit=.84,gap=0):
            if not text:
                return
            px=max(9,int(size*s))
            font=make_face(px)
            spacing=int(gap*s)
            def extent(f):
                if not gap:
                    return d.textlength(text,font=f)
                return sum(d.textlength(a,font=f) for a in text)+spacing*(len(text)-1)
            while extent(font)>limit*w and px>max(8,int(s*.020)):
                px-=1
                font=make_face(px)
            if extent(font)>limit*w+1:
                raise ValueError(f"题字过长，缩短或拆为两镜（第 {self.i+1} 镜）")
            if gap:
                x=(w-extent(font))/2
                for ch in text:
                    d.text((x,h*y),ch,fill=color,font=font,anchor='lm')
                    x+=d.textlength(ch,font=font)+spacing
            else:
                d.text((w/2,h*y),text,fill=color,font=font,anchor='mm')
        label=self.story.get("label","")
        line(label,.102 if self.portrait else .077,.024 if self.portrait else .020,
             '#fbe3b5' if self.kind=='dawn' else accent,.84,.004)
        y=.267 if self.portrait else .237
        title=self.cfg['title']
        line(title,y,.111 if self.portrait else .101,ink,.84)
        line(self.cfg.get('caption',''),y+(.074 if self.portrait else .098),
             .036 if self.portrait else .031,accent,.77)
        if label:
            for i in range(len(self.story["shots"])):
                x=(i-(len(self.story["shots"])-1)/2)*min(s*.016,w*.8/len(self.story["shots"]))+w/2
                orb(d,x,.937*h,(.0047 if i==self.i else .0027)*s,IVORY if i==self.i else '#b8ac91')
        return im

    def draw(self,t):
        s,w,h=self.s,self.w,self.h
        im=self.bg.copy()
        d=ImageDraw.Draw(im)
        if self.kind in ('night','dawn'):
            self.train(d,t)
        elif self.kind=='hills':
            for x,y,length,col,phase in self.blades[::3]:
                top=y-length
                bend=.27+.31*sin(phase*.56+x/w*14-4.5*t)
                d.line([(x,y),(x+length*bend*.4,y-.59*length),(x+length*bend,top)],fill=col,width=self.unit(.0022))
            for k in range(6):
                x=(.10+.07*k+.055*t)*w
                y=h*(.42+.026*sin(k+1.2*t))
                v=.007*s*sin(t*11+k)
                d.line([(x-s*.012,y-v),(x,y+.004*s),(x+s*.01,y-v)],fill='#264d4c',width=self.unit(.002))
        elif self.kind=='record':
            x,y,n,art,mask=self.label_disc
            for k in range(13):
                a=(t-.5)*.46+(k-6)*.002
                inner=int(self.r-s*.81)
                pts=[self.xy(a,0), self.xy(a,self.r-inner)]
                d.line(pts,fill=fade('#37536a','#528398',cos((k-6)*.26)**2),width=self.unit(.0019))
            rad=n*.538
            d.arc((x-rad,y-rad,x+rad,y+rad),355*t-82,355*t+31,fill='#fff4bf',width=self.unit(.0045))
            # Keep the label legible while the glint travels over the grooves.
            im.paste(art,(x-n//2,y-n//2),mask)
        elif self.kind=='wall':
            for row,a,r,art in self.tiles:
                theta=a+(.04 if row%2==0 else -.024)*(t-.5)
                x,y=self.xy(theta,self.r-r)
                n=art.width
                if x<-n or x>w+n or y>h+n:continue
                tile=art.convert('RGBA').rotate(-math.degrees(theta),resample=Image.Resampling.BICUBIC,expand=True)
                im.paste(tile,(round(x-tile.width/2),round(y-tile.height/2)),tile)
            self.rim(d,0,'#ffe2a2',self.unit(.004))
        elif self.kind=='clock':
            ang=(t-.5)*.37
            d.polygon([self.xy(ang,s*.004),self.xy(ang+.009,s*.414),self.xy(ang-.009,s*.414)],fill='#df432b')
            d.line((self.xy(ang-.001,s*.058),self.xy(ang-.001,s*.4)),fill='#fd7541',width=self.unit(.001))
        elif self.kind=='bands':
            cols=('#f6d284','#f39868','#d45962','#ae5298','#7886d4','#69cbc6')
            for i in range(-154,155):
                a=i*.00575
                amp=.09+.27*(.45+.31*sin(i*.081+t*7)+.20*cos(i*.34+t*12))+.09*sin(i*3.32+t*2.5)**2
                color=cols[int((i*.035+t*1.6+4.25)%6)]
                d.line((self.xy(a,s*.008), self.xy(a,s*amp)),fill=color,width=self.unit(.0046))
                d.line((self.xy(a,s*(amp+.009)),self.xy(a,s*(amp+.015))),fill=IVORY,width=self.unit(.0028))
            self.rim(d,0,'#f8d89e',self.unit(.0055))
        # Straight cuts keep the matched outline in place. Only text settles.
        shift=round(self.s*.012*(1-min(1,t/.36))**2)
        im.paste(self.lettering,(0,shift),self.lettering)
        return im
