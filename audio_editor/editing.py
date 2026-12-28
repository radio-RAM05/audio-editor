import numpy as np

from .audio import AudioData
from .tracks import resample_audio


def _validate_range(audio: AudioData, start_frame: int, end_frame: int) -> None:
    if start_frame < 0 or end_frame > audio.samples.shape[0] or start_frame >= end_frame:
        raise ValueError("La sélection doit être positive et contenue dans la piste.")


def extract_range(audio: AudioData, start_frame: int, end_frame: int) -> AudioData:
    _validate_range(audio, start_frame, end_frame)
    return AudioData(samples=audio.samples[start_frame:end_frame].copy(), sample_rate=audio.sample_rate)


def remove_range(audio: AudioData, start_frame: int, end_frame: int) -> AudioData:
    _validate_range(audio, start_frame, end_frame)
    samples = np.concatenate((audio.samples[:start_frame], audio.samples[end_frame:]), axis=0)
    return AudioData(samples=samples, sample_rate=audio.sample_rate)


def insert_audio(audio: AudioData, segment: AudioData, position_frame: int) -> AudioData:
    if position_frame < 0 or position_frame > audio.samples.shape[0]:
        raise ValueError("La position de collage doit être contenue dans la piste.")
    if segment.sample_rate != audio.sample_rate:
        segment = resample_audio(segment, audio.sample_rate)
    samples = np.concatenate(
        (audio.samples[:position_frame], segment.samples, audio.samples[position_frame:]),
        axis=0,
    )
    return AudioData(samples=samples, sample_rate=audio.sample_rate)
