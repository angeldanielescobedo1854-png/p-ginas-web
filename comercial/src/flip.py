"""FLIP/PIC liquid solver (MAC grid, PCG pressure projection, blobby-particle surfacing), Numba-parallel.
usage: python flip.py <burst|pour|wave|crown|blast> <cells on longest axis>
Writes one mesh per film frame (vertices, triangles, velocities) for Cycles."""
import numpy as np, numba as nb, sys, os, time, math, shutil
from numba import njit, prange
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
WORK = os.environ.get('LUMBRA_WORK', '/tmp/lumbra'); f4 = np.float32

@njit(parallel=True, fastmath=True, cache=True)
def p2g(X, V, dims, idx):
    nx, ny, nz = dims; T = nb.get_num_threads(); n = len(X); G = np.zeros((T, 3, nx + 1, ny + 1, nz + 1), f4); W = np.zeros((T, 3, nx + 1, ny + 1, nz + 1), f4)
    for t in prange(T):
        for p in range(n * t // T, n * (t + 1) // T):
            for a in range(3):
                x = X[p, 0] * idx - (0. if a == 0 else .5); y = X[p, 1] * idx - (0. if a == 1 else .5); z = X[p, 2] * idx - (0. if a == 2 else .5)
                i, j, k = int(x), int(y), int(z); fx, fy, fz = x - i, y - j, z - k
                for di in range(2):
                    for dj in range(2):
                        for dk in range(2):
                            w = (fx if di else 1 - fx) * (fy if dj else 1 - fy) * (fz if dk else 1 - fz)
                            G[t, a, i + di, j + dj, k + dk] += w * V[p, a]; W[t, a, i + di, j + dj, k + dk] += w
    U = np.zeros((3, nx + 1, ny + 1, nz + 1), f4); M = np.zeros((3, nx + 1, ny + 1, nz + 1), f4)
    for i in prange(nx + 1):
        for a in range(3):
            for j in range(ny + 1):
                for k in range(nz + 1):
                    w = f4(0); g = f4(0)
                    for t in range(T): w += W[t, a, i, j, k]; g += G[t, a, i, j, k]
                    if w > 1e-5: U[a, i, j, k] = g / w; M[a, i, j, k] = 1
    return U, M
@njit(fastmath=True, cache=True)
def count(X, dims, idx):
    C = np.zeros(dims, np.int32)
    for p in range(len(X)): C[int(X[p, 0] * idx), int(X[p, 1] * idx), int(X[p, 2] * idx)] += 1
    return C
@njit(fastmath=True, inline='always')
def samp(A, x, y, z):
    i, j, k = int(x), int(y), int(z); i = min(max(i, 0), A.shape[0] - 2); j = min(max(j, 0), A.shape[1] - 2); k = min(max(k, 0), A.shape[2] - 2); fx, fy, fz = x - i, y - j, z - k
    return ((A[i, j, k] * (1 - fz) + A[i, j, k + 1] * fz) * (1 - fy) + (A[i, j + 1, k] * (1 - fz) + A[i, j + 1, k + 1] * fz) * fy) * (1 - fx) + \
           ((A[i + 1, j, k] * (1 - fz) + A[i + 1, j, k + 1] * fz) * (1 - fy) + (A[i + 1, j + 1, k] * (1 - fz) + A[i + 1, j + 1, k + 1] * fz) * fy) * fx
@njit(parallel=True, fastmath=True, cache=True)
def solids(U, M, S, SV):
    nx, ny, nz = S.shape
    for i in prange(nx + 1):
        for j in range(ny + 1):
            for k in range(nz + 1):
                for a in range(3):
                    if (a == 0 and (i == 0 or i == nx)) or (a == 1 and (j == 0 or j == ny)) or (a == 2 and (k == 0 or k == nz)): continue
                    if i >= nx or j >= ny or k >= nz: continue
                    s0 = S[i - (a == 0), j - (a == 1), k - (a == 2)]; s1 = S[i, j, k]
                    if s0 or s1:
                        U[a, i, j, k] = SV[a, i, j, k] if s1 else SV[a, i - (a == 0), j - (a == 1), k - (a == 2)]; M[a, i, j, k] = 2
@njit(cache=True)
def number(C, S):
    I = np.full(C.shape, -1, np.int32); n = 0; nx, ny, nz = C.shape
    for i in range(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                if C[i, j, k] > 0 and not S[i, j, k]: I[i, j, k] = n; n += 1
    L = np.empty((n, 3), np.int32)
    for i in range(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                if I[i, j, k] >= 0: q = I[i, j, k]; L[q, 0] = i; L[q, 1] = j; L[q, 2] = k
    return I, L
@njit(parallel=True, fastmath=True, cache=True)
def system(I, L, S, U, C, dx, dt, n0, drift):
    n = len(L); N = np.empty((n, 6), np.int32); D = np.empty(n, f4); B = np.empty(n, f4)
    for q in prange(n):
        i, j, k = L[q]; d = 0
        for m in range(6):
            a = m // 2; s = 2 * (m % 2) - 1; ii, jj, kk = i + (s if a == 0 else 0), j + (s if a == 1 else 0), k + (s if a == 2 else 0)
            if S[ii, jj, kk]: N[q, m] = -1
            else: d += 1; N[q, m] = I[ii, jj, kk]
        div = U[0, i + 1, j, k] - U[0, i, j, k] + U[1, i, j + 1, k] - U[1, i, j, k] + U[2, i, j, k + 1] - U[2, i, j, k]
        ex = C[i, j, k] - n0
        if ex > 0: div -= drift * min(ex / n0, 1.5) * dx / dt
        D[q] = max(d, 1); B[q] = -div
    return N, D, B
@njit(fastmath=True, cache=True)
def row(N, D, x, i):
    v = D[i] * x[i]
    for m in range(6):
        if N[i, m] >= 0: v -= x[N[i, m]]
    return v
@njit(parallel=True, fastmath=True, cache=True)
def matvec(N, D, x, q):
    s = 0.
    for i in prange(len(x)):
        q[i] = row(N, D, x, i); s += q[i] * x[i]
    return s
@njit(parallel=True, fastmath=True, cache=True)
def update(P, d, r, q, D, al):
    rn = 0.
    for i in prange(len(P)):
        P[i] += al * d[i]; r[i] -= al * q[i]; rn += r[i] * r[i] / D[i]
    return rn
@njit(parallel=True, fastmath=True, cache=True)
def direction(d, r, D, be):
    for i in prange(len(d)): d[i] = r[i] / D[i] + be * d[i]
def pcg(N, D, B, P, it, tol):
    if not len(B): return 0
    q = np.empty(len(B), f4); r = B.copy(); d = r / D; rz = float((r * d).sum()); r0 = rz + 1e-30
    for c in range(it):
        dq = matvec(N, D, d, q); rn = update(P, d, r, q, D, f4(rz / (dq + 1e-30)))
        if rn < tol * tol * r0: break
        direction(d, r, D, f4(rn / (rz + 1e-30))); rz = rn
    return c
@njit(parallel=True, fastmath=True, cache=True)
def project(U, M, I, P, S):
    nx, ny, nz = S.shape
    for i in prange(1, nx):
        for j in range(1, ny):
            for k in range(1, nz):
                for a in range(3):
                    i0, j0, k0 = i - (a == 0), j - (a == 1), k - (a == 2)
                    if S[i, j, k] or S[i0, j0, k0]: continue
                    q1, q0 = I[i, j, k], I[i0, j0, k0]
                    if q1 < 0 and q0 < 0: M[a, i, j, k] = 0; continue
                    U[a, i, j, k] -= (P[q1] if q1 >= 0 else 0) - (P[q0] if q0 >= 0 else 0); M[a, i, j, k] = 1
@njit(parallel=True, fastmath=True, cache=True)
def extend(U, M, layers):
    _, nx, ny, nz = U.shape
    for l in range(layers):
        M2 = M.copy()
        for a in prange(3):
            for i in range(1, nx - 1):
                for j in range(1, ny - 1):
                    for k in range(1, nz - 1):
                        if M[a, i, j, k] == 0:
                            s = f4(0); c = 0
                            for d in range(6):
                                ii, jj, kk = i + (d == 0) - (d == 1), j + (d == 2) - (d == 3), k + (d == 4) - (d == 5)
                                if M[a, ii, jj, kk] != 0: s += U[a, ii, jj, kk]; c += 1
                            if c: U[a, i, j, k] = s / c; M2[a, i, j, k] = 3
        M[:] = M2
@njit(fastmath=True, inline='always')
def vel(U, x, y, z): return samp(U[0], x, y - .5, z - .5), samp(U[1], x - .5, y, z - .5), samp(U[2], x - .5, y - .5, z)
@njit(fastmath=True, cache=True)
def move(p, X, V, U, U0, SD, idx, dt, flip, dims):
    x = X[p, 0] * idx; y = X[p, 1] * idx; z = X[p, 2] * idx; a = vel(U, x, y, z); b = vel(U0, x, y, z)
    for c in range(3): V[p, c] = flip * (V[p, c] + a[c] - b[c]) + (1 - flip) * a[c]
    h = dt * idx; m = vel(U, x + .5 * h * a[0], y + .5 * h * a[1], z + .5 * h * a[2]); x1 = x + h * m[0]; y1 = y + h * m[1]; z1 = z + h * m[2]
    s = samp(SD, x1 - .5, y1 - .5, z1 - .5)
    if s < .12:
        e = .5; gx = samp(SD, x1 - .5 + e, y1 - .5, z1 - .5) - samp(SD, x1 - .5 - e, y1 - .5, z1 - .5); gy = samp(SD, x1 - .5, y1 - .5 + e, z1 - .5) - samp(SD, x1 - .5, y1 - .5 - e, z1 - .5); gz = samp(SD, x1 - .5, y1 - .5, z1 - .5 + e) - samp(SD, x1 - .5, y1 - .5, z1 - .5 - e)
        g = math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-6; ux = gx / g; uy = gy / g; uz = gz / g; d = .12 - s; x1 = x1 + ux * d; y1 = y1 + uy * d; z1 = z1 + uz * d
        vn = V[p, 0] * ux + V[p, 1] * uy + V[p, 2] * uz
        if vn < 0: V[p, 0] -= vn * ux; V[p, 1] -= vn * uy; V[p, 2] -= vn * uz
    lo = 1.02
    if not (x1 >= lo and y1 >= lo and z1 >= lo and x1 <= dims[0] - lo and y1 <= dims[1] - lo and z1 <= dims[2] - lo): return False
    X[p, 0] = x1 / idx; X[p, 1] = y1 / idx; X[p, 2] = z1 / idx; return True
@njit(parallel=True, fastmath=True, cache=True)
def g2p(X, V, U, U0, SD, idx, dt, flip, dims, dvg):
    keep = np.ones(len(X), np.bool_)
    for p in prange(len(X)): keep[p] = move(p, X, V, U, U0, SD, idx, dt, flip, dims)
    return keep
@njit(parallel=True, fastmath=True, cache=True)
def surface(X, dims, idx, R):
    """Zhu-Bridson implicit: phi = |x - avg(x_p)| - r, with a smooth falloff kernel."""
    nx, ny, nz = dims; T = nb.get_num_threads(); n = len(X); W = np.zeros((T, nx, ny, nz), f4); A = np.zeros((T, 3, nx, ny, nz), f4); K = int(math.ceil(R))
    for t in prange(T):
        for p in range(n * t // T, n * (t + 1) // T):
            x, y, z = X[p, 0] * idx, X[p, 1] * idx, X[p, 2] * idx; ci, cj, ck = int(x + .5), int(y + .5), int(z + .5)
            for i in range(max(ci - K, 0), min(ci + K + 1, nx)):
                for j in range(max(cj - K, 0), min(cj + K + 1, ny)):
                    for k in range(max(ck - K, 0), min(ck + K + 1, nz)):
                        d2 = ((i - x)**2 + (j - y)**2 + (k - z)**2) / (R * R)
                        if d2 < 1: w = (1 - d2)**3; W[t, i, j, k] += w; A[t, 0, i, j, k] += w * x; A[t, 1, i, j, k] += w * y; A[t, 2, i, j, k] += w * z
    phi = np.full((nx, ny, nz), f4(R))
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                w = f4(0); a = f4(0); b = f4(0); c = f4(0)
                for t in range(T): w += W[t, i, j, k]; a += A[t, 0, i, j, k]; b += A[t, 1, i, j, k]; c += A[t, 2, i, j, k]
                if w > 1e-6: phi[i, j, k] = math.sqrt((a / w - i)**2 + (b / w - j)**2 + (c / w - k)**2)
    return phi
@njit(parallel=True, fastmath=True, cache=True)
def vsample(U, P, idx):
    o = np.empty((len(P), 3), f4)
    for p in prange(len(P)):
        a = vel(U, P[p, 0] * idx, P[p, 1] * idx, P[p, 2] * idx); o[p, 0] = a[0]; o[p, 1] = a[1]; o[p, 2] = a[2]
    return o

class Sim:
    def __init__(s, lo, hi, res, g, closed=True, flip=.97, seed=0):
        s.lo, s.hi = np.array(lo, float), np.array(hi, float); s.dx = (s.hi - s.lo).max() / res; s.lo = s.lo - 2 * s.dx; s.dims = tuple(int(math.ceil(v / s.dx)) + 2 for v in (s.hi - s.lo)); s.idx = f4(1 / s.dx)
        s.g, s.flip, s.closed = g, flip, closed; s.rng = np.random.default_rng(seed); s.X = np.zeros((0, 3), f4); s.V = np.zeros((0, 3), f4)
        c = [s.lo[a] + (np.arange(s.dims[a]) + .5) * s.dx for a in range(3)]; s.C = np.stack(np.meshgrid(*c, indexing='ij'), -1).astype(f4)
        s.base = np.full(s.dims, f4(9)); s.inflow = []; s.static = None; s.moving = None; s.SV = np.zeros((3, *s.dims), f4); print('grid', s.dims, flush=True)
        if closed:
            for a in range(3):
                q = s.C[..., a]; s.base = np.minimum(s.base, np.minimum(q - s.lo[a] - 2 * s.dx, s.hi[a] - q))
    def solid(s, fn): s.base = np.minimum(s.base, fn(s.C[..., 0], s.C[..., 1], s.C[..., 2]).astype(f4))
    def fill(s, fn, v):
        """Seed 8 jittered particles per cell where fn(x,y,z) < 0."""
        n = [np.arange(d * 2) for d in s.dims]; G = np.stack(np.meshgrid(*n, indexing='ij'), -1).reshape(-1, 3); P = (G + s.rng.uniform(.08, .92, G.shape)) * s.dx / 2
        W = P + s.lo; k = fn(*W.T) < 0; k &= ((G > 5) & (G < np.array(s.dims) * 2 - 6)).all(1); s.X = np.vstack([s.X, P[k].astype(f4)]); s.V = np.vstack([s.V, np.broadcast_to(np.array(v, f4), (k.sum(), 3)) if not callable(v) else v(W[k]).astype(f4)])
    def step(s, frame, dt, ctl):
        fn = [q for q in s.inflow if q[2] <= frame < q[3]]
        for c, r, _, _, v, wob in fn:
            c = np.array(c) - s.lo; v = np.array(v, float); v = v * (1 + wob * math.sin(frame * 2.1 + r * 900)) + wob * s.rng.normal(0, .5, 3); d = ((s.X - c)**2).sum(1) < r * r if len(s.X) else np.zeros(0, bool); s.V[d] = v
            m = int(8 * 4.19 * (r / s.dx)**3); P = s.rng.uniform(-1, 1, (m * 2, 3)); P = P[(P**2).sum(1) < 1] * r + c; Cn = count(s.X, s.dims, s.idx) if len(s.X) else np.zeros(s.dims, np.int32); I = (P * s.idx).astype(int)
            short = 1 - Cn[I[:, 0], I[:, 1], I[:, 2]] / 8; P = P[s.rng.uniform(size=len(P)) < short]; s.X = np.vstack([s.X, P.astype(f4)]); s.V = np.vstack([s.V, np.tile(v.astype(f4), (len(P), 1))])
        if not len(s.X): s.U = np.zeros((3, *[d + 1 for d in s.dims]), f4); return
        U, M = p2g(s.X, s.V, s.dims, s.idx); U0 = U.copy(); U[2] += s.g * dt * (M[2] > 0); C = count(s.X, s.dims, s.idx); solids(U, M, s.S, s.SV); I, L = number(C, s.S)
        N, D, B = system(I, L, s.S, U, C, f4(s.dx), f4(dt), 8., .12); P = np.zeros(len(L), f4); it = pcg(N, D, B, P, 260, 2e-3); project(U, M, I, P, s.S); extend(U, M, 5); ext0 = M * 0 + 1
        k = g2p(s.X, s.V, U, U0, s.SD, s.idx, f4(dt), f4(s.flip), s.dims, f4(0)); s.X, s.V, s.U = s.X[k], s.V[k], U; s.it = it
    def frame(s, f, dtf):
        s.SDw = s.base if s.moving is None else np.minimum(s.base, s.moving(f)); s.SD = (s.SDw * s.idx).astype(f4); s.S = s.SD < 0; t = 0.; n = 0
        while t < dtf - 1e-7:
            vm = max(np.sqrt((s.V**2).sum(1)).max() if len(s.V) else 0, max([np.linalg.norm(q[4]) for q in s.inflow if q[2] <= f < q[3]] or [0]), 1e-3); dt = min(dtf - t, 2.6 * s.dx / vm); dt = max(dt, dtf / 14); dt = min(dt, dtf - t); s.step(f, dt, None); t += dt; n += 1
        return n
    def mesh(s, fine=2, R=2.9, r=1.25, sig=1.15):
        if len(s.X) < 50: return np.zeros((0, 3), f4), np.zeros((0, 3), np.int32), np.zeros((0, 3), f4)
        lo = np.maximum(s.X.min(0) * s.idx * fine - 6, 0).astype(int); hi = np.minimum((s.X.max(0) * s.idx * fine + 7).astype(int), np.array(s.dims) * fine); d = tuple(int(q) for q in hi - lo); X = s.X - (lo / fine * s.dx).astype(f4)
        phi = surface(X, d, f4(s.idx * fine), f4(R)) - r; phi = np.minimum(phi, 1.6); phi = gaussian_filter(phi, sig) + .12; phi[[0, -1]] = 1; phi[:, [0, -1]] = 1; phi[:, :, [0, -1]] = 1
        if phi.min() >= 0: return np.zeros((0, 3), f4), np.zeros((0, 3), np.int32), np.zeros((0, 3), f4)
        V, F, _, _ = marching_cubes(phi, 0.); V = (V + lo) / fine * s.dx; ve = vsample(s.U, V.astype(f4), s.idx); return (V + s.lo).astype(f4), F[:, ::-1].astype(np.int32), ve

# ---------- shots ----------
TUM = dict(H=1.45, R0=.36, R1=.43, T=.028)
def rect(x0, x1, y0, y1, z0, z1): return lambda x, y, z: np.maximum(np.maximum(np.maximum(x0 - x, x - x1), np.maximum(y0 - y, y - y1)), np.maximum(z0 - z, z - z1))
def ball(c, r, s=1.): return lambda x, y, z: np.sqrt((x - c[0])**2 + (y - c[1])**2 + ((z - c[2]) / s)**2) - r
def burst(res):
    s = Sim((-1.0, -1.15, 1.10), (1.0, .85, 3.3), res, -5.0, closed=False); 
    s.solid(lambda x, y, z: np.maximum(np.maximum(z - 1.165, 1.13 - z), np.maximum(np.hypot(x, y) - .27, .055 - np.hypot(x / 1.15, y + .118))))
    s.inflow = [((dx, -.118 + dy, 1.185), r, a, b, v, .07) for dx, dy, v, r, a, b in ((0, 0, (.10, -.30, 5.0), .056, 1, 44), (.030, .010, (1.3, .2, 4.0), .034, 2, 34), (-.034, -.004, (-1.45, -.3, 4.3), .034, 1, 38), (.004, -.026, (.3, -1.5, 3.7), .032, 5, 42), (-.012, .022, (-.5, 1.2, 4.5), .030, 9, 48))]; return s, 62, 1 / 24 * .55
def pour(res):
    H, R0, R1, T = TUM.values(); s = Sim((-.46, -.46, .08), (.46, .46, 1.98), res, -34., closed=False); zz = [.12, .125, .16, H * .5, H, 3]; rr = [.30, .30, R0 - T, (R0 + R1) / 2 - T, R1 - T, R1 - T]
    def cup(x, y, z): r = np.hypot(x, y); wall = np.where(z < H, np.interp(z, zz, rr) - r, np.hypot(np.maximum(R1 - T - r, 0) * 1., z - H) + 0 * r); wall = np.where((z >= H) & (r > R1 - T), z - H, wall); return np.minimum(wall, np.maximum(z - .122, 0 * z - 9))
    s.solid(cup); IT = np.load(WORK + '/ice.npy'); from ice_const import ICE_S; Rm = lambda q: np.array([[1 - 2 * (q[2]**2 + q[3]**2), 2 * (q[1] * q[2] - q[0] * q[3]), 2 * (q[1] * q[3] + q[0] * q[2])], [2 * (q[1] * q[2] + q[0] * q[3]), 1 - 2 * (q[1]**2 + q[3]**2), 2 * (q[2] * q[3] - q[0] * q[1])], [2 * (q[1] * q[3] - q[0] * q[2]), 2 * (q[2] * q[3] + q[0] * q[1]), 1 - 2 * (q[1]**2 + q[2]**2)]])
    memo = {}
    def ices(f):
        f = min(f, 40)
        if f not in memo:
            memo.clear(); o = np.full(s.dims, f4(9)); s.SV[:] = 0
            for k, sz in enumerate(ICE_S):
                t = IT[min(f, len(IT) - 1), k]; q = (s.C - t[:3].astype(f4)) @ Rm(t[3:]).astype(f4); h = sz / 2; near = np.abs(q).max(-1) < h * 1.8; m = (np.abs(q[near] / h)**6).sum(-1)**(1 / 6); o[near] = np.minimum(o[near], (m - 1) * h * .92)
                if f < 30: s.SV[:, near & (o < .02)] = ((t[:3] - IT[max(f - 1, 0), k, :3]) * 24)[:, None]
            memo[f] = o
        return memo[f]
    s.moving = ices; s.inflow = [((.13, .06, 1.90), .080, 12, 92, (-.35, -.12, -5.0), .05)]; return s, 100, 1 / 24
def wave(res):
    s = Sim((-2.4, -.55, 0), (2.4, .55, 2.4), res, -9.8); s.solid(lambda x, y, z: (z - .42 * np.clip((x - .35) / .95, 0, 1)**1.5 * (x < 1.45)) * .9 if True else z)
    s.fill(rect(-2.4, -1.0, -.55, .55, 0, 1.75), (2.4, 0, 0)); s.fill(rect(-1.0, 2.4, -.55, .55, 0, .14), (0, 0, 0)); return s, 54, 1 / 24 * .8
def crown(res):
    s = Sim((-1, -1, 0), (1, 1, 1.3), res, -13.); s.fill(rect(-1, 1, -1, 1, 0, .13), (0, 0, 0))
    s.fill(ball((0, 0, .42), .15, 1.1), (0, 0, -9.)); s.fill(ball((.52, .30, 1.02), .07), (0, 0, -6.)); s.fill(ball((-.50, -.34, 1.10), .06), (0, 0, -4.)); return s, 40, 1 / 24 * .7
def blast(res):
    s = Sim((-2.3, -2.3, 0), (2.3, 2.3, 3.4), res, -4.2, closed=False); s.solid(lambda x, y, z: np.hypot(x, y) - np.interp(z, [0, 1.2, 1.6, 2.3, 2.34, 2.36], [.37, .37, .2, .17, .17, -.2]))
    rng = np.random.default_rng(12); n = 13
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-.16, .16); q = rng.uniform(.75, 1.3); up = rng.uniform(2.4, 6.6); c, d = math.cos(a), math.sin(a); s.fill(ball((.62 * c, .62 * d, rng.uniform(.28, .6)), .17 * q, 1.5), (3.3 * q * c - 2. * d, 3.3 * q * d + 2. * c, up))
    s.fill(lambda x, y, z: np.maximum(np.abs(np.hypot(x, y) - .56) - .13, np.abs(z - .28) - .17), lambda W: np.c_[W[:, 0] * 3.6 - W[:, 1] * 2.5, W[:, 1] * 3.6 + W[:, 0] * 2.5, 2.4 + 0 * W[:, 0]]); return s, 44, 1 / 24 * .72

if __name__ == '__main__':
    name, res = sys.argv[1], int(sys.argv[2]); t0 = time.time(); s, n, dt = globals()[name](res); od = f'{WORK}/sim_{name}{sys.argv[3] if len(sys.argv) > 3 else ""}'; shutil.rmtree(od, ignore_errors=True); os.makedirs(od)
    for f in range(1, n + 1):
        t = time.time(); k = s.frame(f, dt); t1 = time.time(); V, F, ve = s.mesh(); np.savez(f'{od}/{f:04d}.npz', V=V, F=F, vel=ve * dt * 24)
        if f % 6 == 1 or f == n: print(f'{name} f{f} part={len(s.X)} sub={k} it={getattr(s, "it", 0)} vmax={np.abs(s.V).max() if len(s.V) else 0:.1f} V={len(V)} z={V[:, 2].max() if len(V) else 0:.2f} sim={t1-t:.1f}s mesh={time.time()-t1:.1f}s tot={time.time()-t0:.0f}', flush=True)
