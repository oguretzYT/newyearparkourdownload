import ctypes
import math
import os
import random
import struct
import sys
import tempfile
import threading
import wave

try:
    import winsound
except ImportError:
    winsound = None

from config import TRACKS, clamp


# === СИНТЕЗ WAV (МУЗЫКА + SFX) БЕЗ СТОРОННИХ БИБЛИОТЕК ===
def save_wav(path, samples, sr=16000, drive=1.0, peak=29000):
    raw = bytearray(len(samples) * 2)
    pack = struct.pack_into
    for i, v in enumerate(samples):
        val = int(math.tanh(v * drive) * peak)
        pack("<h", raw, i * 2, val)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(raw)


def build_phonk_wav(wav_path):
    """Трек 1: Drift Phonk (132 BPM, D minor)."""
    sr = 16000
    bpm = 132.0
    step_s = (60.0 / bpm) / 4.0
    bars = 8
    total_samples = int(bars * 16 * step_s * sr)
    buf = [0.0] * total_samples
    rng = random.Random(2026)

    notes = {
        "A1": 55.00, "Bb1": 58.27, "D2": 73.42, "E2": 82.41, "F2": 87.31,
        "Cs5": 554.37, "D5": 587.33, "E5": 659.25, "F5": 698.46,
        "G5": 783.99, "A5": 880.00, "Bb5": 932.33,
    }
    bass_bars = ["D2", "D2", "F2", "E2", "D2", "D2", "Bb1", "A1"]
    cowbell_bars = [
        [(0, "D5"), (2, "D5"), (4, "A5"), (6, "G5"), (8, "F5"), (10, "G5"), (12, "F5"), (14, "E5")],
        [(0, "D5"), (3, "D5"), (6, "F5"), (8, "A5"), (10, "G5"), (12, "F5"), (14, "D5")],
        [(0, "F5"), (2, "F5"), (4, "G5"), (6, "A5"), (8, "F5"), (10, "E5"), (12, "F5"), (14, "G5")],
        [(0, "A5"), (2, "G5"), (4, "F5"), (6, "E5"), (8, "G5"), (10, "F5"), (12, "E5"), (14, "D5")],
        [(0, "D5"), (2, "D5"), (4, "A5"), (6, "A5"), (8, "G5"), (10, "F5"), (12, "E5"), (14, "F5")],
        [(0, "D5"), (3, "F5"), (6, "G5"), (8, "A5"), (10, "G5"), (12, "F5"), (14, "D5")],
        [(0, "Bb5"), (2, "A5"), (4, "G5"), (6, "F5"), (8, "Bb5"), (10, "A5"), (12, "G5"), (14, "F5")],
        [(0, "A5"), (2, "G5"), (4, "F5"), (6, "E5"), (8, "A5"), (10, "G5"), (12, "F5"), (14, "Cs5")],
    ]

    two_pi_sr = 2.0 * math.pi / sr
    kick_len = int(0.16 * sr)
    snare_len = int(0.15 * sr)
    hat_len = int(0.055 * sr)
    bell_len = int(0.18 * sr)
    bass_len = int(6 * step_s * sr)

    def add_kick(start):
        ph = 0.0
        for i in range(kick_len):
            idx = start + i
            if idx >= total_samples:
                break
            t = i / sr
            ph += (48.0 + 130.0 * math.exp(-32.0 * t)) * two_pi_sr
            buf[idx] += 0.62 * math.tanh(1.9 * math.sin(ph) * math.exp(-15.0 * t))

    def add_snare(start):
        for i in range(snare_len):
            idx = start + i
            if idx >= total_samples:
                break
            t = i / sr
            body = math.sin(185.0 * two_pi_sr * i) * math.exp(-26.0 * t)
            buf[idx] += 0.34 * (rng.uniform(-1.0, 1.0) * math.exp(-20.0 * t) * 0.78 + body * 0.45)

    def add_hat(start, vol=0.14):
        prev = 0.0
        for i in range(hat_len):
            idx = start + i
            if idx >= total_samples:
                break
            t = i / sr
            n = rng.uniform(-1.0, 1.0)
            buf[idx] += vol * (n - prev) * math.exp(-58.0 * t)
            prev = n

    def add_cowbell(start, freq):
        f2 = freq * 1.482
        for i in range(bell_len):
            idx = start + i
            if idx >= total_samples:
                break
            t = i / sr
            w1 = 1.0 if math.sin(freq * two_pi_sr * i) >= 0.0 else -1.0
            w2 = 1.0 if math.sin(f2 * two_pi_sr * i) >= 0.0 else -1.0
            env = min(1.0, t / 0.003) * math.exp(-14.5 * t)
            buf[idx] += 0.21 * env * math.tanh(2.4 * (w1 + 0.8 * w2) * 0.5)

    def add_808(start, freq):
        for i in range(bass_len):
            idx = start + i
            if idx >= total_samples:
                break
            t = i / sr
            env = min(1.0, t / 0.008) * math.exp(-2.8 * t)
            sig = math.sin(freq * two_pi_sr * i) + 0.25 * math.sin(2.0 * freq * two_pi_sr * i)
            buf[idx] += 0.36 * env * math.tanh(3.1 * sig)

    for b in range(bars):
        off = b * 16
        for st in ((0, 6, 10, 14) if b in (3, 7) else (0, 6, 10)):
            add_kick(int((off + st) * step_s * sr))
        bf = notes[bass_bars[b]]
        for st in (0, 6, 10):
            add_808(int((off + st) * step_s * sr), bf)
        for st in (4, 12):
            add_snare(int((off + st) * step_s * sr))
        h_steps = list(range(0, 16, 2))
        if b in (1, 3, 5, 7):
            h_steps.extend([13, 15])
        if b == 7:
            h_steps.append(11)
        for st in h_steps:
            add_hat(int((off + st) * step_s * sr), 0.10 if st % 2 else 0.15)
        for st, n_name in cowbell_bars[b]:
            add_cowbell(int((off + st) * step_s * sr), notes[n_name])

    save_wav(wav_path, buf, sr=sr, drive=1.15)


