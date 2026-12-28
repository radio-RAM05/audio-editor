import numpy as np
import pytest

from audio_editor.audio import AudioData, load_audio, save_audio


def make_audio() -> AudioData:
    time = np.arange(2205) / 22050
    left = 0.25 * np.sin(2 * np.pi * 440 * time)
    right = 0.2 * np.cos(2 * np.pi * 660 * time)
    return AudioData(samples=np.column_stack([left, right]), sample_rate=22050)


@pytest.mark.parametrize("extension", [".wav", ".flac", ".ogg"])
def test_export_and_reload(tmp_path, extension):
    audio = make_audio()
    path = tmp_path / f"audio{extension}"

    save_audio(path, audio)
    loaded = load_audio(path)

    assert loaded.sample_rate == audio.sample_rate
    assert loaded.samples.shape == audio.samples.shape
    assert np.all(np.isfinite(loaded.samples))
    if extension != ".ogg":
        assert np.allclose(loaded.samples, audio.samples, atol=1e-3)


def test_export_rejects_unknown_format(tmp_path):
    with pytest.raises(ValueError, match="non pris en charge"):
        save_audio(tmp_path / "audio.mp3", make_audio())
