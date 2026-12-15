"""
ses_motoru.py - Sistem sesini dinleyip frekans bantlarini cikaran katman.

Bilgisayardan cikan ses (muzik, oyun...) WASAPI loopback ile yakalanir;
FFT ile 14 ekolayzer bandina ve bas/mid/tiz seviyelerine ayrilir.
Bas vurusu (beat) algilandiginda bir sayaç artar, Motor onu okur.

Gerekenler:  pip install numpy SoundCard
Yoksa hata mesaji self.hata alanina yazilir, uygulama diger efektlerle
calismaya devam eder.
"""

import ctypes
import math
import threading
import time

try:
    import numpy as np
    import soundcard as sc
    SES_HAZIR = True
except Exception:
    np = None
    sc = None
    SES_HAZIR = False

ORNEK_HIZI = 48000
BLOK = 2048
BANT_SAYISI = 14
BANT_KENARLARI = None  # numpy ile hesaplanir


class SesMotoru:
    def __init__(self):
        self.calisiyor = False
        self.hata = None
        self._stop = threading.Event()
        self.thread = None
        self._mikrofon = None
        self._kilit = threading.Lock()
        self._bantlar = [0.0] * BANT_SAYISI   # gosterim seviyeleri 0..1
        self._bas = 0.0
        self._mid = 0.0
        self._tiz = 0.0
        self._vuruş = 0
        self._son_vurus_zamani = 0.0

    # ---------------- baslat / durdur ----------------
    def baslat(self):
        if self.calisiyor:
            return True
        if not SES_HAZIR:
            self.hata = "numpy/soundcard kurulu degil (pip install numpy SoundCard)"
            return False
        self.hata = None
        self._stop.clear()
        self.thread = threading.Thread(target=self._dongu, daemon=True)
        self.thread.start()
        self.calisiyor = True
        return True

    def durdur(self):
        self._stop.set()
        if self.thread is not None:
            self.thread.join(timeout=2)
            self.thread = None
        self.calisiyor = False

    # ---------------- Motor'un okudugu degerler ----------------
    def bantlar(self):
        """(14'luk ekolayzer seviyeleri, bas, mid, tiz) - hepsi 0..1"""
        with self._kilit:
            return list(self._bantlar), self._bas, self._mid, self._tiz

    def vuruş_sayisi(self):
        """Birkacik bas vurusundan beri algilanan bas vurusu sayisini verip sifirlar."""
        with self._kilit:
            n = self._vuruş
            self._vuruş = 0
            return n

    # ---------------- arka plan dinleme ----------------
    def _dongu(self):
        global BANT_KENARLARI
        # WASAPI/COM bu threadde baslatilmali, mikrofon da burada olusturulmali
        try:
            ctypes.windll.ole32.CoInitialize(None)
        except Exception:
            pass
        try:
            hoparlor = sc.default_speaker()
            self._mikrofon = sc.get_microphone(hoparlor.name, include_loopback=True)
            kenarlar = np.logspace(math.log10(30), math.log10(16000), BANT_SAYISI + 1)
            frekanslar = np.fft.rfftfreq(BLOK, 1.0 / ORNEK_HIZI)
            pencere = np.hanning(BLOK)
            bant_maskeleri = []
            for i in range(BANT_SAYISI):
                bant_maskeleri.append((frekanslar >= kenarlar[i]) & (frekanslar < kenarlar[i + 1]))
            bas_maske = (frekanslar >= 20) & (frekanslar < 180)
            tepeler = np.full(BANT_SAYISI, 1e-6)
            bas_tepe = 1e-6
            bas_ort = None
            tampon = np.empty((0, 2), dtype=np.float32)
            with self._mikrofon.recorder(samplerate=ORNEK_HIZI) as rec:
                while not self._stop.is_set():
                    parca = rec.record(512)
                    if parca is None or len(parca) == 0:
                        continue
                    tampon = np.concatenate([tampon, parca])[-8192:]
                    if len(tampon) < BLOK:
                        continue
                    mono = tampon[-BLOK:].astype(np.float64).mean(axis=1)
                    rms = float(np.sqrt(np.mean(mono ** 2))) if len(mono) else 0.0
                    spektrum = np.abs(np.fft.rfft(mono * pencere))
                    ham_bantlar = []
                    for maske in bant_maskeleri:
                        ham_bantlar.append(float(spektrum[maske].mean()) if maske.any() else 0.0)
                    bas_ham = float(spektrum[bas_maske].mean()) if bas_maske.any() else 0.0

                    simdi = time.time()
                    with self._kilit:
                        sessiz = rms < 0.008  # sessizlikte gurultuyu sinyal sanma
                        for i, ham in enumerate(ham_bantlar):
                            # Mutlak olcek: kucuk sizintilar/gurultu buyutulmez
                            if sessiz:
                                hedef = 0.0
                            else:
                                hedef = min(1.0, (1.0 - math.exp(-ham / 14.0)) * 1.35)
                            hiz = 0.65 if hedef > self._bantlar[i] else 0.25
                            self._bantlar[i] += (hedef - self._bantlar[i]) * hiz
                        # bas / mid / tiz (seviyelerin bant ortalamalari)
                        self._bas = sum(self._bantlar[0:4]) / 4.0
                        self._mid = sum(self._bantlar[4:10]) / 6.0
                        self._tiz = sum(self._bantlar[10:14]) / 4.0
                        # Bas vurusu algilama: bas enerjisi ortalamasini asan sicrama
                        if rms > 0.008:
                            if bas_ort is not None and bas_ham > bas_ort * 1.5 and bas_ham > 0.02 \
                                    and simdi - self._son_vurus_zamani > 0.14:
                                self._vuruş += 1
                                self._son_vurus_zamani = simdi
                            if bas_ort is None:
                                bas_ort = bas_ham
                            else:
                                bas_ort += (bas_ham - bas_ort) * 0.03
        except Exception as e:
            self.hata = str(e)
        finally:
            self.calisiyor = False
            try:
                ctypes.windll.ole32.CoUninitialize()
            except Exception:
                pass
