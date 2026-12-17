"""Create deterministic printable B1 and B2 examples with independent truth files."""
from pathlib import Path
import json
import cv2 as cv
import numpy as np
from ar_wordsearch.arabic import AR,sheet
from ar_wordsearch.reader import ABC

ROOT = Path(__file__).resolve().parent/'bonus'
AR_WORDS = ['كتاب','قلم','مدرس','شمس','ورق','علم','صوت','ضباب','بحر','جبل']
EN_WORDS = ['CAMERA','PIXEL','KERNEL','FILTER','CORNER','VISION','MATRIX','EDGE','ROBOT','LIGHT']


def arabic_board():
    rng = np.random.default_rng(42)
    board = rng.choice(list(AR),(10,10))
    for k,word in enumerate(AR_WORDS):
        # The first character occupies the rightmost cell of the word.
        end = 9-(k*3)%5
        for j,ch in enumerate(word):
            board[k,end-j] = ch
    for ch in AR:
        if ch not in board:
            for i in range(10):
                if np.sum(board==board[i,0])>1:
                    board[i,0] = ch
                    break
    return [''.join(row) for row in board]


def bent_board():
    rng = np.random.default_rng(10)
    board = rng.choice(list(ABC),(16,16))
    moves = [(0,0),(0,1),(1,1),(1,2),(2,2),(2,3)]
    for i,word in enumerate(EN_WORDS+['CAMERA']):
        r,c = (i//3)*4+1,(i%3)*5+1
        for (di,dj),ch in zip(moves,word):
            board[r+di,c+dj] = ch
    return [''.join(row) for row in board]


def print_board(board,arabic=False,face=1,pitch=88):
    h,w = len(board),len(board[0])
    margin = pitch
    a = np.full((h*pitch+2*margin,w*pitch+2*margin),255,np.uint8)
    for r,c in np.ndindex(h,w):
        ch = board[r][c]
        y,x = margin+r*pitch,margin+c*pitch
        if arabic:
            chip = 255-sheet()[face,AR.index(ch)]
            a[y:y+pitch,x:x+pitch] = cv.resize(chip,(pitch,pitch),interpolation=cv.INTER_AREA)
        else:
            size,thickness = pitch/46,max(1,round(pitch/27))
            (tw,th),_ = cv.getTextSize(ch,cv.FONT_HERSHEY_DUPLEX,size,thickness)
            cv.putText(a,ch,(x+(pitch-tw)//2,y+(pitch+th)//2),cv.FONT_HERSHEY_DUPLEX,
                       size,0,thickness,cv.LINE_AA)
    cv.rectangle(a,(margin-3,margin-3),(margin+w*pitch+2,margin+h*pitch+2),0,6)
    return a


if __name__=='__main__':
    ROOT.mkdir(exist_ok=True)
    for name,board,words in [('arabic',arabic_board(),AR_WORDS),('bent',bent_board(),EN_WORDS)]:
        cv.imwrite(str(ROOT/(name+'.png')),print_board(board,name=='arabic'))
        (ROOT/(name+'.txt')).write_text('\n'.join(words)+'\n',encoding='utf-8')
        (ROOT/(name+'_truth.json')).write_text(json.dumps(board,ensure_ascii=False),encoding='utf-8')
