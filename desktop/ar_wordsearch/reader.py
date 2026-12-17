"""Template matching only. No fitted weights, OCR engine or training data."""
from pathlib import Path
from string import ascii_uppercase as ABC
from functools import lru_cache
import cv2 as cv
import numpy as np
from .grid import PITCH,clean_rules,ink


def tiles(image,pitch):
    h,w = image.shape
    return image.reshape(h//pitch,pitch,w//pitch,pitch).transpose(0,2,1,3)


def templates():
    # A typeset A-Z sheet in seven print faces and four OpenCV stroke fonts.
    sheet = cv.imread(str(Path(__file__).with_name('alphabet.png')),0)
    for row in tiles(255-sheet,96):
        for cell in row:
            yield cell
    for face in (cv.FONT_HERSHEY_SIMPLEX,cv.FONT_HERSHEY_DUPLEX,
                 cv.FONT_HERSHEY_COMPLEX,cv.FONT_HERSHEY_TRIPLEX):
        for thickness in (3,6):
            for ch in ABC:
                a = np.zeros((96,96),np.uint8)
                cv.putText(a,ch,(8,76),face,2.4,255,thickness,cv.LINE_AA)
                yield a


def feature(cell):
    """Isolate the main connected component, preserve relative stroke geometry."""
    binary = (cell>127).astype(np.uint8)
    n,labels,stats,_ = cv.connectedComponentsWithStats(binary)
    if n==1:
        return np.zeros((28,28),np.float32),1.,0
    i = stats[1:,cv.CC_STAT_AREA].argmax()+1
    x,y,w,h,_ = stats[i]
    mask = np.uint8(labels[y:y+h,x:x+w]==i)*255
    ratio = w/h
    holes = sum(cv.contourArea(c)>.018*w*h for c in
                cv.findContours(mask,cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)[-2])-1
    # A small range of stretch makes the score less sensitive to font width.
    width = max(3,round(24*min(1,(ratio/.82)**.72)))
    height = max(3,round(24*min(1,(1.18/ratio)**.72)))
    a = np.zeros((28,28),np.float32)
    y,x = (28-height)//2,(28-width)//2
    a[y:y+height,x:x+width] = cv.resize(mask,(width,height),interpolation=cv.INTER_AREA)
    a = cv.GaussianBlur(a,(5,5),.95)
    a -= a.mean()
    return a/max(float(np.linalg.norm(a)),1.),ratio,max(0,holes)


def features(cells):
    a,r,h = zip(*(feature(cell) for cell in cells))
    return np.stack(a).reshape(len(a),-1), np.float32(r), np.int32(h)


@lru_cache(maxsize=1)
def bank():
    return features(templates())


def scores(warp,method='adaptive',extra=True):
    bw = (ink(warp) if method=='adaptive' else
          cv.threshold(warp,0,255,cv.THRESH_BINARY_INV|cv.THRESH_OTSU)[1])
    cells = tiles(clean_rules(bw),PITCH)
    a,r,h = features(cell[4:-4,4:-4] for row in cells for cell in row)
    b,br,bh = bank()
    # Vectorized normalized cross-correlation with each centered template.
    sim = a @ b.T
    if extra:
        sim -= .065*np.minimum(abs(np.log(r[:,None]/br)),1.)
        sim -= .04*(h[:,None]!=bh)
    return sim.reshape(*cells.shape[:2],-1,26).max(axis=2)


def alphabet(s):
    if s.shape[-1]==28:
        from .arabic import AR
        return AR
    return ABC


def letters(s):
    ABC = alphabet(s)
    return [''.join(ABC[i] if v.max()>.32 else '?' for i,v in zip(row.argmax(1),row)) for row in s]


def ranked(v):
    ABC = alphabet(v)
    return [(ABC[i],round(float(v[i]),4)) for i in np.argsort(-v)[:3]]


def vote(frames):
    """Pool soft scores, giving each frame one equal top-choice vote."""
    s = np.mean(frames,axis=0)
    freq = np.mean([np.eye(s.shape[-1],dtype=np.float32)[f.argmax(2)] for f in frames],axis=0)
    return s-.045*(1-freq)
