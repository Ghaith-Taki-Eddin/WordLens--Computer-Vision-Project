"""Draw once in board space, then project only the board's bounding region."""
import cv2 as cv
import numpy as np
from .grid import PITCH,ink
from .arabic import label_mask

# BGR, shared by the highlighter layer and the video legend.
COLORS = [(70,83,248),(246,149,35),(96,195,34),(15,167,246),(218,97,163),
          (164,182,0),(178,62,233),(40,145,174),(203,115,74),(120,211,182)]


def layer(grid,found,free=False,alternative=0):
    out = np.zeros((*grid.size[::-1],4),np.uint8)
    for i,info in enumerate(found.values()):
        color = COLORS[i%len(COLORS)]
        paths = info['paths']
        if free and paths:
            paths = [paths[alternative%len(paths)]]
        for path in paths:
            points = [(c*PITCH+PITCH//2,r*PITCH+PITCH//2) for r,c in path['cells']]
            if free:
                cv.polylines(out,[np.int32(points)],False,(*color,130),int(.47*PITCH),cv.LINE_AA)
                cv.circle(out,points[0],12,(*color,152),-1,cv.LINE_AA)
                if len(points)>1:
                    cv.arrowedLine(out,points[-2],points[-1],(*color,211),4,cv.LINE_AA,tipLength=.31)
            else:
                cv.line(out,points[0],points[-1],(*color,118 if not path['changed'] else 76),
                        int(.65*PITCH),cv.LINE_AA)
    return out


def visibility(warp,reference):
    """Estimate covered cells from new ink, missing strokes and local color changes."""
    y = cv.cvtColor(warp,cv.COLOR_BGR2GRAY)
    y0 = cv.cvtColor(reference,cv.COLOR_BGR2GRAY)
    rows,cols = np.array(y.shape)//PITCH
    def pool(a):
        return cv.resize(a,(int(cols),int(rows)),interpolation=cv.INTER_AREA)
    a,b = ink(y),ink(y0)
    kernel = np.ones((5,5),np.uint8)
    added = cv.subtract(a,cv.dilate(b,kernel))
    missing = cv.subtract(b,cv.dilate(a,kernel))
    change = pool(cv.bitwise_or(added,missing))
    chroma = cv.cvtColor(warp,cv.COLOR_BGR2YCrCb)[:,:,1:]
    chroma0 = cv.cvtColor(reference,cv.COLOR_BGR2YCrCb)[:,:,1:]
    color = pool(cv.absdiff(chroma,chroma0)).max(2)
    delta = pool(y).astype(np.float32)-pool(y0)
    dark = delta-np.median(delta)<-45
    covered = (color>16)|dark|(change>17)|((pool(b)>12)&(pool(a)<7))
    # Large-scale changes of glyphs can leave the border at exactly the
    # same pose. Use a second, less tolerant comparison for page replacement.
    mismatch = pool(cv.absdiff(a,b))
    return covered, float(((change>9)|((mismatch>16)&(change>3))).mean())


def composite(frame,grid,canvas,covered):
    x,y,w,h = cv.boundingRect(grid.q)
    x1,y1 = max(0,x),max(0,y)
    x2,y2 = min(x+w,frame.shape[1]),min(y+h,frame.shape[0])
    if x2<=x1 or y2<=y1:
        return
    H = np.array([[1.,0,-x1],[0,1,-y1],[0,0,1]])@grid.inverse
    if covered.any():
        canvas = canvas.copy()
        canvas[cv.resize(covered.astype(np.uint8),grid.size,interpolation=cv.INTER_NEAREST)>0] = 0
    patch = cv.warpPerspective(canvas,H,(x2-x1,y2-y1))
    roi = frame[y1:y2,x1:x2]
    alpha = patch[:,:,3].astype(np.float32)/255
    for i in range(3):
        roi[:,:,i] = roi[:,:,i]*(1-alpha)+patch[:,:,i]*alpha


def legend(out,engine,fps,debug=False):
    """Fit the legend and measured times to the frame, wrapping long lists."""
    h,w = out.shape[:2]
    scale = max(.32,min(.65,w/1800))
    def put(s,x,y,color=(242,246,255),size=scale):
        cv.putText(out,s,(x,y),cv.FONT_HERSHEY_SIMPLEX,size,color,1,cv.LINE_AA)
    if debug and engine.grid:
        g = engine.grid
        cv.polylines(out,[np.int32(g.q)],True,(0,196,255),2)
        for cell in g.cells():
            cv.circle(out,tuple(map(int,cell['xy'])),2,(255,122,0),-1)
        if engine.points is not None:
            for x,y in engine.points/engine.scale:
                cv.circle(out,(int(x),int(y)),2,(46,215,56),-1)
    line = int(33*scale+8)
    stats = f'{engine.state}   {fps:.1f} FPS'
    if engine.grid:
        stats += f'   {engine.grid.rows}x{engine.grid.cols}'
    if engine.found:
        stats += '   %d/%d exact'%(sum(t['status']=='exact' for t in engine.found.values()),len(engine.found))
    labels = []
    x,row = 14,1
    for i,(word,info) in enumerate(engine.found.items()):
        status = info['status']
        suffix = {'exact':'','absent':' -','uncertain':' ?'}[status]
        total = len(info['paths'])
        if engine.free and total>1:
            suffix += f' {engine.alternative%total+1}/{total}'
        mask = label_mask(word,line) if engine.lang=='ar' else None
        name = word+suffix if mask is None else suffix
        color = (160,166,182) if status=='absent' else COLORS[i%len(COLORS)]
        length = cv.getTextSize(name,cv.FONT_HERSHEY_SIMPLEX,scale,1)[0][0]+29
        if mask is not None:
            length += mask.shape[1]+4
        if x+length>w and x>14:
            x,row = 14,row+1
        labels.append((x,row,color,name,mask))
        x += length
    height = (row+1 if labels else 1)*line+8
    cv.rectangle(out,(0,h-height),(w,h),(40,26,15),-1)
    put(stats,14,h-height+line-3)
    for x,row,color,name,mask in labels:
        y = h-height+(row+1)*line-3
        cv.circle(out,(x+4,y-5),5,color,-1,cv.LINE_AA)
        if mask is not None:
            mh,mw = mask.shape
            y0,x0 = y+4-mh,x+15
            if y0>=0 and x0+mw<=w:
                roi = out[y0:y0+mh,x0:x0+mw]
                alpha = mask[:,:,None].astype(np.float32)/255
                roi[:] = roi*(1-alpha)+np.float32(color)*alpha
            x += mw+4
        put(name,x+15,y,color)
    if debug:
        cv.rectangle(out,(0,0),(w,line+8),(40,26,15),-1)
        put('ms   '+'   '.join(f'{k} {v:.1f}' for k,v in engine.times.items()),10,line-3,size=scale*.82)
    return out
