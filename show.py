"""The Christmas show: everything drawn on top of the camera picture. No camera or detection code here."""
import math
import os
import cv2
import numpy as np
import sprites as S

W, H = 1280, 720
K = W / 1120                     # the choreography was laid out on a 1120-wide frame
HOLD = 8.2                       # Santa has saluted by now and waits for yours
FLIP = 5.02                      # before this the sleigh is behind you, after it is in front


def _bgr(im): return np.array(im)[..., [2, 1, 0, 3]]
def ease(x): x = min(max(x, 0.), 1.); return x * x * (3 - 2 * x)


SANTA = [_bgr(S.santa(k)) for k in range(3)]
SANTA_BLINK = _bgr(S.santa(2, True))
DEER = [_bgr(S.deer(k)) for k in range(4)]
SLEIGH, HAT = _bgr(S.sleigh()), _bgr(S.hat())
TV = 3.4                         # seconds after the vanish that the signal goes
SANTA_X, SANTA_Y, SANTA_S = 905 * K, 330 * K, 4.4 * K

# sleigh flight: time, x, y, size
PATH = np.array([[3.0, 1330, 60, 1.6], [3.5, 1000, 90, 1.9], [4.1, 560, 175, 2.2], [4.6, 150, 190, 2.7],
                 [5.0, -150, 330, 3.4], [5.3, -110, 470, 3.9], [5.7, 190, 515, 4.1], [6.2, 640, 470, 4.0],
                 [6.7, 1020, 230, 3.3], [7.1, 1330, -40, 2.6], [7.6, 1700, -300, 2.2]])
PATH[:, 1:] *= K


def put(im, s, cx, cy, sc, ang=0, flip=False, sx=1., sy=1., glow=0):
    h, w = s.shape[:2]
    if flip: s = s[:, ::-1]
    a = math.radians(ang); c, si = math.cos(a) * sc, math.sin(a) * sc
    D = int(math.hypot(w * sx, h * sy) * sc / 2) + 3 + glow * 3
    x, y = int(round(cx)) - D, int(round(cy)) - D
    X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + 2 * D, W), min(y + 2 * D, H)
    if X1 <= X0 or Y1 <= Y0: return
    M = np.array([[c * sx, -si * sy, 0], [si * sx, c * sy, 0]], np.float64)
    M[:, 2] = np.array([D, D]) - M[:, :2] @ np.array([w / 2, h / 2])
    o = cv2.warpAffine(s, M, (2 * D, 2 * D), flags=cv2.INTER_NEAREST)
    r = im[Y0:Y1, X0:X1]; cut = (slice(Y0 - y, Y1 - y), slice(X0 - x, X1 - x))
    if glow:
        g = cv2.GaussianBlur(o[..., 3], (0, 0), glow)[cut][..., None] * (.45 / 255)
        r[:] = (r * (1 - g) + np.array([150, 225, 255]) * g).astype(np.uint8)
    q = o[cut]; m = q[..., 3] > 127
    r[m] = q[..., :3][m]


def blend(top, under, a):
    """a = float32 0..1, shape HxW"""
    return cv2.blendLinear(top, under, a, 1 - a)


