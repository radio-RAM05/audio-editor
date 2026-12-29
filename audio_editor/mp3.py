import lameenc
import numpy as np

from .audio import AudioData
from .tracks import resample_audio


def _stereo(samples: np.ndarray) -> np.ndarray:
    if samples.shape[1] == 1:
        return np.repeat(samples, 2, axis=1)
    if samples.shape[1] == 2:
        return samples
    mono = np.mean(samples, axis=1, keepdims=True)
    return np.repeat(mono, 2, axis=1)


def encode_mp3_256k(audio: AudioData) -> bytes:
    output_rate = 44100 if audio.sample_rate <= 44100 else 48000
    if audio.sample_rate != output_rate:
        audio = resample_audio(audio, output_rate)
    stereo = _stereo(np.clip(audio.samples, -1.0, 1.0))
    pcm = (stereo * 32767).astype('<i2').tobytes()
    encoder = lameenc.Encoder()
    encoder.set_bit_rate(256)
    encoder.set_in_sample_rate(output_rate)
    encoder.set_channels(2)
    return encoder.encode(pcm) + encoder.flush()
