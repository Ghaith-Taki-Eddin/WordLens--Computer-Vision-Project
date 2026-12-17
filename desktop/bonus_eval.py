"""Measure B1 and B2, write machine-readable evidence. No camera needed."""
from pathlib import Path
import csv
import json
from time import perf_counter_ns
import cv2 as cv
import numpy as np
from ar_wordsearch.grid import detect
from ar_wordsearch.arabic import AR,DOTS,scores_ar,extract,split
from ar_wordsearch.reader import letters,ABC,scores
from ar_wordsearch.engine import Engine
from ar_wordsearch.paths import free_paths
from ar_wordsearch.search import load_words

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'bonus'
OUT = ROOT/'results'


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')


def read(name,lang,free):
    frame = cv.imread(str(DATA/(name+'.png')))
    truth = json.loads((DATA/(name+'_truth.json')).read_text(encoding='utf-8'))
    words = load_words(DATA/(name+'.txt'),lang)
    engine = Engine(words,lang=lang,free=free)
    view = engine.process(frame,still=True)
    cv.imwrite(str(OUT/(name+'_solved.png')),view)
    save(OUT/(name+'_paths.json'),dict(board=engine.board,words=engine.found))
    if free:
        engine.next_path()
        cv.imwrite(str(OUT/'bent_next.png'),engine.redraw(frame))
    return frame,truth,engine


def matrix(name,alphabet,cm):
    with (OUT/name).open('w',newline='',encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(['truth / prediction',*alphabet,'?'])
        for ch,values in zip(alphabet,cm):
            writer.writerow([ch,*values])


def evaluate_ar(frame,truth):
    # Both puzzles have 10 x 10 cells. Scale the inner frame to a known width.
    english = cv.imread(str(ROOT/'examples/example_1.png'),0)[145:1393,0:1240]
    # Pad the original to give both grids one cell of margin around their border.
    english = cv.copyMakeBorder(english,0,0,4,4,cv.BORDER_REPLICATE)
    labels = json.loads((ROOT/'examples/truth.json').read_text())['example_1.png']
    src = cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
    rows = []
    cm_ar = np.zeros((28,29),int)
    cm_en = np.zeros((26,27),int)
    dotted = sum(DOTS[ch]!=0 for ch in ''.join(truth))
    def one(a,pitch,blur):
        size = pitch*12
        small = cv.resize(a,(size,size),interpolation=cv.INTER_AREA)
        if blur:
            small = cv.GaussianBlur(small,(0,0),blur)
        g = detect(small)
        return g.warp(small) if g and g.rows==g.cols==10 else None
    tests = [(i,0) for i in [12,16,20,24,28,32,36,40,44,48,52,56,60,64,72,80,88]]
    tests += [(40,s) for s in [.7,1.,1.4,1.8,2.2]]
    for pitch,blur in tests:
        a,b = one(src,pitch,blur),one(english,pitch,blur)
        row = dict(cell_px=pitch,blur_sigma=blur,ar_correct=None,dot_correct=None,
                   dotted_cells=dotted,en_correct=None)
        if a is not None:
            s,dots = scores_ar(a,10,10,True)
            actual = ''.join(truth)
            predicted = ''.join(letters(s))
            row['ar_correct'] = sum(x==y for x,y in zip(actual,predicted))
            row['dot_correct'] = sum(int(DOTS[ch]!=0 and DOTS[ch]==v)
                                   for ch,v in zip(actual,dots.flat))
            for x,y in zip(actual,predicted):
                cm_ar[AR.index(x),(AR+'?').index(y)] += 1
        if b is not None:
            predicted = ''.join(letters(scores(b)))
            actual = ''.join(labels)
            row['en_correct'] = sum(x==y for x,y in zip(actual,predicted))
            for x,y in zip(actual,predicted):
                cm_en[ABC.index(x),(ABC+'?').index(y)] += 1
        rows.append(row)
    with (OUT/'b1_scale.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    matrix('b1_confusion_ar.csv',AR,cm_ar)
    matrix('b1_confusion_en.csv',ABC,cm_en)
    chips = extract(detect(src).warp(src),10,10)
    samples = []
    for ch in 'بتثنجخ':
        body,marks,_ = split(chips[''.join(truth).index(ch)])
        colored = np.full((*body.shape,3),255,np.uint8)
        colored[body>0] = (151,83,10)
        colored[marks>0] = (48,56,226)
        samples.append(colored)
    cv.imwrite(str(OUT/'b1_dots.png'),cv.resize(np.hstack(samples),None,fx=5,fy=5,interpolation=cv.INTER_NEAREST))
    def summarize(cm,alphabet):
        pairs = [(int(cm[i,j]),ch,pr) for i,ch in enumerate(alphabet)
                 for j,pr in enumerate(alphabet+'?') if i!=j and cm[i,j]]
        return dict(correct=int(np.trace(cm)),read=int(cm.sum()),confusions=sorted(pairs,reverse=True)[:6])
    good = [r['cell_px'] for r in rows if not r['blur_sigma'] and r['dot_correct']==dotted]
    return dict(dotted_cells=dotted,first_perfect_dots=min(good) if good else None,
                arabic=summarize(cm_ar,AR),english=summarize(cm_en,ABC))


def benchmark(board,words):
    # Include construction of the trie, exclude image reading and drawing.
    paths = free_paths(board,words)
    times = []
    for _ in range(500):
        start = perf_counter_ns()
        free_paths(board,words)
        times.append((perf_counter_ns()-start)/1e6)
    return dict(trials=500,median_ms=float(np.median(times)),p95_ms=float(np.percentile(times,95)),
                path_counts={w:len(v['paths']) for w,v in paths.items()})


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    frame,truth,arabic = read('arabic','ar',False)
    _,bent,wasla = read('bent','en',True)
    result = dict(ar_exact=sum(v['status']=='exact' for v in arabic.found.values()),
                  ar_perfect=arabic.board==truth,bent_perfect=wasla.board==bent,
                  b1=evaluate_ar(frame,truth),b2=benchmark(wasla.board,wasla.words))
    save(OUT/'bonus.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))
