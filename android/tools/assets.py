"""One-time conversion of the parent project's printed references for the APK."""
from pathlib import Path
import cv2 as cv
import sys
import numpy as np
from string import ascii_uppercase
root = Path(__file__).resolve().parents[1]
src = Path(sys.argv[1]) if len(sys.argv)>1 else root.parent/'AR_WordSearch'
assets = root/'app/src/main/assets'
for file,name in [('examples/example_1.png','classic'),('examples/example_2.jpg','desk'),('bonus/bent.png','bend'),('bonus/arabic.png','arabic')]:
    a = cv.imread(str(src/file))
    if name=='classic': a=a[141:1391,:]
    if name=='desk': a=a[66:742,289:965]
    side=min(900,a.shape[0])
    a=cv.resize(a,(side,round(side*a.shape[1]/a.shape[0])),interpolation=cv.INTER_AREA)
    cv.imwrite(str(assets/(name+'.webp')),a,[cv.IMWRITE_WEBP_QUALITY,94])
for arabic in (False,True):
    a=cv.imread(str(src/'ar_wordsearch'/('arabic.png' if arabic else 'alphabet.png')),0)
    if not arabic:
        more = []
        for font in [0,2,3,4]:
            for thick in (3,5):
                row=[]
                for ch in ascii_uppercase:
                    glyph=np.full((96,96),255,np.uint8)
                    cv.putText(glyph,ch,(8,76),font,2.4,0,thick,cv.LINE_AA)
                    row.append(glyph)
                more.append(np.hstack(row))
        a=np.vstack([a,*more])
    a = cv.resize(a,(a.shape[1]//2,a.shape[0]//2),interpolation=cv.INTER_AREA)
    cv.imwrite(str(assets/('ar.png' if arabic else 'en.png')),a)
