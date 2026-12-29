import numpy as np
import pytest

from audio_editor.audio import AudioData, levels_at, load_audio, sample_levels, save_audio


def make_audio() -> AudioData:
    time = np.arange(2205) / 22050
    left = 0.25 * np.sin(2 * np.pi * 440 * time)
    right = 0.2 * np.cos(2 * np.pi * 660 * time)
    return AudioData(samples=np.column_stack([left, right]), sample_rate=22050)


@pytest.mark.parametrize("extension", [".wav", ".flac", ".ogg", ".mp3"])
def test_export_and_reload(tmp_path, extension):
    audio = make_audio()
    path = tmp_path / f"audio{extension}"

    save_audio(path, audio)
    loaded = load_audio(path)

    if extension == ".mp3":
        assert loaded.sample_rate in (44100, 48000)
        assert loaded.channels == 2
    else:
        assert loaded.sample_rate == audio.sample_rate
        assert loaded.channels == audio.channels
    assert np.all(np.isfinite(loaded.samples))
    assert abs(loaded.duration - audio.duration) < 0.1
    if extension in {".wav", ".flac"}:
        assert loaded.samples.shape == audio.samples.shape
        assert np.allclose(loaded.samples, audio.samples, atol=1e-3)


def test_sample_levels_are_stereo_rms():
    left, right = sample_levels(np.array([[0.5, 0.25], [-0.5, -0.25]]))

    assert left == pytest.approx(0.5)
    assert right == pytest.approx(0.25)


def test_sample_levels_duplicate_mono_and_handle_empty_audio():
    assert sample_levels(np.array([0.5, -0.5])) == pytest.approx((np.sqrt(0.25), np.sqrt(0.25)))
    assert sample_levels(np.array([])) == (0.0, 0.0)


def test_levels_at_reads_the_playback_position():
    audio = AudioData(samples=np.full((100, 2), 0.5), sample_rate=100)

    assert levels_at(audio, 0.5) == pytest.approx((0.5, 0.5))
    assert levels_at(audio, 10) == (0.0, 0.0)
    assert levels_at(None, 0) == (0.0, 0.0)


def test_export_rejects_unknown_format(tmp_path):
    with pytest.raises(ValueError, match="non pris en charge"):
        save_audio(tmp_path / "audio.aac", make_audio())


def test_mp3_export_is_256k_stereo(tmp_path):
    sample_rate = 44100
    time = np.arange(sample_rate) / sample_rate
    audio = AudioData(0.2 * np.sin(2 * np.pi * 440 * time), sample_rate)
    path = tmp_path / "audio.mp3"

    save_audio(path, audio)

    data = path.read_bytes()
    sync = data.find(b"\xff\xfb")
    assert sync >= 0
    header = data[sync : sync + 4]
    assert (header[2] >> 4) & 0x0F == 13
    assert (header[3] >> 6) & 0x03 in (0, 1)
    loaded = load_audio(path)
    assert loaded.channels == 2
    assert loaded.sample_rate == 44100
