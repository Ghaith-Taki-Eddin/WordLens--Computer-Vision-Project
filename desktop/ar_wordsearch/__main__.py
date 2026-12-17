"""Run with python -m ar_wordsearch --source 0 --words words.txt."""
import argparse
import csv
from collections import deque
from datetime import datetime
import json
from pathlib import Path
from time import perf_counter
import cv2 as cv
import numpy as np
from .engine import Engine
from .search import load_words


class VideoSource:
    extensions = {'.png','.jpg','.jpeg','.bmp','.tif','.tiff','.webp'}

    def __init__(self,source):
        path = Path(source)
        self.live = source.isdecimal()
        self.stills = path.is_dir() or path.suffix.lower() in self.extensions
        self.cap = None
        self.rate = 30.
        if self.stills:
            self.files = sorted(f for f in path.iterdir() if f.suffix.lower() in self.extensions
                                and 'solution' not in f.stem.lower()) if path.is_dir() else [path]
            if not self.files:
                raise ValueError('No input images in '+source)
        else:
            self.cap = cv.VideoCapture(int(source) if self.live else source)
            if not self.cap.isOpened():
                raise ValueError('Cannot open '+source+'. Check the path or camera permission.')
            if self.live:
                self.cap.set(cv.CAP_PROP_FRAME_WIDTH,1280)
                self.cap.set(cv.CAP_PROP_FRAME_HEIGHT,720)
            rate = self.cap.get(cv.CAP_PROP_FPS)
            if 1<=rate<=120:
                self.rate = rate

    def __iter__(self):
        if self.stills:
            for path in self.files:
                frame = cv.imread(str(path))
                if frame is None:
                    raise ValueError('Cannot read '+str(path))
                yield path.stem,frame
        else:
            count = 0
            while True:
                ok,frame = self.cap.read()
                if not ok:
                    if not count:
                        raise ValueError('Could not decode the first frame.')
                    break
                count += 1
                yield f'frame_{count:06d}',frame

    def close(self):
        if self.cap is not None:
            self.cap.release()


def save(directory,name,raw,view,e):
    directory.mkdir(exist_ok=True,parents=True)
    for suffix,data in [('_raw',raw),('_overlay',view)]:
        if not cv.imwrite(str(directory/(name+suffix+'.png')),data):
            raise OSError('Could not save snapshot')
    (directory/(name+'.json')).write_text(json.dumps(e.report(),indent=1,ensure_ascii=False),encoding='utf-8')
    print(name,e.state,{k:v['status'] for k,v in e.found.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',default='0',help='camera number, video, image or folder')
    parser.add_argument('--words',default='words.txt')
    parser.add_argument('--lang',choices=['en','ar'],default='en')
    parser.add_argument('--free',action='store_true',help='allow bends, press N to cycle paths')
    parser.add_argument('--mirror',action='store_true',help='mirror the camera view before drawing the legend')
    parser.add_argument('--debug',action='store_true')
    parser.add_argument('--headless',action='store_true',help='no interactive window')
    parser.add_argument('--metrics',type=Path,help='write per-frame processing times as CSV')
    parser.add_argument('--record',type=Path,help='write the annotated video to an MP4 file')
    parser.add_argument('--output',type=Path,default=Path('captures'))
    parser.add_argument('--limit',type=int,default=0,help='stop after N frames (0 means to EOF)')
    parser.add_argument('--every',type=int,default=0,help='export a snapshot every N video frames')
    args = parser.parse_args()
    if args.record and (args.record.exists() or args.record.suffix.lower()!='.mp4'):
        parser.error('Choose an unused .mp4 filename for --record.')
    e = Engine(load_words(args.words,args.lang),args.mirror,args.lang,args.free)
    src = VideoSource(args.source)
    writer = None
    fps = deque(maxlen=30)
    debug = args.debug
    run = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    title = 'AR Word Search | Q quit  Space pause/next  S save  D debug  R reset  N paths'
    elapsed = []
    metrics = None
    if args.metrics:
        if args.metrics.suffix.lower()!='.csv' or args.metrics.exists():
            parser.error('Choose an unused .csv filename for --metrics.')
        args.metrics.parent.mkdir(exist_ok=True,parents=True)
        metrics = args.metrics.open('x',newline='')
        log = csv.writer(metrics)
        log.writerow(['input','state','width','height','processing_ms','flow_error_px',
                      'prep_ms','detect_ms','flow_ms','read_ms','project_ms'])
    try:
        for name,frame in src:
            start = perf_counter()
            view = e.process(frame,src.stills,debug,float(np.median(fps)) if fps else 0)
            seconds = perf_counter()-start
            elapsed.append(seconds)
            fps.append(1/seconds)
            if metrics:
                log.writerow([name,e.state,frame.shape[1],frame.shape[0],round(seconds*1000,3),
                              round(e.error,3),*[e.times.get(k,0) for k in ('prep','detect','flow','read','project')]])
            if args.record:
                if writer is None:
                    args.record.parent.mkdir(parents=True,exist_ok=True)
                    size = view.shape[1::-1]
                    writer = cv.VideoWriter(str(args.record),cv.VideoWriter_fourcc(*'mp4v'),src.rate,size)
                    if not writer.isOpened():
                        raise OSError('MP4 encoder unavailable')
                if view.shape[1::-1]!=size:
                    raise ValueError('Recording requires constant video dimensions.')
                writer.write(view)
            if src.stills or (args.every and e.frames%args.every==0):
                save(args.output,run+'_'+name,frame,view,e)
            if not args.headless:
                paused = src.stills
                while True:
                    factor = min(1.,1200/view.shape[1],800/view.shape[0])
                    cv.imshow(title,cv.resize(view,None,fx=factor,fy=factor,interpolation=cv.INTER_AREA))
                    delay = 1 if src.live else max(1,int(1000/src.rate-seconds*1000))
                    key = cv.waitKey(0 if paused else delay)&255
                    if key in (27,ord('q')) or cv.getWindowProperty(title,cv.WND_PROP_VISIBLE)<1:
                        return
                    if key==ord('s'):
                        save(args.output,run+'_'+name,frame,view,e)
                    elif key==ord('r'):
                        e.reset()
                        if src.stills:
                            view = e.process(frame,True,debug)
                        else:
                            break
                    elif key in (ord('n'),ord('N')):
                        e.next_path()
                        view = e.redraw(frame,debug)
                    elif key==ord('d'):
                        debug = not debug
                        view = e.redraw(frame,debug)
                    elif key==32 or (src.stills and key in (10,13)):
                        paused = not paused
                    if not paused:
                        break
            if args.limit and e.frames>=args.limit:
                break
    finally:
        src.close()
        if metrics:
            metrics.close()
        if writer is not None:
            writer.release()
        if not args.headless:
            cv.destroyAllWindows()
        if elapsed:
            print(f'{len(elapsed)} inputs | median processing {1/np.median(elapsed):.1f} FPS | '
                  f'{e.detections} detections | {e.reads} reads | {e.searches} searches')


if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,cv.error) as error:
        raise SystemExit(str(error))