def build_jingle_phonk_wav(wav_path):
    """Трек 2: агрессивный новогодний Jingle Phonk (148 BPM, E minor)."""
    sr = 16000
    bpm = 148.0
    step_s = (60.0 / bpm) / 4.0
    bars = 8
    total_samples = int(bars * 16 * step_s * sr)
    buf = [0.0] * total_samples
    rng = random.Random(2027)

    notes = {
        "B1": 61.74, "C2": 65.41, "D2": 73.42, "E2": 82.41,
        "E5": 659.25, "Fs5": 739.99, "G5": 783.99, "A5": 880.00, "B5": 987.77,
    }
    bass_bars = ["E2", "E2", "E2", "E2", "C2", "E2", "D2", "B1"]
    cowbell_bars = [
        [(0, "G5"), (4, "G5"), (8, "G5"), (14, "G5")],
        [(0, "G5"), (4, "G5"), (8, "G5"), (12, "B5"), (14, "A5")],
        [(0, "G5"), (4, "B5"), (8, "E5"), (13, "Fs5")],
        [(0, "G5"), (6, "G5"), (8, "B5"), (10, "A5"), (12, "G5"), (14, "Fs5")],
        [(0, "A5"), (4, "A5"), (8, "A5"), (13, "A5")],
        [(0, "A5"), (4, "G5"), (8, "G5"), (12, "G5"), (14, "G5")],
        [(0, "G5"), (4, "Fs5"), (8, "Fs5"), (12, "G5")],
        [(0, "Fs5"), (4, "Fs5"), (8, "B5"), (10, "A5"), (12, "G5"), (14, "Fs5")],
    ]

    two_pi_sr = 2.0 * math.pi / sr
    kick_len = int(0.15 * sr)
    snare_len = int(0.14 * sr)
    hat_len = int(0.05 * sr)
    bell_len = int(0.19 * sr)
    bass_len = int(4 * step_s * sr)

    def add_kick(start):
        ph = 0.0
        for i in range(kick_len):
            idx = start + i
            if idx >= total_samples:
                break
            t = i / sr
            ph += (50.0 + 160.0 * math.exp(-36.0 * t)) * two_pi_sr
            buf[idx] += 0.68 * math.tanh(2.4 * math.sin(ph) * math.exp(-16.0 * t))

    def add_snare(start):
        for i in range(snare_len):
            idx = start + i
            if idx >= total_samples:
                break
            t = i / sr
            body = math.sin(210.0 * two_pi_sr * i) * math.exp(-28.0 * t)
            buf[idx] += 0.38 * (rng.uniform(-1.0, 1.0) * math.exp(-22.0 * t) * 0.85 + body * 0.4)

    def add_hat(start, vol=0.12):
        prev = 0.0
        for i in range(hat_len):
            idx = start + i
            if idx >= total_samples:
                break
            t = i / sr
            n = rng.uniform(-1.0, 1.0)
            buf[idx] += vol * (n - prev) * math.exp(-64.0 * t)
            prev = n

    def add_cowbell(start, freq):
        f2 = freq * 1.495
        for i in range(bell_len):
            idx = start + i
            if idx >= total_samples:
                break
            t = i / sr
            w1 = 1.0 if math.sin(freq * two_pi_sr * i) >= 0.0 else -1.0
            w2 = 1.0 if math.sin(f2 * two_pi_sr * i) >= 0.0 else -1.0
            sub = math.sin(freq * 0.5 * two_pi_sr * i) * 0.25
            env = min(1.0, t / 0.0025) * math.exp(-12.5 * t)
            buf[idx] += 0.24 * env * math.tanh(3.2 * (w1 + 0.85 * w2) * 0.5 + sub)

    def add_808(start, freq, slide=1.0):
        ph = 0.0
        for i in range(bass_len):
            idx = start + i
            if idx >= total_samples:
                break
            t = i / sr
            f = freq * (1.0 + (slide - 1.0) * min(1.0, t / 0.14))
            ph += f * two_pi_sr
            env = min(1.0, t / 0.006) * math.exp(-3.2 * t)
            sig = math.sin(ph) + 0.35 * math.sin(2.0 * ph)
            buf[idx] += 0.39 * env * math.tanh(3.8 * sig)

    for b in range(bars):
        off = b * 16
        k_steps = (0, 3, 6, 8, 11, 14) if b in (3, 7) else (0, 3, 6, 10, 14)
        for st in k_steps:
            add_kick(int((off + st) * step_s * sr))
        bf = notes[bass_bars[b]]
        for idx_s, st in enumerate((0, 6, 10, 14)):
            sl = 1.25 if (b == 7 and idx_s == 3) else 1.0
            add_808(int((off + st) * step_s * sr), bf, slide=sl)
        for st in (4, 12):
            add_snare(int((off + st) * step_s * sr))
        for st in range(16):
            if st in (1, 5, 9) and b not in (3, 7):
                continue
            add_hat(int((off + st) * step_s * sr), 0.14 if st % 2 == 0 else 0.09)
        for st, n_name in cowbell_bars[b]:
            add_cowbell(int((off + st) * step_s * sr), notes[n_name])

    save_wav(wav_path, buf, sr=sr, drive=1.25)


