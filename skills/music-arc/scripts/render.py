"""Render a shot list to H.264 or a contact sheet, without fetching any media."""
import argparse
from decimal import Decimal
from functools import lru_cache
import json
import math
from pathlib import Path, PureWindowsPath
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scenes import Frame, SCENES, choose_font, cover_tile


def require(value,reason):
    if not value:
        raise ValueError(reason)


def number(v,lo,hi,name):
    require(type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi,
            f"{name} 需在 {lo} 至 {hi} 之间")
    return float(v)


def local(root,rel,suffix):
    require(isinstance(rel,str) and rel and not PureWindowsPath(rel).anchor and
            not xbad(rel), "只支持分镜文件夹内的相对路径")
    p=(root/rel).resolve(strict=True)
    require(p.is_relative_to(root) and p.is_file() and p.suffix.lower() in suffix,
            "请核对素材的所在目录和格式")
    return p


def xbad(path):
    return ':' in path or '..' in PureWindowsPath(path).parts or any(ord(c)<32 for c in path)


def check_text(s,required=False):
    require(isinstance(s,str) and not any(ord(ch)<32 for ch in s) and len(s)<=100 and
            (not required or s.strip()),"每个题字字段应为一行短句，镜头标题不能为空")
    return s


def read_story(path,fps,font):
    data=json.loads(path.read_text(encoding='utf-8-sig'))
    allowed={'shots','label','covers','music','ambience','lead','music_db','ambience_db'}
    require(isinstance(data,dict) and set(data)<=allowed,"请检查分镜顶层字段")
    shots=data.get('shots')
    require(isinstance(shots,list) and 1<=len(shots)<=160,"需要 1 至 160 个镜头")
    chars=[check_text(data.get('label','')),'0123456789. s Music Arc SHOTS /']
    covers=data.get('covers',{})
    require(isinstance(covers,dict) and len(covers)<=160,"covers 应为封面名和文件的映射")
    srcs={}
    for key,item in covers.items():
        require(isinstance(key,str) and key.strip() and isinstance(item,dict) and set(item)<={'file','crop'},
                "请为每张封面填写 file 和可选的 crop")
        p=local(path.parent,item.get('file'),{'.jpg','.jpeg','.png','.webp'})
        crop=item.get('crop',[0,0,1,1])
        require(isinstance(crop,list) and len(crop)==4,"crop 需给出左、上、右、下四个相对坐标")
        x,y,r,b=(number(z,0,1,'crop') for z in crop)
        require(x<r and y<b,"裁切区域必须有宽和高")
        srcs[key]=(p,(x,y,r,b))
    end=Decimal("0")
    bounds=[0]
    for i,part in enumerate(shots,1):
        require(isinstance(part,dict) and set(part)<={'scene','seconds','title','caption','cover','covers'},
                f'第 {i} 镜字段错误')
        scene=part.get('scene')
        require(scene in SCENES,f"第 {i} 镜场景不在支持列表中")
        secs=number(part.get('seconds'),.1,90,'seconds')
        end+=Decimal(str(secs))
        bounds.append(round(end*fps))
        require(bounds[-1]>bounds[-2],f"第 {i} 镜时长不足一帧")
        chars.extend([check_text(part.get('title'),True),check_text(part.get('caption',''))])
        if 'cover' in part:
            require(scene=='record' and isinstance(part['cover'],str) and part['cover'] in srcs,
                    f'第 {i} 镜请检查 record 封面名')
        if 'covers' in part:
            cs=part['covers']
            require(scene=='wall' and isinstance(cs,list) and cs and
                    all(isinstance(k,str) and k in srcs for k in cs),f'第 {i} 镜请检查 wall 封面名列表')
    require(end<=600,'此脚本用于十分钟以内的短片')
    face=choose_font(font,chars)
    inputs={}
    for k in ('music','ambience'):
        if k in data:
            inputs[k]=local(path.parent,data[k],{'.mp3','.wav','.m4a','.flac','.aac','.aiff','.ogg','.opus'})
        if k+'_db' in data:
            require(k in inputs,f'请先设置 {k} 对应的音频')
            number(data[k+'_db'],-60,24,k+'_db')
    number(data.get('lead',.8),0,10,'lead')
    @lru_cache(maxsize=52)
    def asset(key,size,index):
        if key is None:
            return cover_tile(index%40,size)
        p,(x,y,r,b)=srcs[key]
        with Image.open(p) as img:
            require(img.width*img.height<60000000,"素材过大，请先导出常用尺寸")
            raw=ImageOps.exif_transpose(img)
            w,h=raw.size
            box=(round(w*x),round(h*y),round(w*r),round(h*b))
            require(min(box[2]-box[0],box[3]-box[1])>1,"请检查 crop 选择的范围")
            tile=raw.crop(box).convert('RGB')
            return ImageOps.fit(tile,(size,size),method=Image.Resampling.LANCZOS)
    return data,bounds,face,lambda k,n,i:asset(k,n,i if k is None else 0),inputs


