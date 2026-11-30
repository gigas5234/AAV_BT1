"""Tiny offline audio engine (numpy only): sample loading, pitched playback,
FFT EQ, convolution reverb, panning, loudness helpers. 48 kHz stereo float."""
import os, re, wave, glob, math
import numpy as np

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, 'samples')
_cache = {}


def read_wav(path):
    if path in _cache:
        return _cache[path]
    with open(path, 'rb') as fh:
        data = fh.read()
    # minimal RIFF parser (PCM 16/24/32, float32)
    pos = 12
    fmt = None
    raw = None
    while pos < len(data) - 8:
        cid = data[pos:pos + 4]
        size = int.from_bytes(data[pos + 4:pos + 8], 'little')
        body = data[pos + 8:pos + 8 + size]
        if cid == b'fmt ':
            tag = int.from_bytes(body[0:2], 'little')
            ch = int.from_bytes(body[2:4], 'little')
            sr = int.from_bytes(body[4:8], 'little')
            bits = int.from_bytes(body[14:16], 'little')
            if tag == 0xFFFE:
                tag = int.from_bytes(body[24:26], 'little')
            fmt = (tag, ch, sr, bits)
        elif cid == b'data':
            raw = body
        pos += 8 + size + (size & 1)
    tag, ch, sr, bits = fmt
    if tag == 3:
        x = np.frombuffer(raw, '<f4').astype(np.float64)
    elif bits == 16:
        x = np.frombuffer(raw, '<i2').astype(np.float64) / 32768
    elif bits == 24:
        b = np.frombuffer(raw[:len(raw) // 3 * 3], np.uint8).reshape(-1, 3)
        v = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        v = np.where(v >= 1 << 23, v - (1 << 24), v)
        x = v.astype(np.float64) / (1 << 23)
    else:
        x = np.frombuffer(raw, '<i4').astype(np.float64) / 2 ** 31
    x = x[:len(x) // ch * ch].reshape(-1, ch)
    if ch == 1:
        x = np.repeat(x, 2, 1)
    x = x[:, :2]
    if sr != SR:
        x = resample(x, sr / SR)
    _cache[path] = x
    return x


def resample(x, ratio):
    """Read x at `ratio` samples per output sample (ratio > 1 = higher pitch / shorter). Cubic."""
    n = int(len(x) / ratio) - 3
    if n <= 0:
        return np.zeros((1, x.shape[1]))
    pos = np.arange(n) * ratio
    i = pos.astype(np.int64)
    f = (pos - i)[:, None]
    i = np.clip(i, 1, len(x) - 3)
    p0, p1, p2, p3 = x[i - 1], x[i], x[i + 1], x[i + 2]
    return p1 + 0.5 * f * (p2 - p0 + f * (2 * p0 - 5 * p1 + 4 * p2 - p3 + f * (3 * (p1 - p2) + p3 - p0)))


NOTE = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}


def midi(name):
    """Scientific pitch name → MIDI (C4 = 60)."""
    m = re.match(r'([A-G]#?)(-?\d)', name)
    return 12 * (int(m.group(2)) + 1) + NOTE[m.group(1)]


class Inst:
    """A sampled instrument: VSCO note names are one octave below scientific pitch."""

    def __init__(self, pattern, vsco_offset=12, trim=0.0):
        self.zones = {}
        for p in glob.glob(os.path.join(SAMPLES, pattern)):
            m = re.search(r'_([A-G]#?\d)[_.]', os.path.basename(p).replace('KSHarp_', 'KSHarp__'))
            if not m:
                m = re.search(r'([A-G]#?\d)', os.path.basename(p))
            mi = midi(m.group(1)) + vsco_offset
            self.zones.setdefault(mi, []).append(p)
        self.keys = np.array(sorted(self.zones))
        self.rr = 0
        self.trim = trim
        assert len(self.keys), pattern

    def note(self, m, dur=None, vel=1.0, release=0.12, attack=0.0, glide=0.0):
        k = self.keys[np.argmin(np.abs(self.keys - m))]
        files = self.zones[k]
        x = read_wav(files[self.rr % len(files)])
        self.rr += 1
        if self.trim:
            x = x[int(self.trim * SR):]
        ratio = 2 ** ((m - k) / 12)
        if glide:
            # pitch glide over the note (semitones), e.g. a yawning slide
            n = int((dur or len(x) / SR) * SR)
            r = ratio * 2 ** (np.linspace(0, glide, n) / 12)
            pos = np.cumsum(r)
            pos = pos[pos < len(x) - 3]
            i = pos.astype(np.int64)
            f = (pos - i)[:, None]
            y = x[i] * (1 - f) + x[i + 1] * f
        else:
            y = resample(x, ratio) if abs(ratio - 1) > 1e-4 else x.copy()
        if dur is not None:
            n = int(dur * SR)
            rl = int(release * SR)
            y = y[:n + rl]
            if len(y) > n:
                env = np.ones(len(y))
                env[n:] = np.linspace(1, 0, len(y) - n) ** 1.5
                y = y * env[:, None]
        if attack:
            a = min(len(y), int(attack * SR))
            y[:a] *= np.linspace(0, 1, a)[:, None]
        return y * vel


class Track:
    def __init__(self, dur):
        self.buf = np.zeros((int(dur * SR) + SR, 2))

    def add(self, sig, t, gain=1.0, pan=0.0):
        if sig.ndim == 1:
            sig = np.stack([sig, sig], 1)
        i = int(round(t * SR))
        if i < 0:
            sig = sig[-i:]
            i = 0
        j = min(len(self.buf), i + len(sig))
        if j <= i:
            return
        a = (pan + 1) * math.pi / 4                 # equal-power pan
        g = np.array([math.cos(a), math.sin(a)]) * math.sqrt(2) * gain
        self.buf[i:j] += sig[:j - i] * g

    def out(self, dur):
        return self.buf[:int(dur * SR)]


# ── processing ─────────────────────────────────────────────────────────────────
def fft_eq(x, fn):
    """Zero-phase EQ: fn(freqs) → linear gain."""
    n = len(x)
    N = 1 << (n - 1).bit_length()
    X = np.fft.rfft(x, N, axis=0)
    fr = np.fft.rfftfreq(N, 1 / SR)
    X *= fn(fr)[:, None]
    return np.fft.irfft(X, N, axis=0)[:n]


def lp(fc, order=2):
    return lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * order))


