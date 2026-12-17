"""Reproducible file-based evaluation. No camera data or truth enters the solver."""
import argparse
import csv
import json
from pathlib import Path
from time import perf_counter
import cv2 as cv
import numpy as np
from ar_wordsearch.grid import detect,project,rect
from ar_wordsearch.engine import Engine
from ar_wordsearch.reader import letters,ABC,scores,ranked
from ar_wordsearch.search import load_words,orient

ROOT = Path(__file__).resolve().parent
TRUTH = json.loads((ROOT/'examples/truth.json').read_text())
WORDS = load_words(ROOT/'words.txt')
FIRST = TRUTH['example_1.png']
ORIGINAL = cv.imread(str(ROOT/'examples/example_1.png'))
# Physical inner edge of the printed frame on the supplied 1240 x 1754 page.
INNER = np.float32([[99.5,249.5],[1139.5,249.5],[1139.5,1289.5],[99.5,1289.5]])
H,W = 720,1280


def scene(side=460,angle=0,tilt=0,tx=0,ty=0):
    """Project the first puzzle through a pinhole camera with f = 860 pixels."""
    a,t = np.deg2rad([angle,tilt])
    x,y = ((rect(2,2)-.5)*side).T
    z = 860/(860+x*np.sin(t))
    x,y = x*np.cos(t)*z,y*z
    dst = np.float32([W/2+tx+x*np.cos(a)-y*np.sin(a),
                      H/2+ty+x*np.sin(a)+y*np.cos(a)]).T.copy()
    M = cv.getPerspectiveTransform(INNER,dst)
    return cv.warpPerspective(ORIGINAL,M,(W,H),borderValue=(119,151,176)),dst


def measure(board,truth):
    if len(board)!=len(truth) or len(board[0])!=len(truth[0]):
        return 0
    return sum(a==b for a,b in zip(''.join(board),''.join(truth)))


def corner_error(engine,dst):
    if engine.pose is None or engine.state!='TRACK':
        return None
    return round(float(np.linalg.norm(engine.pose-dst,axis=1).mean()),3)


def csvfile(path,rows):
    with path.open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def run_stills(out):
    rows = []
    def test(name,img,truth,dst=None,save=False):
        e = Engine(WORDS)
        view = e.process(img,still=True)
        rows.append(dict(scene=name,state=e.state,correct=measure(e.board,truth),cells=len(''.join(truth)),
                  exact=sum(v['status']=='exact' for v in e.found.values()),
                  robot=e.found.get('ROBOT',{}).get('status','unread'),
                  corner_px=corner_error(e,dst) if dst is not None else None))
        if save:
            cv.imwrite(str(out/(name+'_overlay.jpg')),view,[cv.IMWRITE_JPEG_QUALITY,94])
            (out/(name+'.json')).write_text(json.dumps(e.report(),indent=1))
            if dst is not None and truth==FIRST and name.startswith('sim'):
                cv.imwrite(str(out/(name+'.png')),img)
    for name,truth in TRUTH.items():
        test(Path(name).stem,cv.imread(str(ROOT/'examples'/name)),truth,save=True)
    for i,(angle,tilt,side) in enumerate([(0,0,490),(35,18,415),(90,12,460),
            (138,20,380),(180,0,460),(224,28,410),(270,10,430),(310,14,450),
            (12,30,380),(-7,5,320)]):
        img,dst = scene(side,angle,tilt)
        if i==8:
            img = np.uint8(img*np.linspace(.25,1,W)[None,:,None])
        if i==9:
            img = np.clip(img+np.random.default_rng(42).normal(0,8,img.shape),0,255).astype('uint8')
        test(f'sim_{i:02d}',img,FIRST,dst,True)
    for pitch in [10,12,14,16,18,20,22,24,26,28,32,36,40,44,48]:
        test(f'pitch_{pitch}',*inputs(scene(pitch*10,8,0)))
    for tilt in range(0,76,5):
        test(f'tilt_{tilt}',*inputs(scene(420,0,tilt)))
    csvfile(out/'stills.csv',rows)
    print('Still results:',[(r['scene'],r['correct']) for r in rows])


def inputs(pair):
    return pair[0],FIRST,pair[1]


