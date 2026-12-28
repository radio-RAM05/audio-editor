import numpy as np

from audio_editor.audio import AudioData
from audio_editor.compression import bus_compress, compress_audio, crest_factor_db, match_compression


def make_dynamic_audio():
    samples = np.full((2000, 1), 0.05)
    samples[::100] = 1.0
    return AudioData(samples=samples, sample_rate=2000)


def rms(samples):
    return float(np.sqrt(np.mean(samples**2)))


def test_compress_audio_reduces_peak():
    audio = make_dynamic_audio()

    compressed = compress_audio(audio, threshold_dbfs=-20, ratio=4)

    assert np.max(np.abs(compressed.samples)) < np.max(np.abs(audio.samples))


def test_match_compression_moves_target_toward_reference():
    target = make_dynamic_audio()
    reference = AudioData(np.full((2000, 1), 0.2), sample_rate=2000)

    matched = match_compression(target, reference)

    assert abs(crest_factor_db(matched) - crest_factor_db(reference)) < abs(
        crest_factor_db(target) - crest_factor_db(reference)
    )


def test_bus_compress_preserves_level_and_limits_peak():
    audio = make_dynamic_audio()

    compressed = bus_compress(audio, threshold_dbfs=-20, ratio=4, attack_ms=10, release_ms=100)

    assert abs(rms(compressed.samples[:, 0]) - rms(audio.samples[:, 0])) < 0.01
    assert np.max(np.abs(compressed.samples)) <= 0.95
