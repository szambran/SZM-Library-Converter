#!/usr/bin/env python3
"""Generate original calibration tones; no third-party samples."""
import argparse, hashlib, json, math, wave, struct
from pathlib import Path

def generate(destination):
    destination=Path(destination)
    destination.mkdir(parents=True,exist_ok=False)
    manifest=[]
    rate=44100
    names=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
    for layer,cents,amp in [('Lo',-20,.25),('Med',0,.45),('Hi',20,.65)]:
        for i,note in enumerate(names):
            midi=60+i
            hz=440*2**((midi-69+cents/100)/12)
            path=destination/f'SZM_{layer}_{note}4.wav'
            data=bytearray()
            for j in range(rate*2):
                t=j/rate
                envelope=min(1,t/.04,(2-t)/.08)
                value=amp*envelope*(.8*math.sin(2*math.pi*hz*t)+.2*math.sin(4*math.pi*hz*t))
                data.extend(struct.pack('<h',round(32767*value)))
            with path.open('xb') as stream:
                with wave.open(stream,'wb') as w:
                    w.setparams((1,2,rate,0,'NONE','not compressed'))
                    w.writeframes(data)
            manifest.append(dict(file=path.name,midi=midi,layer=layer,cents=cents,frequency=hz,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    with (destination/'demo-manifest.json').open('x') as f:
        json.dump(manifest,f,indent=2)
    return manifest

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    args=parser.parse_args()
    print('Generated',len(generate(args.destination)),'original WAV files')
