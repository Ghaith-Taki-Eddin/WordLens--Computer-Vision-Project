"""Re-read raw snapshots independently, comparing them to a selected ground truth."""
import argparse
from pathlib import Path
import json
import cv2 as cv
from evaluate import TRUTH,WORDS,measure,csvfile
from ar_wordsearch.engine import Engine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--truth',choices=list(TRUTH),default='example_1.png')
    parser.add_argument('--out',type=Path,default=Path('snapshot_accuracy.csv'))
    args = parser.parse_args()
    truth = TRUTH[args.truth]
    n = len(''.join(truth))
    scores = []
    for path in sorted(args.folder.glob('*_raw.png')):
        e = Engine(WORDS)
        e.process(cv.imread(str(path)),still=True)
        paired = path.with_name(path.name[:-8]+'.json')
        saved = json.loads(paired.read_text()) if paired.exists() else {}
        scores.append(dict(image=path.name,truth=args.truth,cells=n,
                         independently_correct=measure(e.board,truth),
                         live_correct=measure(saved.get('board',[]),truth) if saved else '',
                         state_at_capture=saved.get('state','unknown')))
    if not scores:
        parser.error('No *_raw.png snapshots in this directory.')
    csvfile(args.out,scores)
    print(len(scores),'images. Independent accuracy: %.2f%%'%
          (100*sum(x['independently_correct'] for x in scores)/(n*len(scores))))


if __name__=='__main__':
    main()
