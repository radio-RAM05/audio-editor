import numpy as np

from .audio import AudioData


def _mono(samples: np.ndarray) -> np.ndarray:
    return np.mean(samples, axis=1)


def _rms(samples: np.ndarray) -> float:
    if samples.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(samples**2)))


def crest_factor_db(audio: AudioData) -> float:
    mono = _mono(audio.samples)
    if mono.size == 0:
        return 0.0
    rms = _rms(mono)
    peak = float(np.max(np.abs(mono)))
    if rms <= 1e-12 or peak <= 1e-12:
        return 0.0
    return 20 * np.log10(peak / rms)


def _sample_gain_db(
    samples: np.ndarray,
    sample_rate: int,
    threshold_dbfs: float,
    ratio: float,
    attack_ms: float,
    release_ms: float,
    makeup_gain_db: float = 0.0,
) -> np.ndarray:
    if ratio < 1:
        raise ValueError("Le ratio de compression doit être supérieur ou égal à 1.")
    if attack_ms < 0 or release_ms < 0:
        raise ValueError("Les temps d’attaque et de release doivent être positifs.")
    if samples.shape[0] == 0:
        return np.zeros(0, dtype=np.float64)
    mono = _mono(samples)
    frame_size = max(1, int(sample_rate * 0.01))
    frame_count = int(np.ceil(samples.shape[0] / frame_size))
    frame_rms = np.zeros(frame_count, dtype=np.float64)
    for index in range(frame_count):
        start = index * frame_size
        end = min(start + frame_size, samples.shape[0])
        frame_rms[index] = _rms(mono[start:end])
    detector_db = 20 * np.log10(frame_rms + 1e-12)
    frame_duration = frame_size / sample_rate
    attack_coefficient = np.exp(-frame_duration / (attack_ms / 1000)) if attack_ms > 0 else 0.0
    release_coefficient = np.exp(-frame_duration / (release_ms / 1000)) if release_ms > 0 else 0.0
    envelope_db = np.zeros(frame_count, dtype=np.float64)
    envelope_db[0] = detector_db[0]
    for index in range(1, frame_count):
        coefficient = attack_coefficient if detector_db[index] > envelope_db[index - 1] else release_coefficient
        envelope_db[index] = coefficient * envelope_db[index - 1] + (1 - coefficient) * detector_db[index]
    over_threshold = envelope_db - threshold_dbfs
    gain_db = np.where(over_threshold > 0, -over_threshold * (1 - 1 / ratio), 0.0)
    gain_db += makeup_gain_db
    frame_centers = (np.arange(frame_count) + 0.5) * frame_size
    sample_positions = np.arange(samples.shape[0])
    return np.interp(
        sample_positions,
        frame_centers,
        gain_db,
        left=gain_db[0],
        right=gain_db[-1],
    )


def compress_audio(
    audio: AudioData,
    threshold_dbfs: float = -18.0,
    ratio: float = 4.0,
    attack_ms: float = 10.0,
    release_ms: float = 100.0,
    makeup_gain_db: float = 0.0,
) -> AudioData:
    samples = audio.samples
    sample_gain_db = _sample_gain_db(
        samples,
        audio.sample_rate,
        threshold_dbfs,
        ratio,
        attack_ms,
        release_ms,
        makeup_gain_db,
    )
    if samples.shape[0] == 0:
        return AudioData(samples=samples.copy(), sample_rate=audio.sample_rate)
    gained = samples * (10 ** (sample_gain_db / 20))[:, None]
    return AudioData(samples=gained, sample_rate=audio.sample_rate)


class CompressionGainMeter:
    def __init__(
        self,
        audio: AudioData,
        threshold_dbfs: float,
        ratio: float,
        attack_ms: float,
        release_ms: float,
    ) -> None:
        self.sample_rate = audio.sample_rate
        self.sample_gain_db = _sample_gain_db(
            audio.samples,
            audio.sample_rate,
            threshold_dbfs,
            ratio,
            attack_ms,
            release_ms,
        )

    def at(self, position: float, window: float = 0.05) -> tuple[float, float]:
        if self.sample_gain_db.size == 0:
            return 0.0, 0.0
        frame = int(max(0.0, position) * self.sample_rate)
        if frame >= self.sample_gain_db.size:
            return 0.0, 0.0
        window_frames = max(1, int(window * self.sample_rate))
        start = max(0, frame - window_frames // 2)
        end = min(self.sample_gain_db.size, start + window_frames)
        reduction = max(0.0, float(np.max(-self.sample_gain_db[start:end])))
        return reduction, reduction


def compression_gain_reduction_at(
    audio: AudioData,
    position: float,
    threshold_dbfs: float,
    ratio: float,
    attack_ms: float,
    release_ms: float,
    window: float = 0.05,
) -> tuple[float, float]:
    meter = CompressionGainMeter(audio, threshold_dbfs, ratio, attack_ms, release_ms)
    return meter.at(position, window)


def match_compression(target: AudioData, reference: AudioData) -> AudioData:
    reference_mono = _mono(reference.samples)
    reference_rms = _rms(reference_mono)
    reference_peak = float(np.max(np.abs(reference.samples))) if reference.samples.size else 0.0
    if reference_rms <= 1e-6 or reference_peak <= 1e-6:
        raise ValueError("La voix de référence est silencieuse.")
    matched = target.samples.copy()
    for _ in range(4):
        current_rms = _rms(_mono(matched))
        if current_rms <= 1e-6:
            break
        matched = matched * (reference_rms / current_rms)
        peak = float(np.max(np.abs(matched))) if matched.size else 0.0
        if peak > reference_peak:
            matched = np.clip(matched, -reference_peak, reference_peak)
    return AudioData(samples=matched, sample_rate=target.sample_rate)


def bus_compress(
    audio: AudioData,
    threshold_dbfs: float,
    ratio: float,
    attack_ms: float,
    release_ms: float,
) -> AudioData:
    compressed = compress_audio(
        audio,
        threshold_dbfs=threshold_dbfs,
        ratio=ratio,
        attack_ms=attack_ms,
        release_ms=release_ms,
    )
    before_rms = _rms(_mono(audio.samples))
    after_rms = _rms(_mono(compressed.samples))
    samples = compressed.samples
    if after_rms > 1e-6:
        samples = samples * (before_rms / after_rms)
    peak = float(np.max(np.abs(samples))) if samples.size else 0.0
    if peak > 0.95:
        samples = samples * (0.95 / peak)
    return AudioData(samples=samples, sample_rate=audio.sample_rate)