def hp(fc, order=2):
    return lambda f: 1 / np.sqrt(1 + (fc / np.maximum(f, 1e-3)) ** (2 * order))


def bp(fc, q):
    return lambda f: 1 / np.sqrt(1 + (q * (f / fc - fc / np.maximum(f, 1e-3))) ** 2)


def shelf(fc, db, high=True):
    g = 10 ** (db / 20)

    def fn(f):
        w = 1 / (1 + (fc / np.maximum(f, 1e-3)) ** 2) if high else 1 / (1 + (f / fc) ** 2)
        return 1 + (g - 1) * w
    return fn


def reverb_ir(rt60=1.3, pre=0.018, size=1.0, seed=3, bright=6000):
    rng = np.random.default_rng(seed)
    n = int(rt60 * 1.6 * SR)
    t = np.arange(n) / SR
    env = np.exp(-6.9 * t / rt60)
    ir = rng.standard_normal((n, 2)) * env[:, None]
    ir = fft_eq(ir, lp(bright, 1))
    # a few early reflections
    for d, g in ((0.011, 0.5), (0.019, 0.38), (0.027, 0.3), (0.041, 0.22)):
        k = int(d * size * SR)
        ir[k, 0] += g * 2.5
        ir[k + int(0.003 * SR), 1] += g * 2.5
    ir = np.concatenate([np.zeros((int(pre * SR), 2)), ir])
    return ir / np.sqrt((ir ** 2).sum() / 2)


def convolve(x, ir):
    n = len(x) + len(ir) - 1
    N = 1 << (n - 1).bit_length()
    X = np.fft.rfft(x, N, axis=0)
    H = np.fft.rfft(ir, N, axis=0)
    return np.fft.irfft(X * H, N, axis=0)[:len(x)]


def wet(x, ir, mix):
    return x + convolve(x, ir) * mix


def noise(dur, seed=None, color='white'):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    x = rng.standard_normal(n)
    if color == 'brown':
        x = np.cumsum(x)
        x -= np.convolve(x, np.ones(2001) / 2001, 'same')
        x /= np.abs(x).max() + 1e-9
    elif color == 'pink':
        x = fft_eq(x[:, None], lambda f: 1 / np.sqrt(np.maximum(f, 20) / 20))[:, 0]
        x /= np.abs(x).max() + 1e-9
    return x


def env_ad(n, a, d, curve=1.0):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-5)) * np.exp(-np.maximum(t - a, 0) / max(d, 1e-5))
    return e ** curve


def stereo(x, width=0.0, seed=1):
    """Mono → stereo with a little decorrelation."""
    if width <= 0:
        return np.stack([x, x], 1)
    d = int(0.0006 * SR * width)
    l = x
    r = np.concatenate([np.zeros(d), x[:-d]]) if d else x
    return np.stack([l, r], 1)


def write_wav(path, x, sr=SR):
    x = np.clip(x, -1, 1)
    pcm = (x * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return path


def soft_limit(x, ceiling=0.88):
    """Gentle soft-knee limiter (tanh above the knee), oversampled ×4 to tame inter-sample peaks."""
    up = resample(x, 0.25)
    knee = ceiling * 0.8
    a = np.abs(up)
    over = a > knee
    y = up.copy()
    y[over] = np.sign(up[over]) * (knee + (ceiling - knee) * np.tanh((a[over] - knee) / (ceiling - knee)))
    return resample(y, 4.0)[:len(x)] if len(resample(y, 4.0)) >= len(x) else np.pad(resample(y, 4.0), ((0, len(x) - len(resample(y, 4.0))), (0, 0)))