def soundtrack(data,bounds,inputs,fps,start,duration):
    if not inputs:
        return ['-an']
    args=[]
    timeline=bounds[-1]/fps
    fx=[]
    labels=[]
    for i,(key,src) in enumerate(inputs.items(),1):
        args+=['-protocol_whitelist','file,pipe','-i',str(src)]
        cue=max(0,bounds[-2]/fps-data.get('lead',.8)) if key=='ambience' else 0
        fade=min(.4,(timeline-cue)/3)
        # A full-length bed can be either a recording or music. Optional gains
        # are explicit in dB; untouched projects retain the original balance.
        default=.27 if key=='ambience' and 'music' in inputs else .86
        volume=10**(data[key+'_db']/20) if key+'_db' in data else default
        label=f'[a{i}]'
        fx.append(f'[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,'
                  f'afade=t=in:st=0:d={fade},volume={volume},adelay={round(1000*cue)}:all=1,'
                  f'apad,atrim=duration={timeline}{label}')
        labels.append(label)
    # Fades are relative to the whole film, even when exporting a short excerpt.
    outfade=min(.85,timeline/3)
    mix=(''.join(labels)+f'amix=inputs={len(inputs)}:normalize=0:duration=longest,'
         f'alimiter=limit=0.95:level=false:latency=true,afade=t=out:st={timeline-outfade}:d={outfade},'
         f'atrim=start={start}:duration={duration},asetpts=PTS-STARTPTS[mix]')
    return args+['-filter_complex',';'.join(fx+[mix]),'-map','[mix]','-c:a','aac','-b:a','192k','-ar','48000']


def sheet(dest,size,data,bounds,fps,face,asset):
    w,h=size
    count=len(data['shots'])
    cols=min(count,3 if w<h else 2)
    rows=math.ceil(count/cols)
    gap=10
    strip=34
    width=cols*w+gap*(cols+1)
    height=rows*(h+strip+gap)+gap
    require(width*height<75000000,"分镜表过大，请分段导出")
    board=Image.new('RGB',(width,height),'#f8f5ec')
    d=ImageDraw.Draw(board)
    font=ImageFont.truetype(face,18)
    for i in range(count):
        im=Frame((w*2,h*2),data,i,face,asset).draw(.5).resize(size,Image.Resampling.LANCZOS)
        x=gap+i%cols*(w+gap)
        y=gap+i//cols*(h+strip+gap)
        board.paste(im,(x,y))
        d.text((x+4,y+h+5),f"{i+1:02}    {bounds[i]/fps:.2f} s",font=font,fill='#184357')
    if count%cols:
        x=gap+count%cols*(w+gap)+int(w*.08)
        y=gap+count//cols*(h+strip+gap)+int(h*.35)
        title_font=ImageFont.truetype(face,round(w*.077))
        d.text((x,y),"Music Arc",fill='#163444',font=title_font)
        d.line((x,y+int(w*.13),x+int(w*.12),y+int(w*.13)),fill='#ba6037',width=3)
        d.text((x,y+int(w*.17)),f"{count:02}  SHOTS    /    {bounds[-1]/fps:.2f} s",font=font,fill='#8e4b2a')
    board.save(dest,quality=94,subsampling=0)


