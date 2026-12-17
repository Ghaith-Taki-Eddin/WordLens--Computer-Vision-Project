"""T6: independent reference implementations. Coordinates are (x,y)."""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def project(points, H):
    xy = np.asarray(points, dtype=float)
    homogeneous = np.column_stack((xy, np.ones(len(xy)))) @ np.asarray(H).T
    with np.errstate(divide='ignore', invalid='ignore'):
        return homogeneous[:, :2] / homogeneous[:, 2:]


def normalize(points):
    center = points.mean(axis=0)
    distance = np.linalg.norm(points - center, axis=1).mean()
    if distance < 1e-12:
        raise ValueError('Coincident points')
    scale = np.sqrt(2) / distance
    matrix = np.array([[scale, 0, -scale * center[0]],
                       [0, scale, -scale * center[1]], [0, 0, 1]])
    return project(points, matrix), matrix


def dlt(src, dst):
    """Normalized Direct Linear Transform, from source to destination."""
    src, dst = np.asarray(src, float), np.asarray(dst, float)
    if src.shape != dst.shape or src.ndim != 2 or src.shape[1] != 2 or len(src) < 4:
        raise ValueError('Need matching N x 2 arrays with at least four pairs')
    a, T = normalize(src)
    b, U = normalize(dst)
    p = np.column_stack((a, np.ones(len(a))))
    z = np.zeros_like(p)
    A = np.vstack((np.hstack((-p, z, p*b[:, :1])),
                   np.hstack((z, -p, p*b[:, 1:]))))
    # For 4 pairs the last null vector is absent in a reduced 8 x 9 SVD.
    _, s, Vt = np.linalg.svd(A, full_matrices=len(src)==4)
    if s[7] <= s[0]*1e-11:
        raise ValueError('Degenerate correspondences')
    H = np.linalg.solve(U, Vt[-1].reshape(3, 3) @ T)
    if np.linalg.matrix_rank(H) < 3:
        raise ValueError('Singular mapping')
    return H / (H[2, 2] if abs(H[2, 2]) > 1e-12 else np.linalg.norm(H))


def ransac(src, dst, threshold=2., iterations=350, seed=7):
    """Use one-way pixel error, then refit with the strongest consensus."""
    src, dst = np.asarray(src, float), np.asarray(dst, float)
    if len(src) < 4 or src.shape != dst.shape or threshold <= 0:
        raise ValueError('Check point counts and threshold')
    rng = np.random.default_rng(seed)
    best = (0, -np.inf)
    consensus = None
    for _ in range(iterations):
        subset = rng.choice(len(src), 4, replace=False)
        try:
            candidate = dlt(src[subset], dst[subset])
        except (ValueError, np.linalg.LinAlgError):
            continue
        error = np.linalg.norm(project(src, candidate)-dst, axis=1)
        keep = error <= threshold
        quality = (int(keep.sum()), -float(error[keep].sum()))
        if quality > best:
            best, consensus = quality, keep
    if best[0] < 4:
        raise ValueError('No valid consensus')
    H = dlt(src[consensus], dst[consensus])
    return H, np.linalg.norm(project(src, H)-dst, axis=1) <= threshold


def warp(image, H, size):
    """Inverse mapping with bilinear interpolation and zero-valued border."""
    image = np.asarray(image)
    w, h = size
    y, x = np.indices((h, w))
    u, v = project(np.column_stack([x.ravel(), y.ravel()]), np.linalg.inv(H)).T
    valid = (u > -1) & (v > -1) & (u < image.shape[1]) & (v < image.shape[0])
    u, v = np.where(valid, u, -1), np.where(valid, v, -1)
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u-i, v-j
    if image.ndim == 3:
        a, b = a[:, None], b[:, None]
    pad = np.pad(image, [(1, 1), (1, 1)] + [(0, 0)]*(image.ndim-2))
    i, j = i+1, j+1
    result = ((1-a)*(1-b)*pad[j, i] + a*(1-b)*pad[j, i+1] +
              (1-a)*b*pad[j+1, i] + a*b*pad[j+1, i+1])
    if np.issubdtype(image.dtype, np.integer):
        result = np.rint(result)
    return result.reshape((h, w)+image.shape[2:]).astype(image.dtype)


def ncc(image, template):
    """Valid, zero-mean normalized correlation, evaluated in bounded row blocks."""
    image, t = np.asarray(image, float), np.asarray(template, float)
    if image.ndim != 2 or t.ndim != 2:
        raise ValueError('Grayscale images required')
    windows = sliding_window_view(image, t.shape)
    t = t - t.mean()
    scale = np.linalg.norm(t)
    out = np.zeros(windows.shape[:2])
    if scale == 0:
        return np.ones_like(out)  # TM_CCOEFF_NORMED convention for a constant template
    step = max(1, 1000000 // (windows.shape[1]*t.size))
    for k in range(0, len(out), step):
        patch = windows[k:k+step]
        patch = patch - patch.mean(axis=(-2,-1), keepdims=True)
        den = np.linalg.norm(patch, axis=(-2,-1))*scale
        num = np.einsum('ijkl,kl->ij', patch, t)
        np.divide(num, den, out=out[k:k+step], where=den>1e-12)
    return np.clip(out, -1, 1)


def _morph(image, kernel, shrink):
    a = np.asarray(image)
    mask = np.ones((kernel,kernel),bool) if np.isscalar(kernel) else np.asarray(kernel,bool)
    h,w = mask.shape
    if h%2==0 or w%2==0 or not mask.any():
        raise ValueError('Use a nonempty odd-sized mask')
    neutral = a.max() if shrink else a.min()
    padded = np.pad(a, ((h//2,h//2),(w//2,w//2)),constant_values=neutral)
    windows = sliding_window_view(padded, (h,w))
    return (np.min if shrink else np.max)(windows[...,mask], axis=-1)


def erode(a, kernel=3):
    return _morph(a, kernel, True)


def dilate(a, kernel=3):
    return _morph(a, kernel, False)


def opening(a, kernel=3):
    return dilate(erode(a,kernel),kernel)


def closing(a, kernel=3):
    return erode(dilate(a,kernel),kernel)


def components(image, connectivity=8):
    """Flood fill per foreground component. Label 0 is background."""
    if connectivity not in (4,8):
        raise ValueError('Connectivity must be 4 or 8')
    fg = np.pad(np.asarray(image)!=0, 1)
    labels = np.zeros(fg.shape, np.int32)
    offsets = [(i,j) for i in (-1,0,1) for j in (-1,0,1)
               if (i or j) and (connectivity==8 or i*j==0)]
    count = 0
    for row,col in zip(*np.nonzero(fg)):
        if labels[row,col]:
            continue
        count += 1
        stack = [(int(row),int(col))]
        labels[row,col] = count
        while stack:
            r,c = stack.pop()
            for di,dj in offsets:
                i,j = r+di,c+dj
                if fg[i,j] and not labels[i,j]:
                    labels[i,j] = count
                    stack.append((i,j))
    return count+1, labels[1:-1,1:-1]
