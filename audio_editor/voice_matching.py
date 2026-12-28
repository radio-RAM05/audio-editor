import numpy as np
from scipy import ndimage, signal

from .audio import AudioData
from .compression import match_compression
from .processing import reduce_noise
from .tracks import resample_audio


def _mono(audio: AudioData) -> np.ndarray:
    return np.mean(audio.samples, axis=1)


def _fit_length(samples: np.ndarray, length: int) -> np.ndarray:
    if samples.shape[0] >= length:
        return samples[:length]
    return np.pad(samples, (0, length - samples.shape[0]))


def _rms(samples: np.ndarray) -> float:
    if samples.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(samples**2)))


def match_voice_to_reference(target: AudioData, reference: AudioData) -> AudioData:
    reference = resample_audio(reference, target.sample_rate)
    reference_rms = _rms(_mono(reference))
    target_rms = _rms(_mono(target))
    if reference_rms < 1e-6:
        raise ValueError("La voix de référence est silencieuse.")
    if target_rms < 1e-6:
        raise ValueError("La voix à matcher est silencieuse.")

    denoised = reduce_noise(target)
    frame_count = denoised.samples.shape[0]
    reference_frames = reference.samples.shape[0]
    if frame_count < 256 or reference_frames < 256:
        matched = denoised.samples.copy()
    else:
        nperseg = min(2048, frame_count, reference_frames)
        noverlap = nperseg // 2
        _, _, reference_stft = signal.stft(
            _mono(reference),
            fs=target.sample_rate,
            window="hann",
            nperseg=nperseg,
            noverlap=noverlap,
            boundary="zeros",
            padded=True,
        )
        reference_profile = np.mean(np.abs(reference_stft), axis=1)
        target_stfts = []
        for channel_index in range(denoised.channels):
            _, _, stft_values = signal.stft(
                denoised.samples[:, channel_index],
                fs=target.sample_rate,
                window="hann",
                nperseg=nperseg,
                noverlap=noverlap,
                boundary="zeros",
                padded=True,
            )
            target_stfts.append(stft_values)
        target_profile = np.mean(
            [np.mean(np.abs(stft_values), axis=1) for stft_values in target_stfts],
            axis=0,
        )
        epsilon = 1e-12
        reference_db = ndimage.gaussian_filter1d(20 * np.log10(reference_profile + epsilon), sigma=8)
        target_db = ndimage.gaussian_filter1d(20 * np.log10(target_profile + epsilon), sigma=8)
        correction_db = ndimage.gaussian_filter1d(reference_db - target_db, sigma=4)
        correction_db = np.clip(correction_db, -12.0, 12.0)
        gain = (10 ** (correction_db / 20))[:, None]
        matched_channels = []
        for stft_values in target_stfts:
            _, reconstructed = signal.istft(
                stft_values * gain,
                fs=target.sample_rate,
                window="hann",
                nperseg=nperseg,
                noverlap=noverlap,
                boundary=True,
            )
            matched_channels.append(_fit_length(reconstructed, frame_count))
        matched = np.column_stack(matched_channels)

    matched_audio = match_compression(
        AudioData(samples=matched, sample_rate=target.sample_rate),
        reference,
    )
    peak = float(np.max(np.abs(matched_audio.samples))) if matched_audio.samples.size else 0.0
    if peak > 0.95:
        matched_audio = AudioData(
            samples=matched_audio.samples * (0.95 / peak),
            sample_rate=matched_audio.sample_rate,
        )
    return matched_audio
