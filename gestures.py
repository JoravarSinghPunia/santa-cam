"""Finger snap and salute, worked out from MediaPipe's 21 hand points."""
import math


def _d(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])


class Snap:
    """Thumb pressed to middle finger, then the middle finger whips down into the palm."""
    def __init__(self, touch=.38, window=.35):
        self.touch, self.window = touch, window; self.hands = []      # [wrist, last_touch_time, touch_start]

    def update(self, hands, now):
        self.hands = [h for h in self.hands if now - h[1] < self.window]
        self.armed = False
        for p in hands:
            if not all(12 < p[k][0] < 1268 and 12 < p[k][1] < 708 for k in (4, 9, 12)): continue      # whole snap must be in shot
            palm = max(_d(p[0], p[9]), _d(p[5], p[17]) * 1.2, 1.)
            gap = _d(p[4], p[12]) / palm
            centre = ((p[0][0] + p[5][0] + p[17][0]) / 3, (p[0][1] + p[5][1] + p[17][1]) / 3)
            tip = _d(p[12], centre) / palm
            near = [h for h in self.hands if _d(h[0], p[0]) < palm * 1.2]
            if gap < self.touch and tip > .45:
                if near: near[0][0], near[0][1] = p[0], now
                else: self.hands.append([p[0], now, now])
                self.armed = True
            elif near and gap > .5 and tip < .62 and near[0][1] - near[0][2] >= .06:
                self.hands.clear(); return ((p[4][0] + p[12][0]) / 2, (p[4][1] + p[12][1]) / 2)
        return None


class Salute:
    """Flat hand, fingertips by your temple, held for a moment."""
    def __init__(self, hold=.25): self.hold, self.since, self.seen = hold, None, 0

    def update(self, hands, face, now):
        ok = face is not None and any(self._is(p, face) for p in hands)
        if ok:
            self.seen = now
            if self.since is None: self.since = now
            if now - self.since >= self.hold: self.since = None; return True
        elif now - self.seen > .15: self.since = None
        return False

    @staticmethod
    def _is(p, face):
        cx, cy, fw, fh = face                                  # centre and size of the face
        palm = max(_d(p[0], p[9]), 1.)
        flat = all(_d(p[k], p[0]) > _d(p[k - 2], p[0]) * 1.05 for k in (8, 12))
        tip = ((p[8][0] + p[12][0]) / 2, (p[8][1] + p[12][1]) / 2)
        side = 1 if p[0][0] > cx else -1
        temple = (cx + side * fw * .5, cy - fh * .42)
        return flat and palm > fw * .2 and _d(tip, temple) < fw * .62 and abs(p[0][0] - cx) > fw * .55 and p[0][1] > tip[1] - palm * .2
