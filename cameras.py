"""Which cameras are allowed: a USB webcam first, otherwise the laptop's own. Never iPhones or virtual cameras."""
import sys

BLOCKED = ('obs', 'virtual', 'iphone', 'ipad', 'desk view', 'snap camera', 'capture screen')


def _code(n): return bytes((int(n) >> s) & 255 for s in (24, 16, 8, 0)).decode('latin-1').strip().lower()


def kind(name, model, dev_type, transport, continuity):
    text = f'{name} {model}'.lower(); dev_type = str(dev_type).lower()
    if continuity or 'continuity' in dev_type or 'deskview' in dev_type or any(b in text for b in BLOCKED): return None
    if transport == 'usb': return 'USB camera'
    if transport == 'bltn' or 'builtin' in dev_type or 'facetime' in text or 'macbook' in text: return 'laptop webcam'
    return None


def allowed():
    """[(opencv index, unique id, name, kind)], USB cameras first. None if this isn't a Mac."""
    if sys.platform != 'darwin': return None
    import AVFoundation as AV
    D = AV.AVCaptureDevice
    devs = list(D.devicesWithMediaType_(AV.AVMediaTypeVideo) or []) + list(D.devicesWithMediaType_(AV.AVMediaTypeMuxed) or [])
    devs.sort(key=lambda d: str(d.uniqueID()))            # the same order OpenCV numbers them in
    out = []
    for n, d in enumerate(devs):
        get = lambda f, default='': getattr(d, f)() if hasattr(d, f) else default
        k = kind(str(d.localizedName()), str(get('modelID')), str(get('deviceType')), _code(get('transportType', 0)), bool(get('isContinuityCamera', False)))
        print(f'  {"use " if k else "skip"}  {d.localizedName()}' + (f'  ({k})' if k else ''))
        if k: out.append((n, str(d.uniqueID()), str(d.localizedName()), k))
    return sorted(out, key=lambda c: c[3] != 'USB camera')
