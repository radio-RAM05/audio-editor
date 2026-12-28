import numpy as np
from scipy import ndimage, signal

from .audio import AudioData


def _copy(audio: AudioData) -> AudioData:
    return AudioData(samples=audio.samples.copy(), sample_rate=audio.sample_rate)


def _fit_length(samples: np.ndarray, length: int) -> np.ndarray:
    if samples.shape[0] >= length:
        return samples[:length]
    return np.pad(samples, (0, length - samples.shape[0]))


def normalize(audio: AudioData, target_dbfs: float = -1.0) -> AudioData:
    if target_dbfs > 0:
        raise ValueError("La cible de normalisation ne peut pas dépasser 0 dBFS.")
    if audio.samples.size == 0:
        return _copy(audio)
    peak = float(np.max(np.abs(audio.samples)))
    if peak <= np.finfo(np.float64).eps:
        return _copy(audio)
    gain = 10 ** (target_dbfs / 20) / peak
    return AudioData(samples=audio.samples * gain, sample_rate=audio.sample_rate)


def reduce_noise(audio: AudioData, strength: float = 1.0) -> AudioData:
    if not 0.0 <= strength <= 2.0:
        raise ValueError("L’intensité de réduction de bruit doit être comprise entre 0 et 2.")
    frame_count = audio.samples.shape[0]
    if strength == 0.0 or frame_count < 256:
        return _copy(audio)
    nperseg = min(1024, frame_count)
    noverlap = nperseg // 2
    cleaned_channels = []
    for channel_index in range(audio.channels):
        samples = audio.samples[:, channel_index]
        _, _, stft_values = signal.stft(
            samples,
            fs=audio.sample_rate,
            window="hann",
            nperseg=nperseg,
            noverlap=noverlap,
            boundary="zeros",
            padded=True,
        )
        magnitudes = np.abs(stft_values)
        energies = np.sum(magnitudes**2, axis=0)
        noise_count = max(1, int(np.ceil(energies.size * 0.2)))
        noise_indices = np.argsort(energies)[:noise_count]
        noise_profile = np.mean(magnitudes[:, noise_indices], axis=1, keepdims=True)
        average_magnitude = np.mean(magnitudes, axis=1)
        local_median = ndimage.median_filter(average_magnitude, size=9)
        peak_mask = average_magnitude > 2.5 * (local_median + 1e-12)
        peak_mask = ndimage.binary_dilation(peak_mask, iterations=2)
        cleaned_magnitudes = np.maximum(
            magnitudes - strength * noise_profile,
            0.08 * magnitudes,
        )
        cleaned_magnitudes = np.where(peak_mask[:, None], magnitudes, cleaned_magnitudes)
        cleaned_stft = cleaned_magnitudes * np.exp(1j * np.angle(stft_values))
        _, reconstructed = signal.istft(
            cleaned_stft,
            fs=audio.sample_rate,
            window="hann",
            nperseg=nperseg,
            noverlap=noverlap,
            boundary=True,
        )
        cleaned_channels.append(_fit_length(reconstructed, frame_count))
    return AudioData(samples=np.column_stack(cleaned_channels), sample_rate=audio.sample_rate)


def automatic_equalization(audio: AudioData) -> AudioData:
    frame_count = audio.samples.shape[0]
    if frame_count < 512:
        return _copy(audio)
    mono = np.mean(audio.samples, axis=1)
    frequencies, psd = signal.welch(
        mono,
        fs=audio.sample_rate,
        nperseg=min(4096, frame_count),
    )
    nyquist = audio.sample_rate / 2
    valid = (
        (frequencies >= 40)
        & (frequencies <= min(8000, nyquist * 0.9))
        & (psd > 0)
    )
    if np.count_nonzero(valid) < 4:
        return _copy(audio)
    measured_slope = np.polyfit(
        np.log2(frequencies[valid]),
        np.log2(psd[valid]),
        1,
    )[0]
    if not np.isfinite(measured_slope):
        return _copy(audio)
    correction_slope = float(np.clip(-1.0 - measured_slope, -2.0, 2.0))
    db_per_octave = 3.010299956639812 * correction_slope
    positive_frequencies = np.array(
        [20, 40, 80, 160, 320, 640, 1280, 2560, 5120, 10240, 20480],
        dtype=np.float64,
    )
    positive_frequencies = positive_frequencies[positive_frequencies < nyquist]
    frequency_points = np.concatenate(([0.0], positive_frequencies, [nyquist]))
    safe_frequencies = np.maximum(frequency_points, 20.0)
    gain_db = db_per_octave * np.log2(safe_frequencies / 1000.0)
    gain_db = np.clip(gain_db, -12.0, 12.0)
    gains = 10 ** (gain_db / 20)
    gains[0] = 0.0
    taps = signal.firwin2(255, frequency_points, gains, fs=audio.sample_rate)
    filtered = np.column_stack(
        [
            signal.fftconvolve(audio.samples[:, channel_index], taps, mode="same")
            for channel_index in range(audio.channels)
        ]
    )
    return AudioData(samples=filtered, sample_rate=audio.sample_rate)
