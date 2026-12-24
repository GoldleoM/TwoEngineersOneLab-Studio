"""Render independent chunks and check the decoded master, audio and subtitles."""
import json, math, subprocess, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import av
import numpy as np
from PIL import Image
from imageio_ffmpeg import get_ffmpeg_exe
from channel_art import render,sk

MOVIE='TwoEngineersOneLab.mp4'

def sheet(data,out):
    times=[s['start']+u*(s['end']-s['start']) for s in data['shots'] for u in (.25,.78)]
    cols=min(7,len(times))
    img=Image.new('RGB',(180*cols,320*math.ceil(len(times)/cols)))
    for i,t in enumerate(times):
        frame=render(data,t,.5).toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
        img.paste(Image.fromarray(frame).resize((180,320)),(180*(i%cols),320*(i//cols)))
    img.save(out/'storyboard.jpg',quality=95)
    cover=min(data['duration']-.01,data.get('cover_second',times[0]))
    pic=render(dict(data,caps=[]),cover).toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
    Image.fromarray(pic).convert('RGB').save(out/'cover.jpg',quality=94)

def part(job):
    dest,data,start,stop=job
    with av.open(str(dest),'w') as enc:
        st=enc.add_stream('libx264',rate=30)
        st.width,st.height,st.pix_fmt=1080,1920,'yuv420p'
        st.options={'preset':'veryfast','crf':'16','threads':'2','bf':'0'}
        for j in range(start,stop):
            image=render(data,j/30)
            pixels=(np.asarray(image) if image.colorType()==sk.ColorType.kBGRA_8888_ColorType
                    else image.toarray(colorType=sk.ColorType.kBGRA_8888_ColorType))
            frame=av.VideoFrame.from_ndarray(pixels,format='bgra')
            frame.pts=j-start
            for packet in st.encode(frame):enc.mux(packet)
        for packet in st.encode():enc.mux(packet)
    return dest.name

def verify(file,data):
    with av.open(str(file)) as movie:
        video=movie.streams.video[0]
        if (video.width,video.height,video.average_rate)!=(1080,1920,30):
            raise ValueError('Unexpected video dimensions or rate')
        n=0
        for f in movie.decode(video=0):
            if n%30==0 and f.to_ndarray(format='gray')[::8,::8].std()<12:
                raise ValueError(f'Blank frame at {n}')
            n+=1
    if n!=math.ceil(data['duration']*30):raise ValueError('Missing frames')
    raw=subprocess.check_output([get_ffmpeg_exe(),'-v','error','-xerror','-i',str(file),
        '-map','0:a','-ar','48000','-ac','2','-f','f32le','-'])
    a=np.frombuffer(raw,dtype='<f4').reshape(-1,2)
    if abs(len(a)/48000-n/30)>.045 or not np.isfinite(a).all() or np.max(abs(a))>=1 or min(a.std(axis=0))<.01:
        raise ValueError('Audio length or level failed verification')
    prev=0
    for start,end,line,_ in data['caps']:
        if not (prev<=start<end<=data['duration'] and line):raise ValueError('Caption overlap or missing text')
        prev=end
    return dict(frames=n,seconds=round(n/30,3),captions=len(data['caps']),peak=round(float(np.max(abs(a))),4))

def encode(out,data):
    count=math.ceil(data['duration']*30)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        d=Path(tmp)
        jobs=[(d/f'section{i}.mp4',data,i,min(i+60,count)) for i in range(0,count,60)]
        with ProcessPoolExecutor(max_workers=4) as pool:
            names=list(pool.map(part,jobs))
        manifest=d/'cuts.txt'
        manifest.write_text(''.join(f"file '{n}'\n" for n in names),encoding='ascii')
        subprocess.run([get_ffmpeg_exe(),'-loglevel','error','-f','concat','-i',str(manifest),
            '-i',str(out/'mix.wav'),'-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',str(d/MOVIE)],check=True)
        report=verify(d/MOVIE,data)
        (d/MOVIE).replace(out/MOVIE)
        print(out.name,report,flush=True)
        return report

if __name__=='__main__':
    import sys
    for out in map(Path,[a for a in sys.argv[1:] if a!='--video']):
        data=json.loads((out/'edit.json').read_text())
        sheet(data,out)
        if '--video' in sys.argv:encode(out,data)
