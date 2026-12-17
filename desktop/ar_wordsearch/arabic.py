"""B1: isolated Arabic body templates followed by dot disambiguation."""
from functools import lru_cache
from pathlib import Path
import cv2 as cv
import numpy as np
from .reader import feature, tiles

AR = 'ابتثجحخدذرزسشصضطظعغفقكلمنهوي'
# Positive means above the body, negative below. Kaf's internal stroke is not a dot.
DOTS = dict.fromkeys(AR,0)
DOTS.update({'ب':-1,'ت':2,'ث':3,'ج':-1,'خ':1,'ذ':1,'ز':1,'ش':3,'ض':1,
             'ظ':1,'غ':1,'ف':1,'ق':2,'ن':1,'ي':-2})
FAMILIES = ('ا','بتثني','جحخ','دذ','رز','سش','صض','طظ','عغ','فق','ك','ل','م','ه','و')


@lru_cache(maxsize=1)
def sheet():
    return tiles(255-cv.imread(str(Path(__file__).with_name('arabic.png')),0),96)


def split(cell):
    """Return foreground body, detached marks, and signed estimated dot count."""
    binary = cv.threshold(cell,0,255,cv.THRESH_BINARY|cv.THRESH_OTSU)[1]
    n,labels,stats,centers = cv.connectedComponentsWithStats(binary)
    if n==1:
        return binary,binary,0
    main = 1+stats[1:,4].argmax()
    body = np.uint8(labels==main)*255
    dots = np.zeros_like(binary)
    x,y,w,h,area = stats[main]
    counts = [0,0]
    for i in range(1,n):
        if i==main:
            continue
        left,top,width,height,size = stats[i]
        if size < max(2,.012*area) or size>.62*area or width>1.3*w:
            continue
        # A pair may fuse into a horizontal bar, a triple into a compact triangle.
        amount = 1
        if width/height>1.56:
            amount = 2
        elif size/area>.215 and width>max(.25*w,4) and height>.25*h:
            amount = 3
        above = centers[i,1]<centers[main,1]
        counts[int(above)] += amount
        dots[labels==i] = 255
    sign = 1 if counts[1]>=counts[0] else -1
    count = min(max(counts),3)
    # When one pair touches, use the whole constellation. A triangular
    # arrangement covers two vertical levels, unlike a horizontal pair.
    if count:
        _,_,dw,dh = cv.boundingRect(dots)
        if sign>0 and w>1.55*h and dh>=.14*len(cell) and dw>=.16*len(cell) and dh>.63*dw:
            count = 3
        elif dw>=1.65*dh and dw>.15*len(cell) and count!=1:
            count = 2
    return body,dots,sign*count


def describe(cell):
    body,marks,count = split(cell)
    f,r,_ = feature(body)
    # A shape descriptor of the detached marks handles printed ligatures of dots.
    mark,ratio,_ = feature(marks)
    return f.ravel(),r,count,mark.ravel(),ratio


@lru_cache(maxsize=1)
def references():
    data = [describe(cell) for row in sheet() for cell in row]
    return tuple(np.asarray(x,np.float32) for x in zip(*data))


def extract(warp,rows,cols):
    pitch = warp.shape[0]//rows
    assert pitch*cols==warp.shape[1]
    margin = max(2,int(pitch*.067))
    cells = tiles(255-warp,pitch)
    return [cell[margin:-margin,margin:-margin] for row in cells for cell in row]


def scores_ar(warp,rows,cols,details=False):
    cells = extract(warp,rows,cols)
    a,r,n,d,dr = (np.asarray(x,np.float32) for x in zip(*(describe(c) for c in cells)))
    b,br,bn,bd,bdr = references()
    # Stage 1. Compare only the main connected component. Keep the best face per letter.
    sim = a @ b.T - .12*np.minimum(abs(np.log(r[:,None]/br)),1.5)
    body = sim.reshape(len(cells),-1,len(AR)).max(1)
    group = np.empty_like(body)
    for family in FAMILIES:
        idx = [AR.index(ch) for ch in family]
        group[:,idx] = body[:,idx].max(1,keepdims=True)
    # Stage 2. Compare the number and side of dots. Shape helps when two dots touch.
    # Kaf has a small interior stroke. Treat it as part of the glyph if
    # the main body is an unambiguous match for the upright kaf outline.
    kaf = AR.index('ك')
    n[(body.argmax(1)==kaf)&(body[:,kaf]>.8)] = 0
    expected = np.array([DOTS[ch] for ch in AR])
    dot_fit = d @ bd.T - .08*abs(np.log(dr[:,None]/bdr))
    dot_fit[:,bn==0] = 0
    dot_fit = dot_fit.reshape(len(cells),-1,len(AR)).max(1)
    penalty = np.where(n[:,None]==expected,0.,
                np.where(n[:,None]*expected>0,.095,.32))
    score = .71*body + .29*group - penalty + .08*(dot_fit-.87)*(expected!=0)
    score = np.clip(score,-1,1).astype(np.float32).reshape(rows,cols,len(AR))
    if details:
        return score,n.astype(int).reshape(rows,cols)
    return score


@lru_cache(maxsize=1)
def forms():
    return tiles(cv.imread(str(Path(__file__).with_name('rtl.png')),0),90)


@lru_cache(maxsize=128)
def label_mask(word,height):
    """Assemble contextual glyphs right-to-left on a shared baseline."""
    parts = []
    nonjoining = 'ادذرزو'
    for i,ch in enumerate(word):
        previous = i>0 and word[i-1] not in nonjoining
        following = i+1<len(word) and ch not in nonjoining
        glyph = forms()[int(previous)+2*int(following),AR.index(ch)]
        left,_,width,_ = cv.boundingRect(glyph)
        parts.append(glyph[:,left:left+width])
        if not following:
            parts.append(np.zeros((90,6),np.uint8))
    strip = np.hstack(parts[::-1])[9:83]
    return cv.resize(strip,(max(1,round(strip.shape[1]*height/74)),height),interpolation=cv.INTER_AREA)
