"""B2: enumerate all simple eight-neighbor paths with prefix pruning."""
from functools import lru_cache
from .grid import DIRS


@lru_cache(maxsize=16)
def neighbors(rows,cols):
    return tuple(tuple((r+i)*cols+c+j for i,j in DIRS if 0<=r+i<rows and 0<=c+j<cols)
                 for r in range(rows) for c in range(cols))


def free_paths(board,words):
    rows,cols = len(board),len(board[0])
    edges = neighbors(rows,cols)
    text = ''.join(board)
    root = {}
    results = {}
    for word in words:
        results[word] = dict(status='absent',paths=[])
        if not word or len(word)>len(text):
            continue
        node = root
        for char in word:
            node = node.setdefault(char,{})
        node[None] = word
    path = []
    def walk(i,node,used):
        node = node.get(text[i])
        if node is None:
            return
        used |= 1<<i
        path.append(divmod(i,cols))
        if None in node:
            item = results[node[None]]
            item['status'] = 'exact'
            item['paths'].append(dict(start=path[0],cells=path.copy(),direction=None,changed=[]))
        if len(node)>int(None in node):
            for j in edges[i]:
                if not (used>>j)&1:
                    walk(j,node,used)
        path.pop()
    for i,ch in enumerate(text):
        if ch in root:
            walk(i,root,0)
    return results