def build_sfx_wavs(sfx_paths):
    """Генерирует недостающие WAV звуковых эффектов."""
    sr = 16000
    two_pi_sr = 2.0 * math.pi / sr
    rng = random.Random(77)

    # 1. Прыжок
    if not os.path.exists(sfx_paths["jump"]):
        n = int(0.13 * sr)
        ph, buf = 0.0, []
        for i in range(n):
            t = i / sr
            f = 210.0 + (560.0 - 210.0) * (t / 0.13)
            ph += f * two_pi_sr
            env = min(1.0, t / 0.008) * math.exp(-17.0 * t)
            buf.append(0.55 * env * (math.sin(ph) + 0.25 * math.sin(2.0 * ph)))
        save_wav(sfx_paths["jump"], buf, sr=sr, drive=1.0)

    # 2. Двойной прыжок
    if not os.path.exists(sfx_paths["jump2"]):
        n = int(0.15 * sr)
        ph, buf = 0.0, []
        for i in range(n):
            t = i / sr
            f = 390.0 + (880.0 - 390.0) * (t / 0.15)
            ph += f * two_pi_sr
            env = min(1.0, t / 0.006) * math.exp(-16.0 * t)
            spark = 0.22 * math.sin(1174.66 * two_pi_sr * i) * math.exp(-20.0 * t)
            buf.append(0.50 * env * math.sin(ph) + spark)
        save_wav(sfx_paths["jump2"], buf, sr=sr, drive=1.0)

    # 3. Батут-подарок
    if not os.path.exists(sfx_paths["bounce"]):
        n = int(0.25 * sr)
        ph, buf = 0.0, []
        for i in range(n):
            t = i / sr
            f = 160.0 + 580.0 * (1.0 - math.exp(-12.0 * t)) + math.sin(2.0 * math.pi * 28.0 * t) * 35.0
            ph += f * two_pi_sr
            env = min(1.0, t / 0.006) * math.exp(-9.0 * t)
            buf.append(0.60 * env * (math.sin(ph) + 0.22 * math.sin(2.0 * ph)))
        save_wav(sfx_paths["bounce"], buf, sr=sr, drive=1.1)

    # 4. Сбор подарка (C6-E6-G6-C7)
    if not os.path.exists(sfx_paths["gift"]):
        n = int(0.36 * sr)
        buf = [0.0] * n
        chime = [(0.00, 1046.50), (0.055, 1318.51), (0.11, 1567.98), (0.165, 2093.00)]
        for t0, freq in chime:
            s0 = int(t0 * sr)
            for i in range(int(0.20 * sr)):
                idx = s0 + i
                if idx >= n:
                    break
                t = i / sr
                env = min(1.0, t / 0.004) * math.exp(-14.0 * t)
                buf[idx] += 0.34 * env * (math.sin(freq * two_pi_sr * i) + 0.32 * math.sin(2.0 * freq * two_pi_sr * i))
        save_wav(sfx_paths["gift"], buf, sr=sr, drive=1.0)

    # 5. Падение в лаву
    if not os.path.exists(sfx_paths["lava"]):
        n = int(0.50 * sr)
        ph, prev, buf = 0.0, 0.0, []
        for i in range(n):
            t = i / sr
            noise = rng.uniform(-1.0, 1.0)
            hiss = (noise - prev) * math.exp(-6.2 * t) * (1.0 + 0.3 * math.sin(2.0 * math.pi * 16.0 * t))
            prev = noise
            f = 48.0 + 200.0 * math.exp(-8.5 * t)
            ph += f * two_pi_sr
            plunge = math.sin(ph) * math.exp(-6.5 * t)
            buf.append(0.52 * hiss + 0.50 * math.tanh(2.2 * plunge))
        save_wav(sfx_paths["lava"], buf, sr=sr, drive=1.2)

    # 6. Удар о шипы
    if not os.path.exists(sfx_paths["spike"]):
        n = int(0.20 * sr)
        ph, buf = 0.0, []
        for i in range(n):
            t = i / sr
            f = 90.0 + 250.0 * math.exp(-20.0 * t)
            ph += f * two_pi_sr
            crunch = rng.uniform(-1.0, 1.0) * math.exp(-24.0 * t)
            buf.append(0.45 * crunch + 0.48 * math.sin(ph) * math.exp(-14.0 * t))
        save_wav(sfx_paths["spike"], buf, sr=sr, drive=1.2)

    # 7. Бросок снежка
    if not os.path.exists(sfx_paths["snow_throw"]):
        n = int(0.14 * sr)
        ph, prev, lp, buf = 0.0, 0.0, 0.0, []
        for i in range(n):
            t = i / sr
            noise = rng.uniform(-1.0, 1.0)
            hp = noise - prev
            prev = noise
            alpha = 0.25 + 0.50 * (t / 0.14)
            lp += alpha * (hp - lp)
            whoosh = lp * math.sin(math.pi * (t / 0.14)) * 0.95
            f = 240.0 + 380.0 * (t / 0.14)
            ph += f * two_pi_sr
            pop = 0.30 * math.sin(ph) * math.exp(-26.0 * t)
            buf.append(0.72 * whoosh + pop)
        save_wav(sfx_paths["snow_throw"], buf, sr=sr, drive=1.15)

    # 8. Попадание снежка
    if not os.path.exists(sfx_paths["snow_hit"]):
        n = int(0.17 * sr)
        ph, buf = 0.0, []
        for i in range(n):
            t = i / sr
            crunch = rng.uniform(-1.0, 1.0) * math.exp(-26.0 * t) * 0.68
            f = 65.0 + 175.0 * math.exp(-24.0 * t)
            ph += f * two_pi_sr
            thump = 0.62 * math.sin(ph) * math.exp(-18.0 * t)
            buf.append(crunch + thump)
        save_wav(sfx_paths["snow_hit"], buf, sr=sr, drive=1.2)

    # 9. Заморозка (ледяной хруст + хрустальный звон)
    if not os.path.exists(sfx_paths["freeze"]):
        n = int(0.32 * sr)
        prev, buf = 0.0, [0.0] * n
        freqs = [(0.00, 1760.0), (0.04, 2349.32), (0.08, 2793.83)]
        for i in range(n):
            t = i / sr
            noise = rng.uniform(-1.0, 1.0)
            ice_crisp = (noise - prev) * math.exp(-14.0 * t) * 0.48
            prev = noise
            buf[i] += ice_crisp
        for t0, freq in freqs:
            s0 = int(t0 * sr)
            for i in range(int(0.22 * sr)):
                idx = s0 + i
                if idx >= n:
                    break
                t = i / sr
                env = min(1.0, t / 0.003) * math.exp(-16.0 * t)
                buf[idx] += 0.25 * env * (math.sin(freq * two_pi_sr * i) + 0.35 * math.sin(1.5 * freq * two_pi_sr * i))
        save_wav(sfx_paths["freeze"], buf, sr=sr, drive=1.05)

    # 10. Подбор бонуса заморозки (магический аккорд E5-A5-C#6-E6)
    if not os.path.exists(sfx_paths["powerup"]):
        n = int(0.40 * sr)
        buf = [0.0] * n
        arp = [(0.00, 659.25), (0.06, 880.00), (0.12, 1108.73), (0.18, 1318.51)]
        for t0, freq in arp:
            s0 = int(t0 * sr)
            for i in range(int(0.22 * sr)):
                idx = s0 + i
                if idx >= n:
                    break
                t = i / sr
                env = min(1.0, t / 0.005) * math.exp(-11.0 * t)
                buf[idx] += 0.30 * env * (math.sin(freq * two_pi_sr * i) + 0.28 * math.sin(2.0 * freq * two_pi_sr * i))
        save_wav(sfx_paths["powerup"], buf, sr=sr, drive=1.0)


