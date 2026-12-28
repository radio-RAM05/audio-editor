import numpy as np
from scipy import signal

from audio_editor.audio import AudioData
from audio_editor.processing import automatic_equalization, normalize, reduce_noise


def signal_to_noise_ratio(clean: np.ndarray, estimate: np.ndarray) -> float:
    noise = estimate - clean
    return 10 * np.log10(np.sum(clean**2) / np.sum(noise**2))


def spectral_slope(samples: np.ndarray, sample_rate: int) -> float:
    frequencies, psd = signal.welch(samples, fs=sample_rate, nperseg=4096)
    valid = (frequencies >= 40) & (frequencies <= 8000) & (psd > 0)
    return np.polyfit(np.log2(frequencies[valid]), np.log2(psd[valid]), 1)[0]


def test_normalize_reaches_target_peak():
    audio = AudioData(samples=np.array([[0.5], [-0.25], [0.1]]), sample_rate=44100)

    result = normalize(audio, target_dbfs=-3.0)

    assert np.isclose(np.max(np.abs(result.samples)), 10 ** (-3.0 / 20))


def test_normalize_leaves_silence_unchanged():
    audio = AudioData(samples=np.zeros((100, 1)), sample_rate=44100)

    result = normalize(audio)

    assert np.array_equal(result.samples, audio.samples)


def test_noise_reduction_improves_signal_to_noise_ratio():
    sample_rate = 22050
    time = np.arange(sample_rate * 2) / sample_rate
    clean = 0.2 * np.sin(2 * np.pi * 440 * time)
    rng = np.random.default_rng(7)
    noisy = clean + 0.08 * rng.standard_normal(clean.shape)
    audio = AudioData(samples=noisy, sample_rate=sample_rate)

    result = reduce_noise(audio)

    before = signal_to_noise_ratio(clean, noisy)
    after = signal_to_noise_ratio(clean, result.samples[:, 0])
    assert after > before + 3
    assert result.samples.shape == audio.samples.shape


def test_automatic_equalization_moves_spectrum_toward_pink_noise():
    sample_rate = 22050
    rng = np.random.default_rng(11)
    samples = 0.1 * rng.standard_normal(sample_rate * 3)
    audio = AudioData(samples=samples, sample_rate=sample_rate)

    result = automatic_equalization(audio)

    before = spectral_slope(samples, sample_rate)
    after = spectral_slope(result.samples[:, 0], sample_rate)
    assert abs(after + 1.0) < abs(before + 1.0)
    assert result.samples.shape == audio.samples.shape
    assert np.all(np.isfinite(result.samples))
