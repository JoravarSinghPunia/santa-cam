#!/usr/bin/env python3
"""Santa cam. Snap your fingers, get a sleigh. Salute Santa, disappear. See README.md."""
import argparse, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault('GLOG_minloglevel', '2'); os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '3')
import cv2
import numpy as np
import mediapipe as mp
import onnxruntime as ort
import cameras
from show import Show, W, H
from gestures import Snap, Salute

HERE = os.path.dirname(os.path.abspath(__file__))
ROOM, SETTINGS = os.path.join(HERE, 'empty_room.png'), os.path.join(HERE, 'settings.json')
A = lambda *p: os.path.join(HERE, *p)


class Matte:
    """Robust Video Matting: a soft cut-out of you."""
    def __init__(self):
        o = ort.SessionOptions(); o.intra_op_num_threads = min(4, os.cpu_count() or 2)
        self.s = ort.InferenceSession(A('assets', 'rvm.onnx'), o, providers=['CPUExecutionProvider'])
        self.r = [np.zeros((1, 1, 1, 1), np.float32)] * 4; self.ratio = np.array([.5], np.float32); self.fast = False

    def go_fast(self): self.fast = True; self.r = [np.zeros((1, 1, 1, 1), np.float32)] * 4

    def __call__(self, small):
        if self.fast: small = cv2.resize(small, (448, 252), interpolation=cv2.INTER_AREA)
        x = (small[..., ::-1].astype(np.float32) / 255).transpose(2, 0, 1)[None]
        _, a, *self.r = self.s.run(None, dict(src=x, r1i=self.r[0], r2i=self.r[1], r3i=self.r[2], r4i=self.r[3], downsample_ratio=self.ratio))
        a = cv2.resize(a[0, 0], (W, H), interpolation=cv2.INTER_LINEAR)
        return np.clip((a - .06) * 1.12, 0, 1).astype(np.float32)


class Eyes:
    """Hands and face."""
    def __init__(self):
        self.h = mp.solutions.hands.Hands(max_num_hands=2, model_complexity=0, min_detection_confidence=.5, min_tracking_confidence=.4)
        self.f = mp.solutions.face_detection.FaceDetection(model_selection=0, min_detection_confidence=.5)
        self.face, self.n, self.found = None, 0, False

    def __call__(self, small):
        rgb = small[..., ::-1].copy(); r = self.h.process(rgb); self.n += 1
        if self.n % 3 == 1:
            d = self.f.process(rgb).detections
            self.found = bool(d)
            if d:
                b = d[0].location_data.relative_bounding_box
                self.face = ((b.xmin + b.width / 2) * W, (b.ymin + b.height / 2) * H, b.width * W, b.height * H)
        return [[(p.x * W, p.y * H) for p in h.landmark] for h in (r.multi_hand_landmarks or [])], self.face