# === АУДИО-ДВИЖОК (ОДНОВРЕМЕННАЯ МУЗЫКА + SFX + ОТДЕЛЬНАЯ ГРОМКОСТЬ) ===
class AudioEngine:
    def __init__(self, root):
        self.root = root
        self.tmp = tempfile.gettempdir()
        self.track_paths = [os.path.join(self.tmp, t["file"]) for t in TRACKS]
        self.sfx_paths = {
            name: os.path.join(self.tmp, f"ny_parkour_sfx_{name}_v1.wav")
            for name in ("jump", "jump2", "bounce", "gift", "lava", "spike", "snow_throw", "snow_hit", "freeze", "powerup")
        }
        self.track_index = 0
        self.music_on = False
        self.sfx_on = True
        self.music_vol = 50
        self.sfx_vol = 90
        self.sfx_ready = False
        self.tracks_ready = [os.path.exists(p) for p in self.track_paths]
        self.loading_track = False
        self.pending_play_idx = None

        self._mci = None
        self._mci_bgm_open = False
        self._mci_bgm_ok = False
        self._sfx_aliases = {}
        self._sfx_rr = {}

        if sys.platform == "win32":
            try:
                mci = ctypes.windll.winmm.mciSendStringW
                mci.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p]
                mci.restype = ctypes.c_uint
                self._mci = mci
            except Exception:
                self._mci = None

        self._prepare_sfx_async()

    def _cmd(self, command):
        if self._mci is None:
            return -1
        try:
            return self._mci(command, None, 0, None)
        except Exception:
            return -1

    def _apply_bgm_volume(self):
        if self._mci_bgm_open:
            self._cmd(f"setaudio ny_bgm volume to {int(self.music_vol * 10)}")

    def _apply_sfx_volume(self):
        vol = int(self.sfx_vol * 10)
        for aliases in self._sfx_aliases.values():
            for alias in aliases:
                self._cmd(f"setaudio {alias} volume to {vol}")

    def _prepare_sfx_async(self):
        if self._mci is None and winsound is None:
            return

        def worker():
            try:
                if not all(os.path.exists(p) for p in self.sfx_paths.values()):
                    build_sfx_wavs(self.sfx_paths)
                self.root.after(0, self._open_sfx_aliases)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()

    def _open_sfx_aliases(self):
        if self._mci is None:
            self.sfx_ready = all(os.path.exists(p) for p in self.sfx_paths.values())
            return
        opened_any = False
        vol = int(self.sfx_vol * 10)
        for name, path in self.sfx_paths.items():
            if not os.path.exists(path):
                continue
            slots = 2 if name in ("jump", "jump2", "gift", "snow_throw", "snow_hit", "freeze") else 1
            aliases = []
            for k in range(slots):
                alias = f"ny_sfx_{name}_{k}"
                self._cmd(f"close {alias}")
                if self._cmd(f'open "{path}" type mpegvideo alias {alias}') == 0:
                    self._cmd(f"setaudio {alias} volume to {vol}")
                    aliases.append(alias)
                    opened_any = True
            if aliases:
                self._sfx_aliases[name] = aliases
                self._sfx_rr[name] = 0
        self.sfx_ready = opened_any

    def play_sfx(self, name):
        if not self.sfx_on or self.sfx_vol <= 0 or not self.sfx_ready:
            return
        aliases = self._sfx_aliases.get(name)
        if aliases:
            i = self._sfx_rr[name] % len(aliases)
            self._sfx_rr[name] = i + 1
            self._cmd(f"play {aliases[i]} from 0")
            return
        if winsound is not None and not self.music_on:
            path = self.sfx_paths.get(name)
            if path and os.path.exists(path):
                try:
                    winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                except Exception:
                    pass

    def _play_track_now(self, idx):
        path = self.track_paths[idx]
        if not os.path.exists(path):
            return False
        self.track_index = idx
        self.music_on = True

        if self._mci is not None:
            if self._mci_bgm_open:
                self._cmd("stop ny_bgm")
                self._cmd("close ny_bgm")
                self._mci_bgm_open = False
            if self._cmd(f'open "{path}" type mpegvideo alias ny_bgm') == 0:
                self._mci_bgm_open = True
                self._apply_bgm_volume()
                if self._cmd("play ny_bgm repeat") == 0:
                    self._mci_bgm_ok = True
                    return True
                self._cmd("close ny_bgm")
                self._mci_bgm_open = False

        self._mci_bgm_ok = False
        if winsound is not None:
            try:
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
                return True
            except Exception:
                pass
        self.music_on = False
        return False

    def start_track(self, idx, on_status=None):
        idx = idx % len(TRACKS)
        self.track_index = idx
        path = self.track_paths[idx]
        if os.path.exists(path):
            self.tracks_ready[idx] = True
            ok = self._play_track_now(idx)
            if on_status:
                on_status(f"♫ {TRACKS[idx]['name']}: ON ({self.music_vol}%)" if ok else "Failed to start audio")
            return

        self.pending_play_idx = idx
        if on_status:
            on_status(f"Preparing {TRACKS[idx]['name']} (~1 sec)...")
        if self.loading_track:
            return
        self.loading_track = True

        def worker():
            target = idx
            try:
                while target is not None:
                    self.pending_play_idx = None
                    tpath = self.track_paths[target]
                    if not os.path.exists(tpath):
                        if target == 0:
                            build_phonk_wav(tpath)
                        else:
                            build_jingle_phonk_wav(tpath)
                    self.tracks_ready[target] = True
                    next_t = self.pending_play_idx
                    if next_t is not None and not os.path.exists(self.track_paths[next_t]):
                        target = next_t
                    else:
                        final_idx = next_t if next_t is not None else target
                        self.root.after(0, lambda i=final_idx: self._finish_track_load(i, on_status))
                        target = None
            except Exception:
                self.root.after(0, lambda: on_status and on_status("Track generation error"))
            finally:
                self.loading_track = False

        threading.Thread(target=worker, daemon=True).start()

    def _finish_track_load(self, idx, on_status):
        ok = self._play_track_now(idx)
        if on_status:
            on_status(f"♫ {TRACKS[idx]['name']}: ON ({self.music_vol}%)" if ok else "Failed to start audio")

    def stop_music(self):
        self.music_on = False
        self.pending_play_idx = None
        if self._mci_bgm_open:
            self._cmd("stop ny_bgm")
            self._cmd("close ny_bgm")
            self._mci_bgm_open = False
        if winsound is not None and not self._mci_bgm_ok:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass

    def toggle_music(self, on_status=None):
        if self.music_on:
            self.stop_music()
            if on_status:
                on_status("Phonk: OFF")
        else:
            self.start_track(self.track_index, on_status=on_status)

    def switch_track(self, on_status=None):
        next_idx = (self.track_index + 1) % len(TRACKS)
        self.start_track(next_idx, on_status=on_status)

    def toggle_sfx(self, on_status=None):
        self.sfx_on = not self.sfx_on
        if on_status:
            on_status(f"SFX: ON ({self.sfx_vol}%)" if self.sfx_on else "SFX: OFF")
        if self.sfx_on:
            self.play_sfx("gift")

    def change_music_vol(self, delta, on_status=None):
        self.music_vol = int(clamp(self.music_vol + delta, 0, 100))
        self._apply_bgm_volume()
        if on_status:
            if self.music_on and not self._mci_bgm_ok:
                on_status(f"Phonk Volume: {self.music_vol}% (winsound: fixed)")
            elif self.music_on:
                on_status(f"Phonk Volume: {self.music_vol}%")
            else:
                on_status(f"Phonk Volume: {self.music_vol}% (N to enable)")

    def change_sfx_vol(self, delta, on_status=None):
        prev = self.sfx_vol
        self.sfx_vol = int(clamp(self.sfx_vol + delta, 0, 100))
        self._apply_sfx_volume()
        if on_status:
            if self.sfx_on:
                on_status(f"SFX Volume: {self.sfx_vol}%")
            else:
                on_status(f"SFX Volume: {self.sfx_vol}% (G to enable)")
        if self.sfx_vol != prev and self.sfx_on and self.sfx_vol > 0:
            self.play_sfx("jump")

    def close_all(self):
        self.stop_music()
        for aliases in self._sfx_aliases.values():
            for alias in aliases:
                self._cmd(f"close {alias}")
        self._sfx_aliases.clear()
