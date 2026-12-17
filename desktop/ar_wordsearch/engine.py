"""Five-state video pipeline. The camera and individual photos share this engine."""
from time import perf_counter
import cv2 as cv
import numpy as np
from .grid import Grid,detect,project,PITCH
from .reader import scores,vote,ranked
from .search import orient
from .arabic import scores_ar
from .render import layer,visibility,composite,legend


def sharp(warp):
    """Reject weak edges and pronounced directional smear before a video read."""
    if cv.Laplacian(warp,cv.CV_32F).var() < 75:
        return False
    gx = cv.Sobel(warp,cv.CV_32F,1,0)
    gy = cv.Sobel(warp,cv.CV_32F,0,1)
    xy = np.mean(gx*gy)
    lo,hi = np.linalg.eigvalsh([[gx.var(),xy],[xy,gy.var()]])
    return lo > .34*hi


class Engine:
    def __init__(self,words,mirror=False,lang='en',free=False):
        self.lang,self.free = lang,free
        self.words,self.mirror = words,mirror
        self.detections = self.reads = self.searches = self.frames = 0
        self.reset()

    def reset(self):
        self.state = 'SEARCH'
        self.grid = self.prev = self.points = self.reference = None
        self.pose = self.conf = self.canvas = None
        self.board,self.samples,self.found = [],[],{}
        self.steady = self.changed = 0
        self.error = self.motion = 0.
        self.covered = None
        self.alternative = 0
        self.dot_counts = None

    def seed(self,small):
        mask = np.zeros_like(small)
        cv.fillConvexPoly(mask,np.int32(self.grid.q*self.scale),255)
        pts = cv.goodFeaturesToTrack(small,150,.012,8,mask=mask,blockSize=5)
        if pts is not None:
            self.points = pts.reshape(-1,2)
            self.anchor = project(self.points/self.scale,self.grid.H)
        else:
            self.points = None

    def follow(self,small):
        if self.points is None or len(self.points)<12 or small.shape!=self.prev.shape:
            return False
        pts,ok,err = cv.calcOpticalFlowPyrLK(self.prev,small,self.points,None,
                            winSize=(21,21),maxLevel=3)
        good = (ok.ravel()>0)&(err.ravel()<36)
        if good.sum()<12:
            return False
        src,dst = self.anchor[good],pts[good]
        H,mask = cv.findHomography(src,dst,cv.RANSAC,2.4)
        if H is None or mask.sum()<12 or mask.mean()<.48:
            return False
        keep = mask.ravel()>0
        self.anchor,self.points = src[keep],dst[keep]
        spread = cv.contourArea(cv.convexHull(self.anchor))
        if spread < .12*np.prod(self.grid.size):
            return False
        self.error = float(np.mean(np.linalg.norm(project(self.anchor,H)-self.points,axis=1))/self.scale)
        q = project(np.float32([[0,0],[self.grid.size[0]-1,0],
                                 [self.grid.size[0]-1,self.grid.size[1]-1],[0,self.grid.size[1]-1]]),H)/self.scale
        if not np.isfinite(q).all() or self.error>3.5 or not cv.isContourConvex(q):
            return False
        ratio = cv.contourArea(q)/max(1,cv.contourArea(self.grid.q))
        if not .62<ratio<1.6 or cv.contourArea(q)<.013*small.size/self.scale**2:
            return False
        self.motion = float(np.max(np.linalg.norm(q-self.grid.q,axis=1)))
        pitch = np.sqrt(cv.contourArea(q)/(self.grid.rows*self.grid.cols))
        self.steady = self.steady+1 if self.motion<.13*pitch else 0
        self.grid.q = q
        weight = .85 if self.motion>2 else .42
        self.pose = weight*q+(1-weight)*self.pose
        if len(self.points)<50:
            self.seed(small)
        return True

    def refine(self,gray):
        """Correct accumulated frame-to-frame drift against the initial clear view."""
        warp = self.grid.warp(gray)
        pts,ok,err = cv.calcOpticalFlowPyrLK(self.key_gray,warp,self.key_pts,None,
                                            winSize=(19,19),maxLevel=1)
        keep = (ok.ravel()>0)&(err.ravel()<26)
        if keep.sum()<20:
            return
        src = self.key_pts[keep]
        correction,mask = cv.findHomography(src,pts[keep],cv.RANSAC,1.8)
        if correction is None or mask.sum()<18 or mask.mean()<.55:
            return
        if cv.contourArea(cv.convexHull(src[mask.ravel()>0]))<.23*np.prod(self.grid.size):
            return
        old = self.grid.q.copy()
        q = project(old,self.grid.inverse@correction@self.grid.H)
        offset = q-old
        if np.max(abs(offset))<.32*np.sqrt(cv.contourArea(old)/(self.grid.rows*self.grid.cols)):
            self.grid.q = q
            self.pose += offset*.85
            self.anchor = project(self.points/self.scale,self.grid.H)

    def solve(self,warp,small):
        # Reuse the four directional score matrices until a stable vote is ready.
        if self.lang=='ar':
            dims = (self.grid.rows,self.grid.cols)
            readings = [scores_ar(np.rot90(warp,k),*dims[::(-1 if k%2 else 1)],details=True)
                        for k in range(4)]
            self.samples.append([s for s,_ in readings])
        else:
            self.samples.append([scores(np.rot90(warp,k)) for k in range(4)])
        self.reads += 1
        if len(self.samples)<self.target:
            return False
        combined = [vote(group) for group in zip(*self.samples)]
        _,k,self.board,self.found = orient(combined,self.words,self.free)
        if self.lang=='ar':
            self.dot_counts = readings[k][1]
        self.searches += 1
        self.conf = combined[k]
        self.grid.turn(k)
        self.pose = self.grid.q.copy()
        self.seed(small)
        self.canvas = layer(self.grid,self.found,self.free,self.alternative)
        self.samples.clear()
        self.state = 'TRACK'
        return True

    def next_path(self):
        if self.free and self.found:
            self.alternative += 1
            self.canvas = layer(self.grid,self.found,True,self.alternative)

    def redraw(self,frame,debug=False,fps=0):
        """Show another path without re-running tracking or recognition."""
        out = frame.copy()
        if self.state=='TRACK' and not self.changed:
            pose = Grid(self.pose,self.grid.rows,self.grid.cols,self.grid.score)
            composite(out,pose,self.canvas,self.covered)
        if self.mirror:
            out = cv.flip(out,1)
        return legend(out,self,fps or 1000/max(.01,self.times['total']),debug)

    def process(self,frame,still=False,debug=False,fps=0):
        start = last = perf_counter()
        self.times = {}
        def stamp(name):
            nonlocal last
            now = perf_counter()
            self.times[name] = round(1000*(now-last),3)
            last = now
        if still or self.state=='LOST':
            self.reset()
        self.frames += 1
        gray = cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
        self.scale = min(1.,800/max(gray.shape))
        small = cv.resize(gray,None,fx=self.scale,fy=self.scale,interpolation=cv.INTER_AREA)
        stamp('prep')
        if self.state=='SEARCH':
            self.detections += 1
            self.grid = detect(gray)
            if self.grid:
                self.pose = self.grid.q.copy()
                self.seed(small)
                self.state = 'READ' if still else 'LOCK'
            stamp('detect')
        elif not self.follow(small):
            self.reset()
            self.state = 'LOST'
            stamp('flow')
        else:
            if self.state=='LOCK' and self.steady>=2:
                self.state = 'READ'
            stamp('flow')
        self.prev = small
        if self.state=='READ':
            warp = self.grid.warp(gray)
            if still or (self.steady>=2 and sharp(warp)):
                self.target = 1 if still else 3
                if self.solve(warp,small):
                    self.reference = self.grid.warp(frame)
                    self.key_gray = cv.cvtColor(self.reference,cv.COLOR_BGR2GRAY)
                    self.key_pts = cv.goodFeaturesToTrack(self.key_gray,160,.015,12)
            else:
                self.samples.clear()
                self.state = 'LOCK'
            stamp('read')
        out = frame.copy()
        if self.state=='TRACK':
            if self.frames%4==0 and self.key_pts is not None:
                self.refine(gray)
            self.covered,change = visibility(self.grid.warp(frame),self.reference)
            self.changed = self.changed+1 if change>.46 or self.covered.mean()>.54 else 0
            if self.changed>=2:
                self.reset()
                self.state = 'LOST'
            elif not self.changed:
                pose = Grid(self.pose,self.grid.rows,self.grid.cols,self.grid.score)
                composite(out,pose,self.canvas,self.covered)
            stamp('project')
        if self.mirror:
            out = cv.flip(out,1)
        self.times['total'] = round((perf_counter()-start)*1000,3)
        legend(out,self,fps or 1000/max(.01,self.times['total']),debug)
        return out

    def report(self):
        data = dict(state=self.state,board=self.board,words=self.found,timing_ms=self.times,
                    frame=self.frames,flow_error_px=self.error,mirrored_display=self.mirror)
        data['language'] = self.lang
        data['mode'] = 'free' if self.free else 'straight'
        if self.free:
            data['displayed_path_index'] = {w:self.alternative%len(v['paths'])
                                             for w,v in self.found.items() if v['paths']}
        if self.grid:
            g = self.grid
            data.update(rows=g.rows,cols=g.cols,corners=g.q.tolist(),H=g.H.tolist(),
                        inverse=g.inverse.tolist(),cells=g.cells())
            if self.conf is not None:
                for c in data['cells']:
                    idx = c['row'],c['col']
                    if self.dot_counts is not None:
                        c['last_frame_signed_dots'] = int(self.dot_counts[idx])
                    top = ranked(self.conf[idx])
                    c.update(top3=top,confidence=top[0][1],covered=bool(self.covered[idx]))
        return data
