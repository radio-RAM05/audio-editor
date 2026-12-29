from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf


SUPPORTED_EXPORT_FORMATS = {
    ".wav": "WAV",
    ".flac": "FLAC",
    ".ogg": "OGG",
    ".mp3": "MP3",
}


@dataclass(frozen=True)
class AudioData:
    samples: np.ndarray
    sample_rate: int

    def __post_init__(self) -> None:
        samples = np.asarray(self.samples, dtype=np.float64)
        if samples.ndim == 1:
            samples = samples.reshape(-1, 1)
        if samples.ndim != 2:
            raise ValueError("Les échantillons audio doivent être un tableau 1D ou 2D.")
        sample_rate = int(self.sample_rate)
        if sample_rate <= 0:
            raise ValueError("La fréquence d’échantillonnage doit être positive.")
        if not np.all(np.isfinite(samples)):
            raise ValueError("Les échantillons audio doivent être finis.")
        object.__setattr__(self, "samples", samples)
        object.__setattr__(self, "sample_rate", sample_rate)

    @property
    def duration(self) -> float:
        return self.samples.shape[0] / self.sample_rate

    @property
    def channels(self) -> int:
        return self.samples.shape[1]


def sample_levels(samples: np.ndarray) -> tuple[float, float]:
    array = np.asarray(samples, dtype=np.float64)
    if array.size == 0:
        return 0.0, 0.0
    if array.ndim == 1:
        array = array.reshape(-1, 1)
    if array.ndim != 2:
        raise ValueError("Les échantillons audio doivent être un tableau 1D ou 2D.")
    rms = np.sqrt(np.mean(np.square(array), axis=0))
    left = float(rms[0])
    right = float(rms[1] if rms.shape[0] > 1 else rms[0])
    return left, right


def levels_at(audio: AudioData | None, position: float, window: int = 2048) -> tuple[float, float]:
    if audio is None:
        return 0.0, 0.0
    frame_count = audio.samples.shape[0]
    if frame_count == 0:
        return 0.0, 0.0
    frame = int(max(0.0, position) * audio.sample_rate)
    if frame >= frame_count:
        return 0.0, 0.0
    start = max(0, frame - window // 2)
    end = min(frame_count, start + window)
    if end <= start:
        return 0.0, 0.0
    return sample_levels(audio.samples[start:end])


def load_audio(path: str | Path) -> AudioData:
    samples, sample_rate = sf.read(str(path), dtype="float64", always_2d=True)
    return AudioData(samples=samples, sample_rate=sample_rate)


def save_audio(path: str | Path, audio: AudioData) -> None:
    path = Path(path)
    format_name = SUPPORTED_EXPORT_FORMATS.get(path.suffix.lower())
    if format_name is None:
        raise ValueError(f"Format d’export non pris en charge : {path.suffix or 'sans extension'}.")
    samples = np.clip(audio.samples, -1.0, 1.0)
    if format_name == "WAV":
        sf.write(str(path), samples, audio.sample_rate, format="WAV", subtype="PCM_24")
    elif format_name == "FLAC":
        sf.write(str(path), samples, audio.sample_rate, format="FLAC", subtype="PCM_24")
    elif format_name == "MP3":
        try:
            from .mp3 import encode_mp3_256k
        except ImportError as error:
            raise RuntimeError(
                "L’encodeur MP3 lameenc n’est pas installé. Installez-le avec : pip install lameenc"
            ) from error
        path.write_bytes(encode_mp3_256k(audio))
    else:
        sf.write(str(path), samples, audio.sample_rate, format="OGG", subtype="VORBIS")
