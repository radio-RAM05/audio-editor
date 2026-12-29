from dataclasses import dataclass
from math import gcd
from pathlib import Path

import numpy as np
from scipy import signal

from .audio import AudioData


@dataclass
class Track:
    name: str
    audio: AudioData
    original_audio: AudioData
    muted: bool = False

    @property
    def channel_label(self) -> str:
        if self.audio.channels == 1:
            return "Mono"
        if self.audio.channels == 2:
            return "Stéréo"
        return f"{self.audio.channels} canaux"


def create_track(path: str | Path, audio: AudioData) -> Track:
    return Track(name=Path(path).stem, audio=audio, original_audio=audio)


def resample_audio(audio: AudioData, sample_rate: int) -> AudioData:
    if audio.sample_rate == sample_rate:
        return audio
    divisor = gcd(audio.sample_rate, sample_rate)
    resampled = signal.resample_poly(
        audio.samples,
        sample_rate // divisor,
        audio.sample_rate // divisor,
        axis=0,
    )
    return AudioData(samples=resampled, sample_rate=sample_rate)


def mix_tracks(tracks: list[Track], sample_rate: int | None = None) -> AudioData:
    active_tracks = [track for track in tracks if not track.muted]
    if not active_tracks:
        raise ValueError("Aucune piste active à exporter.")
    if sample_rate is None:
        sample_rate = active_tracks[0].audio.sample_rate
    audios = [resample_audio(track.audio, sample_rate) for track in active_tracks]
    target_channels = 1 if all(audio.channels == 1 for audio in audios) else 2
    frame_count = max(audio.samples.shape[0] for audio in audios)
    mixed = np.zeros((frame_count, target_channels), dtype=np.float64)
    for audio in audios:
        samples = audio.samples
        track_frames = samples.shape[0]
        if target_channels == 1:
            if samples.shape[1] == 1:
                mono = samples[:, 0]
            else:
                mono = np.mean(samples, axis=1)
            mixed[:track_frames, 0] += mono
            continue
        if samples.shape[1] == 1:
            stereo = np.repeat(samples, 2, axis=1)
        elif samples.shape[1] == 2:
            stereo = samples
        else:
            mono = np.mean(samples, axis=1).reshape(-1, 1)
            stereo = np.repeat(mono, 2, axis=1)
        mixed[:track_frames, :] += stereo
    return AudioData(samples=mixed, sample_rate=sample_rate)