class Show:
    def __init__(self):
        rng = self.rng = np.random.default_rng(4)
        self.snow = np.stack([rng.uniform(0, W, 100), rng.uniform(0, H, 100), rng.uniform(50, 150, 100),
                              rng.integers(3, 9, 100), rng.uniform(0, 6, 100)], 1)
        self.sparks = [(3.1 + k * 4.2 / 520, rng.normal(0, 1, 2), rng.uniform(.5, 1.3), int(rng.integers(0, 4))) for k in range(520)]
        n = cv2.GaussianBlur(rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32), (0, 0), 4)
        n = cv2.resize((n - n.min()) / (n.max() - n.min()), (W, H))
        self.noise = n
        self.card = cv2.imread(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'endcard.png'))
        self.static = rng.integers(0, 256, (400, 700), np.uint8)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); v = 1.06 - .42 * (((xx - W / 2) / (W * .62))**2 + ((yy - H / 2) / (H * .62))**2) ** 1.5
        lines = np.where((np.arange(H) % 4 < 1)[:, None], .82, 1.)
        self.tube = cv2.merge([(np.clip(v * lines, 0, 1) * 255).astype(np.uint8)] * 3)
        self.santa_leaves_alone = False
        self.reset()

    def reset(self):
        self.t_snap = self.t_salute = None
        self.mirror = False; self.dy = 0; self.parts = None; self.pops = []; self.cues = []; self.fired = set()

    # ---- where are we -------------------------------------------------
    def clock(self, now): return None if self.t_snap is None else 3.0 + now - self.t_snap
    def gone(self, now): return None if self.t_salute is None else now - self.t_salute - .4

    def phase(self, now):
        if self.t_snap is None: return 'READY'
        if self.t_salute is None: return 'WAITING FOR SALUTE' if self.clock(now) > 7.6 else 'SLEIGH'
        if self.santa_leaves_alone: return 'VANISHING' if self.gone(now) < 3.2 else 'DONE'
        return 'VANISHING' if self.gone(now) < TV else 'END SCREEN'

    # ---- triggers -----------------------------------------------------
    def snap(self, now, hand=None, face=None):
        """hand = (x, y) of the snapping fingers. Santa lands on the other side of you."""
        if self.t_snap is not None: return
        self.reset(); self.t_snap = now
        if hand: self.mirror = hand[0] > W / 2; self.pops = [(now, hand)]
        if face: self.dy = float(np.clip(face[1] - 370 * K, -110, 150))
        self.cue('snap')

    def salute(self, now):
        if self.t_snap is None or self.t_salute is not None or self.clock(now) < 7.6: return
        self.t_salute = now

    def cue(self, name):
        if name not in self.fired: self.fired.add(name); self.cues.append(name)

    # ---- pieces ---------------------------------------------------------
    def path(self, t):
        T = PATH[:, 0]; n = len(T); t = min(max(t, T[0]), T[-1] - 1e-6)
        i = int(np.searchsorted(T, t, side='right') - 1); h = T[i + 1] - T[i]; u = (t - T[i]) / h
        m = lambda k: (PATH[min(k + 1, n - 1), 1:] - PATH[max(k - 1, 0), 1:]) / (T[min(k + 1, n - 1)] - T[max(k - 1, 0)])
        p = ((2 * u**3 - 3 * u * u + 1) * PATH[i, 1:] + (u**3 - 2 * u * u + u) * m(i) * h
             + (-2 * u**3 + 3 * u * u) * PATH[i + 1, 1:] + (u**3 - u * u) * m(i + 1) * h)
        p[1] += self.dy * (1 - ease((t - 4.6) / .8))      # first pass follows your head height
        return p

    def draw_snow(self, im, t, lo, hi):
        for x, y, v, s, p in self.snow[lo:hi]:
            Y = int((y + v * t) % (H + 20) - 10) // 2 * 2; X = int((x + 16 * math.sin(t * 1.3 + p)) % W) // 2 * 2; s = int(s)
            if 0 <= Y < H: r = im[Y:Y + s, X:X + s]; r[:] = (r * .2 + np.array([204, 202, 198])).astype(np.uint8)

    def draw_trail(self, im, t, front):
        for ts, j, life, c in self.sparks:
            if (ts > FLIP) != front: continue
            a = (t - ts) / life
            if 0 < a < 1:
                x, y, s = self.path(ts - .30); x += j[0] * s * 9; y += j[1] * s * 7 + s * 14 + 70 * a * a
                z = max(2, int(s * 2.4 * (1 - a))); X, Y = int(x) // 2 * 2, int(y) // 2 * 2
                if 0 <= X < W and 0 <= Y < H:
                    cv2.rectangle(im, (X, Y), (X + z, Y + z), [(80, 210, 255), (150, 235, 255), (255, 255, 255), (60, 170, 250)][c], -1)

    def draw_team(self, im, t, front):
        pts = []
        for n, off in enumerate((-.24, 0., .15, .30)):
            tt = t + off
            if 3.0 <= tt <= 7.55 and (tt > FLIP) == front: pts.append((n, self.path(tt), self.path(tt + .03) - self.path(tt - .03)))
        for (i, a, _), (j, b, _) in zip(pts, pts[1:]):
            if j == i + 1: cv2.line(im, (int(a[0]), int(a[1] + a[2] * 4)), (int(b[0]), int(b[1] + b[2] * 2)), (60, 170, 240), max(2, int(a[2] * .9)))
        for n, p, q in pts:
            left = q[0] < 0; ang = math.degrees(math.atan2(q[1], abs(q[0]) + 1e-6)); ang = max(-38, min(38, ang)) * (-1 if left else 1)
            put(im, SLEIGH if n == 0 else DEER[int(t * 12 + n * 1.3) % 4], p[0], p[1] + math.sin(t * 17 + n * 1.4) * p[2] * 1.6, p[2], ang, left)

    def draw_santa(self, im, t, solid):
        u = t - 7.15
        y = SANTA_Y - (1 - ease(u / .45)) * 530 + (math.exp(-(u - .45) * 6) * math.sin((u - .45) * 16) * 24 if u > .45 else 0) + (6 * math.sin(t * 3.2) if solid else 0)
        s = SANTA[0] if t < 8.05 else SANTA[1] if t < 8.15 else SANTA_BLINK if t % 2.4 < .12 else SANTA[2]
        put(im, s, SANTA_X, y, SANTA_S, glow=16 if solid else 0)

    def start_burst(self, live, alpha, t):
        """Cut you and Santa into particles, coloured from this very frame."""
        rng = self.rng; xs, ys, cs = [], [], []
        body = alpha > .8; rows = np.nonzero(body.any(1))[0]
        top = rows[0] if len(rows) else 0
        self.thr = (self.noise * .22 + np.clip((np.arange(H)[:, None] - top) / max(H - top, 1), 0, 1) * .78).astype(np.float32) * .8
        if not self.santa_leaves_alone:
            y, x = np.nonzero(body)
            if len(y): k = rng.integers(0, len(y), 9000); xs.append(x[k]); ys.append(y[k]); cs.append(live[y[k], x[k]])
        y, x = np.nonzero(SANTA[2][..., 3]); k = rng.integers(0, len(y), 2600)
        xs.append((x[k] - 34) * SANTA_S + SANTA_X); ys.append((y[k] - 38) * SANTA_S + SANTA_Y); cs.append(SANTA[2][y[k], x[k], :3])
        x, y, c = np.concatenate(xs).astype(float), np.concatenate(ys).astype(float), np.concatenate(cs).astype(float); n = len(x)
        at = self.thr[y.clip(0, H - 1).astype(int), x.clip(0, W - 1).astype(int)]
        self.parts = (x, y, c, at, rng.normal(40, 80, n), rng.normal(-80, 68, n), rng.uniform(.7, 1.7, n), rng.integers(3, 9, n), rng.uniform(0, 6.3, n))

    def draw_burst(self, im, d):
        x, y, c, at, vx, vy, life, sz, ph = self.parts; d = d - at; on = (d > 0) & (d < life)
        if not on.any(): return
        d = d[on]; x = x[on] + vx[on] * d + 10 * np.sin(d * 5 + ph[on]); y = y[on] + vy[on] * d + 170 * d * d
        f = np.clip(d * 4, 0, 1)[:, None]; c = (c[on] * (1 - f) + np.array([255, 252, 246]) * f).astype(int)
        z = np.ceil(sz[on] * np.clip(2 * (1 - d / life[on]), 0, 1)).astype(int)
        for X, Y, C, s in zip((x // 2 * 2).astype(int).tolist(), (y // 2 * 2).astype(int).tolist(), c.tolist(), z.tolist()):
            if s and 0 <= X < W and 0 <= Y < H: cv2.rectangle(im, (X, Y), (X + s - 1, Y + s - 1), C, -1)

    def draw_pops(self, im, now):
        for t0, (x, y) in self.pops:
            a = (now - t0) / .55
            if 0 <= a < 1:
                cv2.circle(im, (int(x), int(y)), int(20 + 110 * ease(a)), (150, 235, 255), max(1, int(7 * (1 - a))), cv2.LINE_AA)
                for k in range(14):
                    g = k * math.tau / 14 + .2; r = (40 + 25 * (k % 3)) + 120 * a; z = max(2, int(11 * (1 - a)))
                    X, Y = int(x + r * math.cos(g)), int(y + r * math.sin(g) + 60 * a * a); cv2.rectangle(im, (X, Y), (X + z, Y + z), [(80, 210, 255), (255, 255, 255)][k % 2], -1)

    # ---- TV ending ------------------------------------------------------
    def noise_frame(self, now):
        n = int(now * 30); rng = np.random.default_rng(n); y, x = int(rng.integers(0, 160)), int(rng.integers(0, 270))
        f = cv2.resize(self.static[y:y + 240, x:x + 427], (W, H), interpolation=cv2.INTER_NEAREST)
        band = int(now * 900) % (H + 200) - 200; f = cv2.convertScaleAbs(f, alpha=.8)
        a, b = max(band, 0), min(band + 160, H)
        if b > a: f[a:b] = cv2.add(f[a:b], 60)
        return cv2.cvtColor(f, cv2.COLOR_GRAY2BGR)

    def tv(self, room, u, now):
        """u = seconds since the signal started to go."""
        if u < .28:                                             # picture tears first
            out = room.copy(); rng = np.random.default_rng(int(now * 30))
            for _ in range(9):
                y, h = int(rng.integers(0, H - 80)), int(rng.integers(10, 80)); out[y:y + h] = np.roll(out[y:y + h], int(rng.integers(-160, 160) * u / .28), 1)
            return cv2.multiply(cv2.addWeighted(out, 1 - u, self.noise_frame(now), u * 1.6, 0), self.tube, scale=1 / 255)
        if u < .95: return cv2.multiply(self.noise_frame(now), self.tube, scale=1 / 255)
        c = u - .95; out = self.card.copy()
        put(out, DEER[1], 130 * K, 536 * K + (6 * abs(math.sin(now * 4)) if now % 5 < 1.6 else 0), 2.9 * K)
        put(out, SANTA[1] if now % 3.2 < 1.7 else SANTA_BLINK if now % 3.2 < 1.85 else SANTA[2], 560 * K, 508 * K, 3.3 * K)
        self.draw_snow(out, now, 0, 100)
        jump = max(0., 1 - c / .5); glitch = now % 4.3 < .12                      # settle in, then hiccup now and again
        if jump: out = np.roll(out, int(jump**2 * 260), 0)
        if glitch: y = int(now * 977) % (H - 90); out[y:y + 70] = np.roll(out[y:y + 70], 46, 1)
        g = .05 + .75 * max(0., 1 - c / .7)
        out = cv2.addWeighted(out, 1 - g * .8, self.noise_frame(now), g, 0)
        return cv2.multiply(out, self.tube, scale=1 / 255)

    def on_card(self, now):
        d = self.gone(now); return d is not None and not self.santa_leaves_alone and d > TV + .28

    # ---- one frame --------------------------------------------------------
    def render(self, live, alpha, empty_room, now, hat_at):
        """live: 1280x720 BGR. alpha: float32 matte of you. empty_room: photo without you. hat_at: top of the chair."""
        t = self.clock(now); d = self.gone(now)
        if t is None:
            out = live.copy(); self.draw_snow(out, now, 0, 100); return out
        m = self.mirror
        if m:       # work on a flipped picture so Santa lands opposite your hand, flip back at the end
            live, empty_room, alpha = live[:, ::-1].copy(), empty_room[:, ::-1].copy(), alpha[:, ::-1].copy(); hat_at = (W - hat_at[0], hat_at[1])
        vanishing = d is not None and d >= 0
        you_go = vanishing and not self.santa_leaves_alone
        if t > 3.1: self.cue('bells')
        if t > 7.4: self.cue('land')
        if t > 8.12: self.cue('salute')
        if vanishing and self.parts is None: self.start_burst(live, alpha, t); self.cue('poof')

        out = empty_room.copy() if you_go else live.copy()
        self.draw_snow(out, now, 0, 50); self.draw_trail(out, t, False); self.draw_team(out, t, False)
        # nosy reindeer
        if t > 7.7:
            x = -95 + 150 * ease((t - 7.7) / .4) - (170 * ease((d - 2.4) / .5) if vanishing else 0)
            hop = 9 * abs(math.sin((d - .75) * 9)) if vanishing and .75 < d < 1.15 else 0
            put(out, DEER[1], x * K, 470 * K + hop, 6.2 * K, -4)
        if you_go and d > 1.4:
            hx, hy = hat_at[0], hat_at[1] - 13 * 4.6 * K + 8
            if d < 2.0: u = (d - 1.4) / .6; put(out, HAT, hx + 20 * math.sin(u * 7) * (1 - u), -90 + (hy + 90) * u * u, 4.6 * K, (1 - u) * -25)
            else:
                self.cue('hat'); b = math.exp(-(d - 2) * 7) * math.cos((d - 2) * 24); put(out, HAT, hx, hy + 9 * b, 4.6 * K, sx=1 + .12 * b, sy=1 - .16 * b)
        # you, in front of all that
        if not you_go: out = blend(live, out, alpha)
        elif d < .9: out = blend(live, out, alpha * np.clip((self.thr - d) * 14, 0, 1).astype(np.float32))
        self.draw_trail(out, t, True); self.draw_team(out, t, True)
        if t > 7.15:
            if not vanishing: self.draw_santa(out, t, True)
            elif d < .9:
                tmp = out.copy(); self.draw_santa(tmp, 8.5, False); out = blend(tmp, out, np.clip((self.thr - d) * 14, 0, 1).astype(np.float32))
        if vanishing: self.draw_burst(out, d)
        self.draw_snow(out, now, 50, 100)
        if m: out = out[:, ::-1].copy()
        self.draw_pops(out, now)
        if you_go and d > TV:
            self.cue('static')
            if d > TV + .95: self.cue('northpole')
            out = self.tv(out, d - TV, now)
        return out
