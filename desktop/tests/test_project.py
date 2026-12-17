import unittest
from pathlib import Path
import tempfile
import cv2 as cv
import numpy as np
from ar_wordsearch.grid import detect,DIRS,rect,project
from ar_wordsearch.render import composite,layer
from ar_wordsearch.engine import Engine,sharp
from ar_wordsearch.reader import letters,ABC,vote
from ar_wordsearch.search import find,load_words
from ar_wordsearch.__main__ import VideoSource
from evaluate import scene,WORDS,TRUTH,FIRST,ORIGINAL,ROOT,video_frame


def printed(rows,cols,ruled=False):
    """An independent synthetic input with a new letter layout."""
    rng = np.random.default_rng(501)
    board = [''.join(row) for row in rng.choice(list(ABC),(rows,cols))]
    step = 52
    a = np.full((rows*step+120,cols*step+120,3),255,np.uint8)
    black = (0,0,0)
    cv.rectangle(a,(60,60),(60+cols*step,60+rows*step),black,5)
    for r,c in np.ndindex(rows,cols):
        ch = board[r][c]
        x,y = 60+c*step,60+r*step
        if ruled:
            cv.rectangle(a,(x,y),(x+step,y+step),black,1)
        (w,h),_ = cv.getTextSize(ch,cv.FONT_HERSHEY_DUPLEX,1.12,2)
        cv.putText(a,ch,(x+(step-w)//2,y+(step+h)//2),cv.FONT_HERSHEY_DUPLEX,1.12,black,2,cv.LINE_AA)
    return a,board


class SearchTests(unittest.TestCase):
    def test_all_directions(self):
        for di,dj in DIRS:
            b = [list('Z'*9) for _ in range(9)]
            for k,ch in enumerate('PIXEL'):
                b[4+di*k][4+dj*k] = ch
            self.assertEqual(find(b,['PIXEL'])['PIXEL']['paths'][0]['direction'],(di,dj))

    def test_palindrome_repeated_crossing(self):
        b = ['ABA','BXX','ABA']
        f = find(b,['ABA','BAB','BBB'])
        self.assertEqual(len(f['ABA']['paths']),3)
        self.assertEqual(f['BAB']['status'],'absent')
        self.assertEqual(f['BBB']['status'],'absent')

    def test_conservative_recovery(self):
        for word,observed in [('EDGE','EDQE'),('COMPUTER','COMPUTFR'),('COMPUTER','COMQUTFR')]:
            s = np.zeros((1,len(word),26))
            for i,ch in enumerate(observed):
                s[0,i,ABC.index(word[i])] = .76
                s[0,i,ABC.index(ch)] = .8
            match = find([observed],[word],s)[word]
            self.assertEqual(match['status'],'uncertain')
            self.assertEqual(len(match['paths'][0]['changed']),sum(a!=b for a,b in zip(word,observed)))
            s[0,0,:] = 0
            s[0,:, :][s[0]>.78] = .99
            self.assertEqual(find([observed],[word],s)[word]['status'],'absent')

    def test_words(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'words.txt'
            p.write_text('   robot\nROBOT\n\nedge\n')
            self.assertEqual(load_words(p),['ROBOT','EDGE'])
            p.write_text('ON3')
            with self.assertRaises(ValueError):
                load_words(p)

    def test_vote(self):
        a = np.zeros((1,1,26),np.float32)
        a[0,0,0:2] = [.81,.79]
        b = a.copy()
        b[0,0,:2] = [.8,.83]
        self.assertEqual(letters(vote([a,a,b])),['A'])


class VisionTests(unittest.TestCase):
    def test_originals(self):
        for name,img in VideoSource(str(ROOT/'examples')):
            truth = next(v for k,v in TRUTH.items() if Path(k).stem==name)
            e = Engine(WORDS)
            e.process(img,True)
            self.assertEqual(e.board,truth)
            self.assertEqual(e.found['ROBOT']['status'],'absent')
            self.assertEqual(sum(f['status']=='exact' for f in e.found.values()),8)
            for word,entry in e.found.items():
                for path in entry['paths']:
                    self.assertEqual(''.join(truth[i][j] for i,j in path['cells']),word)
            self.assertTrue(all(len(c['top3'])==3 for c in e.report()['cells']))

    def test_dimensions(self):
        for r,c,ruled in [(8,8,False),(8,12,False),(13,13,True),(16,16,False)]:
            img,board = printed(r,c,ruled)
            e = Engine([row[:6] for row in board[:5]])
            e.process(img,True)
            self.assertEqual(e.board,board)

    def test_no_grid(self):
        for val in [0,130,255]:
            self.assertIsNone(detect(np.full((720,1280),val,np.uint8)))
        a = np.full((720,1280),245,np.uint8)
        cv.rectangle(a,(150,80),(1090,650),0,5)
        for i in range(12):
            cv.putText(a,'This is a page of text, without a puzzle.',(175,125+40*i),0,.8,0,2)
        self.assertIsNone(detect(a))

    def test_rotated(self):
        for angle in [49,135,205,272]:
            img,q = scene(420,angle,17)
            e = Engine(WORDS)
            e.process(img,True)
            self.assertEqual(e.board,FIRST)
            self.assertLess(np.linalg.norm(e.grid.q-q,axis=1).mean(),4.)
            self.assertTrue(np.allclose(project(e.grid.q,e.grid.H),rect(440,440),atol=.01))

    def test_neighbors(self):
        g = detect(cv.cvtColor(ORIGINAL,cv.COLOR_BGR2GRAY))
        self.assertEqual([len(g.cells()[i]['neighbors']) for i in [0,1,11]],[3,5,8])

    def test_mirror(self):
        a,_ = scene()
        o = Engine(WORDS).process(a,True)
        m = Engine(WORDS,True).process(a,True)
        self.assertTrue(np.array_equal(cv.flip(o[:-100],1),m[:-100]))

    def test_blur(self):
        a,_ = scene(340)
        y = cv.cvtColor(a,cv.COLOR_BGR2GRAY)
        g = detect(y)
        self.assertTrue(sharp(g.warp(y)))
        self.assertFalse(sharp(g.warp(cv.blur(y,(11,1)))))

    def test_same_size_replacement(self):
        img,board = printed(10,10)
        other = img.copy()
        for r in range(10):
            other[65+52*r:107+52*r] = img[65+52*(9-r):107+52*(9-r)]
        e = Engine(WORDS)
        for _ in range(7):
            e.process(img)
        self.assertEqual(e.board,board)
        for _ in range(12):
            e.process(other)
        self.assertEqual(e.board,board[::-1])

    def test_video_states_and_mask(self):
        e = Engine(WORDS)
        for i in range(164):
            img,_ = video_frame(i)
            o = e.process(img)
            if i==23:
                self.assertEqual(e.detections,1)
                self.assertEqual(e.searches,1)
            if 80<=i<116:
                self.assertEqual(e.state,'TRACK')
                self.assertTrue(e.covered[:5,5:].all())
                p = project([[7.5*44,2.5*44]],e.grid.inverse)[0]
                x,y = map(int,p)
                self.assertTrue(np.array_equal(o[y,x],img[y,x]))
            if i==144:
                self.assertEqual(e.state,'LOST')
        self.assertEqual(e.board,TRUTH['example_2.jpg'])
        self.assertEqual(e.searches,2)


if __name__=='__main__':
    unittest.main()
