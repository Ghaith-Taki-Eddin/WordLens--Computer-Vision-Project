"""Find a rectangular border with two regular, populated axes of letters."""
from dataclasses import dataclass
import cv2 as cv
import numpy as np

PITCH = 44
DIRS = [(i,j) for i in (-1,0,1) for j in (-1,0,1) if i or j]


def ordered(points):
    """Clockwise in image space. Reading later resolves the cyclic ambiguity."""
    p = np.float32(points).reshape(4,2)
    x,y = (p-p.mean(0)).T
    p = p[np.argsort(np.arctan2(y,x))]
    return np.roll(p,-np.argmin(p.sum(1)),axis=0)


def rect(h,w):
    return np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]])


def project(p,H):
    return cv.perspectiveTransform(np.float32(p).reshape(-1,1,2),H).reshape(-1,2)


@dataclass
class Grid:
    q: np.ndarray
    rows: int
    cols: int
    score: float

    @property
    def size(self):
        return self.cols*PITCH, self.rows*PITCH

    @property
    def H(self):
        return cv.getPerspectiveTransform(np.float32(self.q),rect(*self.size[::-1]))

    @property
    def inverse(self):
        return np.linalg.inv(self.H)

    def warp(self,frame):
        return cv.warpPerspective(frame,self.H,self.size)

    def turn(self,k):
        self.q = np.roll(self.q,-k,axis=0)
        if k%2:
            self.rows,self.cols = self.cols,self.rows

    def cells(self):
        idx = list(np.ndindex(self.rows,self.cols))
        xy = project([(PITCH*(c+.5)-.5,PITCH*(r+.5)-.5) for r,c in idx], self.inverse)
        return [dict(row=r,col=c,xy=p.tolist(),neighbors=[
                (r+i,c+j) for i,j in DIRS if 0<=r+i<self.rows and 0<=c+j<self.cols])
                for (r,c),p in zip(idx,xy)]


def ink(gray):
    return cv.adaptiveThreshold(cv.GaussianBlur(gray,(3,3),0),255,
            cv.ADAPTIVE_THRESH_GAUSSIAN_C,cv.THRESH_BINARY_INV,31,9)


def clean_rules(bw):
    """Remove long internal rulings and remnants of the outside border."""
    out = bw.copy()
    h,w = out.shape
    for shape in [(1,w//4),(h//4,1)]:
        lines = cv.morphologyEx(out,cv.MORPH_OPEN,np.ones(shape,np.uint8))
        out[cv.dilate(lines,np.ones((3,3),np.uint8))>0] = 0
    return out


def periodic(profile):
    n = len(profile)
    # First harmonic of the ink projection for every allowed count.
    spectrum = np.fft.rfft(profile)[8:17]
    a = np.arange(8,17)
    f = -spectrum.real / max(1,profile.sum())
    best = f.argmax()
    return int(a[best]),float(f[best])


def inspect(gray,q):
    N = 384
    H = cv.getPerspectiveTransform(q,rect(N,N))
    patch = cv.warpPerspective(gray,H,(N,N))
    bw = clean_rules(ink(patch))
    bw[:11] = bw[-11:] = 0
    bw[:,:11] = bw[:,-11:] = 0
    r,y = periodic(bw.sum(1))
    c,x = periodic(bw.sum(0))
    if min(x,y)<.16:
        return None
    # A title, page margin, or empty grid fails this occupancy check.
    counts = cv.resize(bw,(c,r),interpolation=cv.INTER_AREA)/255.
    valid = np.mean((counts>.024)&(counts<.51))
    if valid < .78:
        return None
    return Grid(q,r,c,float(x+y+valid))


def detect(gray):
    scale = min(1.,800/max(gray.shape))
    small = cv.resize(gray,None,fx=scale,fy=scale,interpolation=cv.INTER_AREA)
    h,w = small.shape
    masks = [ink(small),cv.threshold(small,0,255,cv.THRESH_BINARY_INV|cv.THRESH_OTSU)[1]]
    candidates = []
    seen = []
    for mask in masks:
        contours = cv.findContours(mask,cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)[-2]
        for contour in contours:
            if cv.contourArea(contour)<.023*w*h:
                continue
            poly = cv.approxPolyDP(contour,.02*cv.arcLength(contour,True),True)
            if len(poly)!=4 or not cv.isContourConvex(poly):
                continue
            q = (ordered(poly)+.5)/scale-.5
            side = np.linalg.norm(q-np.roll(q,1,axis=0),axis=1)
            if min(side)<100 or max(side)>3.2*min(side):
                continue
            if any(np.max(abs(q-prev))<1.6 for prev in seen):
                continue
            seen.append(q.copy())
            win = int(np.clip(min(side)*.006,2,7))
            refined = cv.cornerSubPix(gray,q.copy(),(win,win),(-1,-1),
                       (cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,25,.03))
            if np.max(abs(refined-q))<win*1.5:
                q = refined
            grid = inspect(gray,q)
            if grid is not None:
                candidates.append(grid)
    return max(candidates,key=lambda g:g.score,default=None)
