"""Compare the NumPy implementations to OpenCV on the two supplied puzzles."""
import json
from pathlib import Path
import cv2 as cv
import numpy as np
from ar_wordsearch.grid import detect, rect, ink
from . import core


def compare(image):
    g = detect(image)
    dst = rect(*g.size[::-1])
    H = core.dlt(g.q,dst)
    base = g.warp(image)
    custom = core.warp(image,H,g.size)
    diff = np.abs(custom.astype(float)-base)
    # Derive known correspondences on this image and deliberately corrupt a quarter.
    rng = np.random.default_rng(42)
    uv = rng.random((80,2))*(np.array(g.size)-1)
    src = core.project(uv,g.inverse)
    noisy = uv + rng.normal(0,.25,uv.shape)
    noisy[:20] = np.roll(noisy[:20], 1, axis=0)
    model, mask = core.ransac(src,noisy)
    baseline, ref_mask = cv.findHomography(src,noisy,cv.RANSAC,2)
    def rms(A,B):
        return float(np.mean(np.sum((A-B)**2,axis=1))**.5)
    patch = base[:92,:110]
    t = patch[6:38,6:38]
    corr = core.ncc(patch,t)
    ref = cv.matchTemplate(patch,t,cv.TM_CCOEFF_NORMED)
    binary = ink(base)
    K = np.ones((3,3),np.uint8)
    morph = {}
    for fn,operation in [(core.erode,cv.MORPH_ERODE),(core.dilate,cv.MORPH_DILATE),
                         (core.opening,cv.MORPH_OPEN),(core.closing,cv.MORPH_CLOSE)]:
        other = cv.morphologyEx(binary,operation,K)
        morph[fn.__name__] = int(np.count_nonzero(fn(binary,K)!=other))
    n,labels = core.components(binary)
    m,other = cv.connectedComponents(binary)
    # Compare partitions independently of the numeric order of their labels.
    pairs = np.unique(labels.astype(np.int64)*m+other)
    return dict(dlt_vs_opencv_rmse_px=rms(core.project(src,H),core.project(src,g.H)),
                ransac_inliers=int(mask.sum()),opencv_inliers=int(ref_mask.sum()),
                ransac_true_rmse_px=rms(core.project(src,model),uv),
                opencv_true_rmse_px=rms(core.project(src,baseline),uv),
                ransac_vs_opencv_rmse_px=rms(core.project(src,model),core.project(src,baseline)),
                warp_mae=float(diff.mean()),warp_max=float(diff.max()),
                ncc_max_abs=float(np.max(abs(corr-ref))),morph_mismatches=morph,
                components=n-1,opencv_components=m-1,identical_partition=bool(n==m==len(pairs)))


if __name__=='__main__':
    root = Path(__file__).resolve().parents[1]
    result = {name:compare(cv.imread(str(root/'examples'/name),0))
              for name in ('example_1.png','example_2.jpg')}
    print(json.dumps(result,indent=2))
    (root/'results/t6.json').write_text(json.dumps(result,indent=2))
