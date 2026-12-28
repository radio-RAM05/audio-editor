from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf


@dataclass(frozen=True)
class AudioData:
    samples: np.ndarray
    sample_rate: int

    @property
    def duration(self) -> float:
        return self.samples.shape[0] / self.sample_rate

    @property
    def channels(self) -> int:
        return self.samples.shape[1]


def load_audio(path: str | Path) -> AudioData:
    samples, sample_rate = sf.read(str(path), dtype="float64", always_2d=True)
    return AudioData(samples=samples, sample_rate=int(sample_rate))


def save_audio(path: str | Path, audio: AudioData) -> None:
    sf.write(str(path), audio.samples, audio.sample_rate)