def stress(out):
    rng = np.random.default_rng(99)
    base,dst = scene(340,0,0)
    clean = cv.cvtColor(base,cv.COLOR_BGR2GRAY)
    # Fix geometry to isolate recognition from border detection.
    M = cv.getPerspectiveTransform(dst,rect(440,440))
    def warp(a):
        return cv.warpPerspective(a,M,(440,440))
    noisy = np.uint8(np.clip(clean+rng.normal(0,18,clean.shape),0,255))
    grad = np.uint8(clean*np.clip(.57+(np.arange(W)-640)/365,.12,1))
    rows,errors = [],[]
    cm = np.zeros((26,27),int)
    def trial(name,a,method='adaptive',ms=None):
        patch = warp(a)
        s = scores(patch,method)
        b = letters(s)
        raw = letters(scores(patch,method,False))
        rows.append(dict(test=name,PSNR_dB=round(cv.PSNR(clean,a),2) if name.startswith('noise') else '',
                         filter_ms=ms,NCC_correct=measure(raw,FIRST),enhanced_correct=measure(b,FIRST)))
        if name.startswith('blur'):
            for r,c in np.ndindex(10,10):
                truth,pred = FIRST[r][c],b[r][c]
                cm[ABC.index(truth),(ABC+'?').index(pred)] += 1
                if pred!=truth:
                    errors.append(dict(test=name,row=r,col=c,truth=truth,predicted=pred,
                                      top3=ranked(s[r,c])))
    trial('noise_input',noisy)
    for name,fn in [('Gaussian',lambda:cv.GaussianBlur(noisy,(5,5),1.1)),
                    ('median',lambda:cv.medianBlur(noisy,5)),
                    ('bilateral',lambda:cv.bilateralFilter(noisy,7,40,4))]:
        a = fn()
        times = []
        for _ in range(15):
            start = perf_counter()
            a = fn()
            times.append(1000*(perf_counter()-start))
        trial('noise_'+name,a,ms=round(float(np.median(times)),3))
    for method in ['otsu','adaptive']:
        trial('gradient_'+method,grad,method)
    for length in (3,5,7,9,11,13,15):
        trial(f'blur_{length}',cv.filter2D(clean,-1,np.ones((1,length),np.float32)/length))
    csvfile(out/'filters.csv',rows)
    csvfile(out/'mistakes.csv',errors)
    with (out/'confusion.csv').open('w',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['actual/predicted',*ABC,'?'])
        for ch,values in zip(ABC,cm):
            writer.writerow([ch,*values])
    print('Stress:',rows,'errors:',len(errors))


def video_frame(i):
    t = np.clip((i-24)/120,0,1)
    img,dst = scene(440+30*np.sin(t*6),26*np.sin(t*6),19*np.sin(t*5),115*np.sin(t*6))
    if 80<=i<116:
        # Cover exactly the top-right quarter in board coordinates.
        mask = project([[.5,0],[1,0],[1,.5],[.5,.5]],cv.getPerspectiveTransform(rect(2,2),dst))
        cv.fillConvexPoly(img,np.int32(mask),(98,146,209))
    if 144<=i<154:
        img.fill(173)
        dst = None
    if i>=154:
        img = cv.resize(SECOND,(960,720),interpolation=cv.INTER_AREA)
        img = cv.copyMakeBorder(img,0,0,160,160,cv.BORDER_REPLICATE)
        dst = None
    return img,dst


SECOND = cv.imread(str(ROOT/'examples/example_2.jpg'))


def run_video(out,record):
    e = Engine(WORDS)
    log = []
    writer = None
    if record:
        writer = cv.VideoWriter(str(out/'synthetic_preview.mp4'),cv.VideoWriter_fourcc(*'mp4v'),24,(W,H))
        if not writer.isOpened():
            raise OSError('MP4 encoder unavailable')
    for i in range(204):
        img,dst = video_frame(i)
        start = perf_counter()
        view = e.process(img,fps=1000/np.median([r['ms'] for r in log[-30:]]) if log else 0)
        ms = 1000*(perf_counter()-start)
        if writer:
            cv.putText(view,'SYNTHETIC TEST   /   720p   /   24 fps playback',(18,30),0,.62,(32,30,24),2,cv.LINE_AA)
            writer.write(view)
        log.append(dict(frame=i,state=e.state,ms=round(ms,3),detected=int('detect' in e.times),
              correct=measure(e.board,FIRST if i<154 else TRUTH['example_2.jpg']),
              corner_px=corner_error(e,dst) if dst is not None else None,
              masked=int(e.covered.sum()) if e.covered is not None else 0,
              mask_correct=int(np.array_equal(e.covered, np.outer(np.arange(10)<5,np.arange(10)>=5))) if 80<=i<116 else '',
              **{name:e.times.get(name,0) for name in ['prep','detect','flow','read','project']}))
        if i in (35,96,189):
            cv.imwrite(str(out/f'track_{i}.jpg'),view)
    if writer:
        writer.release()
    csvfile(out/'frames.csv',log)
    errors = [r['corner_px'] for r in log if r['corner_px'] is not None]
    summary = dict(frames=len(log),median_processing_fps=round(1000/float(np.median([r['ms'] for r in log])),2),
          p95_processing_ms=round(float(np.percentile([r['ms'] for r in log],95)),2),
          detections=e.detections,stable_detections=sum(r['detected'] for r in log[:24]),
          stable_frames=24,searches=e.searches,reads=e.reads,
          median_corner_px=round(float(np.median(errors)),3) if errors else None,
          p95_corner_px=round(float(np.percentile(errors,95)),3) if errors else None,
          tracked_while_covered=sum(r['state']=='TRACK' for r in log[80:116]),
          exact_quarter_masks=sum(r['mask_correct'] for r in log[80:116]),covered_frames=36,final_correct=log[-1]['correct'],opencv=cv.__version__,numpy=np.__version__)
    (out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)


if __name__=='__main__':
    arg = argparse.ArgumentParser()
    arg.add_argument('--out',type=Path,default=ROOT/'evaluation')
    arg.add_argument('--preview',action='store_true')
    args = arg.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    run_stills(args.out)
    stress(args.out)
    run_video(args.out,args.preview)