def movie(dest,size,data,bounds,fps,face,asset,inputs,start,length):
    lo=round(start*fps)
    hi=min(bounds[-1],lo+round(length*fps)) if length is not None else bounds[-1]
    require(0<=lo<hi,'请核对片段起点和长度')
    ff=shutil.which('ffmpeg')
    require(ff,'需要可在命令行调用的 FFmpeg，包含 libx264 编码器')
    w,h=size
    cmd=[ff,'-hide_banner','-loglevel','error','-nostdin','-n','-f','rawvideo',
         '-pixel_format','rgb24','-video_size',f'{w}x{h}','-framerate',str(fps),'-i','pipe:0']
    cmd+=soundtrack(data,bounds,inputs,fps,lo/fps,(hi-lo)/fps)
    cmd+=['-map','0:v','-map_metadata','-1','-c:v','libx264','-pix_fmt','yuv420p',
          '-crf','17','-preset','fast','-threads','4','-movflags','+faststart',str(dest)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
        try:
            for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
                f,z=max(lo,a),min(hi,b)
                if z<=f:continue
                scene=Frame(size,data,i,face,asset)
                for n in range(f,z):
                    proc.stdin.write(scene.draw((n-a+.5)/(b-a)).tobytes())
        finally:
            proc.stdin.close()
        require(proc.wait()==0,'FFmpeg 导出失败，请检查可用编码器和音频格式')
    print(f"{w}x{h}  {fps} fps  {hi-lo} frames  {(hi-lo)/fps:.3f} s  "
          + ('audio' if inputs else 'silent'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    pick=p.add_mutually_exclusive_group(required=True)
    pick.add_argument('--demo',action='store_true',help='use the fictional example')
    pick.add_argument('--story',type=Path,help='your local JSON shot list')
    p.add_argument('--out',required=True,type=Path,help='new .mp4 or storyboard .jpg file')
    p.add_argument('--portrait',action='store_true',help='compose for a vertical 9:16 frame')
    p.add_argument('--size',type=int,default=720,help='short edge, 360 to 2160 (MP4)')
    p.add_argument('--fps',type=int,default=24)
    p.add_argument('--font',type=Path)
    p.add_argument('--start',type=float,default=0)
    p.add_argument('--duration',type=float)
    args=p.parse_args()
    path=(HERE.parent/'assets/example.json' if args.demo else args.story).resolve(strict=True)
    out=args.out.absolute()
    require(out.suffix.lower() in ('.jpg','.mp4') and not out.exists() and not out.is_symlink(),
            '请给一个尚不存在的 .mp4 或 .jpg 输出文件名，旧版会保留')
    require(360<=args.size<=2160 and args.size%2==0 and 12<=args.fps<=60,
            '短边须为 360 到 2160 的偶数，帧率在 12 至 60 之间')
    data,bounds,face,asset,inputs=read_story(path,args.fps,args.font)
    is_sheet=out.suffix.lower()=='.jpg'
    require(not (is_sheet and (args.start or args.duration is not None)),'起点和时长只适用于视频')
    short=360 if is_sheet else args.size
    size=(round(short*8/9)*2,short)
    if args.portrait:size=size[::-1]
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='.arc-') as tmp:
        work=Path(tmp)/('arc'+out.suffix.lower())
        if is_sheet:
            sheet(work,size,data,bounds,args.fps,face,asset)
        else:
            movie(work,size,data,bounds,args.fps,face,asset,inputs,args.start,args.duration)
        with work.open('rb') as src,out.open('xb') as target:
            shutil.copyfileobj(src,target)
    print(out.name)


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,OverflowError) as exc:
        raise SystemExit(f'Music Arc: {exc}') from None