def fit(f):
    """Crop to 16:9, scale to 1280x720."""
    h, w = f.shape[:2]
    if w * 9 > h * 16: c = (w - h * 16 // 9) // 2; f = f[:, c:w - c]
    elif w * 9 < h * 16: c = (h - w * 9 // 16) // 2; f = f[c:h - c]
    return cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA) if f.shape[:2] != (H, W) else f.copy()


class App:
    """Everything except the camera and the windows, so it can be tested on a video file."""
    def __init__(self):
        self.matte, self.eyes, self.snap, self.salute, self.show = Matte(), Eyes(), Snap(), Salute(), Show()
        self.pool = ThreadPoolExecutor(2); self.gain = np.ones(3, np.float32); self.hands, self.face = [], None
        self.room = cv2.imread(ROOM) if os.path.exists(ROOM) else None
        self.hat = None; self.slow = 0
        self.room_problem = ''; self.cap = None; self.off = 0
        if self.room is not None and (self.room.mean() < 12 or self.someone_in(self.room)): self.room = None; self.room_problem = 'Old room photo was no good. '
        if os.path.exists(SETTINGS): self.hat = json.load(open(SETTINGS)).get('hat')

    def someone_in(self, photo):
        """True if there is a person in this picture."""
        small = cv2.resize(photo, (640, 360), interpolation=cv2.INTER_AREA); m, e = Matte(), Eyes()
        for _ in range(4): a = m(small)
        return e(small)[1] is not None or float((a > .5).mean()) > .05

    # taking the empty-room photo: no timer, it waits until it can see that you have gone
    def start_room(self, now): self.reset(); self.cap = dict(t0=now, clear=None, shots=[]); self.eyes.face = None

    def room_step(self, live, alpha, now):
        c = self.cap; here = float((alpha > .5).mean()); fresh = self.eyes.n % 3 == 1
        if self.face is not None and fresh and not self.eyes.found: self.face = self.eyes.face = None
        empty = self.face is None and not self.hands and here < (.015 if now - c['t0'] < 25 else .05)
        if not empty: c['clear'] = None; c['shots'] = []; return
        if c['clear'] is None: c['clear'] = now
        if now - c['clear'] > 1.5: c['shots'].append(live.copy())
        if len(c['shots']) >= 20:
            photo = np.median(np.array(c['shots']), 0).astype(np.uint8); self.cap = None
            if self.someone_in(photo): self.room_problem = 'Still saw someone. '; self.show.cues.append('static'); return
            self.room, self.room_problem = photo, ''; self.gain[:] = 1; self.off = 0; cv2.imwrite(ROOM, photo); self.show.cues.append('salute')

    def reset(self): self.show.reset(); self.salute.since = None; self.snap.hands = []

    def hat_at(self):
        if self.hat: return tuple(self.hat)
        if self.face: return self.face[0], min(self.face[1] + self.face[3] * .55, H - 120)
        return W / 2, H * .6

    def step(self, live, now):
        t0 = time.time(); out = self._step(live, now)
        if not self.matte.fast:                    # slower computer: use a smaller cut-out
            self.slow = max(0, self.slow + (1 if time.time() - t0 > .045 else -1))
            if self.slow > 60 and self.show.phase(now) == 'READY': self.matte.go_fast()
        return out

    def _step(self, live, now):
        small = cv2.resize(live, (640, 360), interpolation=cv2.INTER_AREA)
        m = self.pool.submit(self.matte, small); e = self.pool.submit(self.eyes, small)
        alpha = m.result(); self.hands, self.face = e.result()
        if self.cap is not None: self.room_step(live, alpha, now)
        s = self.snap.update(self.hands, now); ph = self.show.phase(now)
        if s and ph == 'READY' and self.room is not None and self.cap is None: self.show.snap(now, s, self.face)
        if ph == 'WAITING FOR SALUTE' and self.salute.update(self.hands, self.face, now): self.show.salute(now)
        room = self.room if self.room is not None else live
        if self.room is not None:
            if self.show.gone(now) is None:       # keep the empty-room photo matched to the current light
                bg = cv2.resize(alpha, (160, 90)) < .02
                if bg.sum() > 1500:
                    g = cv2.resize(live, (160, 90), interpolation=cv2.INTER_AREA)[bg].mean(0) / np.maximum(cv2.resize(self.room, (160, 90), interpolation=cv2.INTER_AREA)[bg].mean(0), 1)
                    diff = np.abs(cv2.resize(live, (160, 90), interpolation=cv2.INTER_AREA)[bg] - cv2.resize(self.room, (160, 90), interpolation=cv2.INTER_AREA)[bg] * self.gain).mean()
                    self.off += .05 * (diff - self.off)
                    self.gain += .1 * (np.clip(g, .7, 1.4) - self.gain)
            room = cv2.convertScaleAbs(cv2.multiply(self.room, tuple(float(x) for x in self.gain) + (0.,)))
        return self.show.render(live, alpha, room, now, self.hat_at())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--no-virtual', action='store_true'); ap.add_argument('--no-sound', action='store_true')
    a = ap.parse_args()
    try: saved = json.load(open(SETTINGS))
    except Exception: saved = {}
    print('Cameras:'); cams = cameras.allowed()
    if cams is None: cams = [(0, '0', 'camera 0', 'camera')]
    if not cams: sys.exit('\nNo USB camera or laptop webcam found. Plug the webcam in or open the laptop lid, and check\nSystem Settings > Privacy & Security > Camera allows Terminal. Then run this again.')
    at = next((n for n, c in enumerate(cams) if c[1] == saved.get('camera_id')), 0)

    def open_cam():
        c = cv2.VideoCapture(cams[at][0], cv2.CAP_AVFOUNDATION if sys.platform == 'darwin' else cv2.CAP_ANY)
        c.set(cv2.CAP_PROP_FRAME_WIDTH, W); c.set(cv2.CAP_PROP_FRAME_HEIGHT, H); c.set(cv2.CAP_PROP_FPS, 30); print('Using', cams[at][2]); return c
    def save(): json.dump({'camera_id': cams[at][1], 'room_camera': room_cam, 'hat': app.hat}, open(SETTINGS, 'w'))

    app = App(); room_cam = saved.get('room_camera')
    if app.room is not None and room_cam not in (None, cams[at][1]): app.room = None; app.room_problem = 'Different camera. '
    cam = open_cam(); vcam = None
    if not a.no_virtual:
        try:
            import pyvirtualcam
            vcam = pyvirtualcam.Camera(1920, 1080, 30, fmt=pyvirtualcam.PixelFormat.BGR); print('Virtual camera on:', vcam.device)
        except Exception as x:
            print('\nNo virtual camera:', x, '\nOBS must be installed, its virtual camera started once, and OBS must be QUIT (Cmd+Q) while this runs.\nMeanwhile: press F for the stand-in meeting screen.\n')
    sound = not a.no_sound and sys.platform == 'darwin'
    ui = cv2.imread(A('assets', 'meeting.png')); corner = cv2.imread(A('assets', 'corners.png'), 0)[..., None] > 127
    win = 'Santa cam controls'; cv2.namedWindow(win, cv2.WINDOW_NORMAL); cv2.resizeWindow(win, 960, 540)

    def click(ev, x, y, *_):
        if ev == cv2.EVENT_LBUTTONDOWN: app.hat = [int(x), int(y)]; save()
    cv2.setMouseCallback(win, click)

    def next_cam():
        nonlocal at, cam, dark_since
        dark_since = None
        if len(cams) < 2: return
        cam.release(); at = (at + 1) % len(cams); cam = open_cam(); app.reset(); app.cap = None
        app.room = None; app.room_problem = 'New camera. '; save()
    meeting, mirror, flip_card, dark_since, tried, fps, last, had_room = False, False, True, None, 0, 30., time.time(), app.room is not None
    while True:
        ok, f = cam.read()
        if not ok: f = np.zeros((H, W, 3), np.uint8); time.sleep(.03)
        live = fit(f); now = time.time(); fps += .05 * (1 / max(now - last, 1e-3) - fps); last = now
        dark = live[::8, ::8].mean() < 12
        dark_since = (dark_since or now) if dark else None
        if dark and now - dark_since > 3 and tried < len(cams) - 1: tried += 1; print(cams[at][2], 'is black, trying the next one'); next_cam(); continue
        out = app.step(live, now); ph = app.show.phase(now)
        if app.room is not None and not had_room: room_cam = cams[at][1]; save()
        had_room = app.room is not None
        # Teams shows you your own preview mirrored, so the end screen goes out flipped to read properly there
        send = out[:, ::-1].copy() if mirror or (flip_card and app.show.on_card(now)) else out
        if vcam: vcam.send(cv2.resize(send, (1920, 1080), interpolation=cv2.INTER_LINEAR))      # the size OBS's camera advertises
        for c in app.show.cues:
            if sound and os.path.exists(A('sounds', c + '.wav')): subprocess.Popen(['afplay', A('sounds', c + '.wav')])
        app.show.cues.clear()

        # controls window (never sent to Teams)
        v = out.copy(); say = lambda s, y, c=(255, 255, 255), z=.8: (cv2.putText(v, s, (24, y), 0, z, (0, 0, 0), 5, cv2.LINE_AA), cv2.putText(v, s, (24, y), 0, z, c, 2, cv2.LINE_AA))
        for h in app.hands:
            for p in h: cv2.circle(v, (int(p[0]), int(p[1])), 4, (90, 230, 120) if app.snap.armed else (255, 200, 80), -1)
        if ph != 'END SCREEN': hx, hy = map(int, app.hat_at()); cv2.drawMarker(v, (hx, hy), (60, 60, 255), cv2.MARKER_TILTED_CROSS, 26, 3)
        amber = (80, 220, 255)
        if dark: say('BLACK PICTURE - camera covered?' + (' PRESS C' if len(cams) > 1 else ''), 60, (80, 80, 255), 1.3)
        elif app.cap is not None: say('GET RIGHT OUT OF FRAME, I can still see you' if app.cap['clear'] is None else 'All clear, stay out... wait for the beep', 60, amber, 1.1)
        elif app.room is None: say(app.room_problem + 'Press B, then leave the frame', 60, amber, 1.1)
        elif ph == 'READY' and app.off > 22: say('Camera or lights moved? Press B to redo the empty room', 60, amber, 1.0)
        else: say(ph + ('   (snap armed)' if ph == 'READY' and app.snap.armed else ''), 60, (120, 255, 160), 1.2)
        say(f'{cams[at][3]}: {cams[at][2]}   {fps:.0f} fps   ending: ' + ('Santa leaves you behind' if app.show.santa_leaves_alone else 'you both vanish'), 96, z=.7)
        say('Virtual camera: ON, pick OBS Virtual Camera in Teams' if vcam else 'Virtual camera: OFF, see Terminal', 126, (120, 255, 160) if vcam else (80, 80, 255), .7)
        say('SPACE next | R reset | B empty room | E ending | click = top of chair | C camera | M mirror | T flip end text | F meeting | Q quit', H - 22, z=.54)
        cv2.imshow(win, v)
        if meeting:
            s = cv2.resize(send[:, ::-1], (1120, 630), interpolation=cv2.INTER_AREA); page = ui.copy(); page[170:800, 70:1190] = np.where(corner, s, ui[170:800, 70:1190]); cv2.imshow('Meeting', page)

        k = cv2.waitKey(1) & 0xFF
        if k in (ord('q'), 27): break
        elif k == ord(' '):
            if ph == 'READY' and app.room is not None and app.cap is None: app.show.snap(now, None, app.face)
            elif ph in ('DONE', 'END SCREEN'): app.reset()
            else: app.show.salute(now)
        elif k == ord('r'): app.reset()
        elif k == ord('b'): app.start_room(now)
        elif k == ord('e'): app.show.santa_leaves_alone ^= True
        elif k == ord('m'): mirror = not mirror
        elif k == ord('t'): flip_card = not flip_card
        elif k == ord('c'): next_cam()
        elif k == ord('f'):
            meeting = not meeting
            if meeting: cv2.namedWindow('Meeting', cv2.WINDOW_NORMAL); cv2.setWindowProperty('Meeting', cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
            else: cv2.destroyWindow('Meeting')
    cam.release(); cv2.destroyAllWindows()
    if vcam: vcam.close()


if __name__ == '__main__': main()
