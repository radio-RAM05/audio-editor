import numpy as np
import pytest

from audio_editor.audio import AudioData
from audio_editor.voice_matching import match_voice_to_reference


def rms(samples):
    return float(np.sqrt(np.mean(samples**2)))


def test_match_voice_moves_level_toward_reference():
    sample_rate = 22050
    time = np.arange(sample_rate) / sample_rate
    reference = AudioData(0.1 * np.sin(2 * np.pi * 440 * time), sample_rate)
    rng = np.random.default_rng(5)
    target = AudioData(0.02 * np.sin(2 * np.pi * 220 * time) + 0.01 * rng.standard_normal(time.shape), sample_rate)

    result = match_voice_to_reference(target, reference)

    assert result.samples.shape == target.samples.shape
    assert result.sample_rate == target.sample_rate
    assert np.all(np.isfinite(result.samples))
    assert np.max(np.abs(result.samples)) <= 0.95
    assert abs(rms(result.samples[:, 0]) - rms(reference.samples[:, 0])) < abs(
        rms(target.samples[:, 0]) - rms(reference.samples[:, 0])
    )


def test_match_voice_resamples_reference_and_rejects_silence():
    target = AudioData(np.full((22050, 1), 0.05), sample_rate=22050)
    reference = AudioData(np.full((44100, 1), 0.1), sample_rate=44100)

    result = match_voice_to_reference(target, reference)

    assert result.sample_rate == target.sample_rate
    assert result.samples.shape == target.samples.shape
    with pytest.raises(ValueError, match="référence est silencieuse"):
        match_voice_to_reference(target, AudioData(np.zeros((100, 1)), sample_rate=22050))
