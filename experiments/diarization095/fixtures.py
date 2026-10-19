"""Assemble controlled synthetic speech; references never feed the diarizer."""
import argparse
import array
import subprocess
import sys
import wave
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from app.paths import media_tools
from experiments.diarization095.storage import atomic,read,sha


def main():
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path);args=parser.parse_args()
    directory=args.directory.resolve();ffmpeg,_=media_tools()
    phrases=read(directory/'phrases.json');samples={}
    for item in phrases:
        dest=directory/(item['id']+'-16k.wav')
        subprocess.run([ffmpeg,'-nostdin','-v','error','-y','-i',str(directory/(item['id']+'.wav')),
                        '-ac','1','-ar','16000','-c:a','pcm_s16le',str(dest)],check=True,
                       creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        with wave.open(str(dest),'rb') as stream:
            value=array.array('h');value.frombytes(stream.readframes(stream.getnframes()))
        samples[item['id']]=value
    mapping={x['id']:x for x in phrases}
    def save(name,order,mix=False):
        audio=array.array('h',[0]*8000);reference=[]
        for key in order:
            chunk=samples[key];start=len(audio)/16000
            audio.extend(chunk);reference.append(dict(start=start,end=len(audio)/16000,
                                                      **mapping[key]))
            audio.extend([0]*9600)
        if mix:
            # Overlay independently generated B speech on A, with explicit
            # ground truth. This evaluates failure limits; no label is supplied
            # to the pipeline and no overlap result is fabricated.
            offset=16000*2;chunk=samples['b1']
            for i,value in enumerate(chunk):
                j=offset+i
                if j>=len(audio):audio.append(0)
                audio[j]=max(-32768,min(32767,int(audio[j]*.6+value*.6)))
            reference.append(dict(start=offset/16000,end=(offset+len(chunk))/16000,**mapping['b1']))
        path=directory/(name+'.wav')
        if path.exists():raise FileExistsError(path)
        with wave.open(str(path),'wb') as stream:
            stream.setnchannels(1);stream.setsampwidth(2);stream.setframerate(16000);stream.writeframes(audio.tobytes())
        atomic(directory/(name+'.reference.json'),dict(synthetic=True,
               note='Windows installed TTS; phrase spans include synthesis silence, not manually annotated words.',
               media_sha256=sha(path),duration=len(audio)/16000,speakers=len(set(x['speaker'] for x in reference)),
               turns=reference))
    save('single',['a1','a2'])
    save('two',['a1','b1','a2','b2','a3'])
    save('three',['a1','b1','c1','a2','b2','a3'])
    save('overlap',['a1','a2'],mix=True)
    save('long', ['a1','b1','a2','b2','a3']*8)


if __name__=='__main__':main()
