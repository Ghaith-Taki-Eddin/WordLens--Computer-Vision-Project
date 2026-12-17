"""Search straight rays. Positions are zero-based (row, column) pairs."""
from pathlib import Path
from .reader import ABC,letters,ranked
from .grid import DIRS
from .arabic import AR
from .paths import free_paths


def load_words(path,lang='en'):
    words = [x.strip().upper() for x in Path(path).read_text(encoding='utf-8-sig').splitlines() if x.strip()]
    if lang=='ar':
        if not words or any(ch not in AR for word in words for ch in word):
            raise ValueError('Use the 28 basic Arabic letters without diacritics.')
        return list(dict.fromkeys(words))
    if not words or any(not w.isascii() or not w.isalpha() for w in words):
        raise ValueError('Expected one English A-Z word per nonempty line.')
    return list(dict.fromkeys(words))


def find(board,words,s=None):
    rows,cols = len(board),len(board[0])
    options = {}
    if s is not None:
        for i in range(rows):
            for j in range(cols):
                best,b,c = ranked(s[i,j])
                if .48<=best[1]<.93:
                    options[i,j] = {ch:best[1]-v for ch,v in (b,c)
                                     if v>=.49 and best[1]-v<=.085}
    result = {}
    for word in words:
        exact,maybe,seen = [],[],set()
        for i in range(rows):
            for j in range(cols):
                if board[i][j]!=word[0] and word[0] not in options.get((i,j),{}):
                    continue
                for di,dj in DIRS:
                    if not (0<=i+di*(len(word)-1)<rows and 0<=j+dj*(len(word)-1)<cols):
                        continue
                    path,changes,cost = [],[],0.
                    for k,ch in enumerate(word):
                        p = (i+k*di,j+k*dj)
                        path.append(p)
                        if board[p[0]][p[1]]!=ch:
                            if ch not in options.get(p,{}) or len(changes)>=min(2,len(word)//4):
                                break
                            cost += options[p][ch]
                            changes.append(p)
                    else:
                        key = min(tuple(path),tuple(path[::-1]))
                        if key in seen:
                            continue
                        seen.add(key)
                        hit = dict(start=path[0],direction=(di,dj),cells=path,changed=changes)
                        if not changes:
                            exact.append(hit)
                        elif cost<=.105:
                            maybe.append((cost,hit))
        # Never use a speculative reading when there is an exact occurrence.
        maybe.sort(key=lambda t:t[0])
        unique = maybe and (len(maybe)==1 or maybe[1][0]-maybe[0][0]>.025)
        result[word] = dict(status='exact' if exact else 'uncertain' if unique else 'absent',
                            paths=exact or ([maybe[0][1]] if unique else []))
    return result


def orient(candidates,words,free=False):
    """Prefer the most distinct exact words, then tentative hits and fit."""
    def evaluate(k):
        s = candidates[k]
        board = letters(s)
        found = free_paths(board,words) if free else find(board,words,s)
        states = [x['status'] for x in found.values()]
        return (states.count('exact'),states.count('uncertain'),float(s.max(2).mean())),k,board,found
    return max(evaluate(k) for k in range(4))
