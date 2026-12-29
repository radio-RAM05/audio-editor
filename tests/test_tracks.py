import numpy as np
import pytest

from audio_editor.audio import AudioData
from audio_editor.tracks import Track, mix_tracks


def make_track(name, samples, sample_rate=1000, muted=False):
    audio = AudioData(samples=np.asarray(samples, dtype=np.float64), sample_rate=sample_rate)
    return Track(name=name, audio=audio, original_audio=audio, muted=muted)


def test_mix_mono_tracks_sums_samples():
    first = make_track("first", [0.1, 0.2])
    second = make_track("second", [0.3, 0.4])

    mixed = mix_tracks([first, second])

    assert mixed.channels == 1
    assert np.allclose(mixed.samples[:, 0], [0.4, 0.6])


def test_mix_mono_and_stereo_tracks_produces_stereo():
    mono = make_track("mono", [0.1, 0.2])
    stereo = make_track("stereo", [[0.2, 0.4], [0.4, 0.8]])

    mixed = mix_tracks([mono, stereo])

    assert mixed.channels == 2
    assert np.allclose(mixed.samples, [[0.3, 0.5], [0.6, 1.0]])


def test_muted_tracks_are_ignored():
    active = make_track("active", [0.1])
    muted = make_track("muted", [0.9], muted=True)

    mixed = mix_tracks([active, muted])

    assert np.allclose(mixed.samples[:, 0], [0.1])
    with pytest.raises(ValueError, match="Aucune piste active"):
        mix_tracks([muted])


def test_mix_pads_shorter_tracks_with_silence():
    longer = make_track("longer", [0.1, 0.2])
    shorter = make_track("shorter", [0.3])

    mixed = mix_tracks([longer, shorter])

    assert mixed.samples.shape == (2, 1)
    assert np.allclose(mixed.samples[:, 0], [0.4, 0.2])


def test_mix_resamples_tracks_to_a_common_rate():
    first = make_track("first", np.full((44100, 1), 0.1), sample_rate=44100)
    second = make_track("second", np.full((22050, 1), 0.2), sample_rate=22050)

    mixed = mix_tracks([first, second])

    assert mixed.sample_rate == 44100
    assert mixed.samples.shape == (44100, 1)
    assert abs(float(np.mean(mixed.samples)) - 0.3) < 0.01
