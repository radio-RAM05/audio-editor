import numpy as np
import pytest

from audio_editor.audio import AudioData
from audio_editor.editing import extract_range, insert_audio, remove_range


def make_audio(samples, sample_rate=1000):
    return AudioData(samples=np.asarray(samples, dtype=np.float64), sample_rate=sample_rate)


def test_extract_range_returns_selected_segment():
    audio = make_audio([0.1, 0.2, 0.3, 0.4])

    segment = extract_range(audio, 1, 3)

    assert np.allclose(segment.samples[:, 0], [0.2, 0.3])
    assert segment.sample_rate == audio.sample_rate


def test_remove_range_joins_remaining_audio():
    audio = make_audio([0.1, 0.2, 0.3, 0.4])

    result = remove_range(audio, 1, 3)

    assert np.allclose(result.samples[:, 0], [0.1, 0.4])


def test_insert_audio_adds_segment_at_position():
    audio = make_audio([0.1, 0.4])
    segment = make_audio([0.2, 0.3])

    result = insert_audio(audio, segment, 1)

    assert np.allclose(result.samples[:, 0], [0.1, 0.2, 0.3, 0.4])


def test_insert_audio_resamples_segment_when_needed():
    audio = make_audio(np.zeros((2000, 1)), sample_rate=2000)
    segment = make_audio(np.ones((1000, 1)), sample_rate=1000)

    result = insert_audio(audio, segment, 1000)

    assert result.sample_rate == 2000
    assert result.samples.shape == (4000, 1)


def test_editing_rejects_invalid_ranges():
    audio = make_audio([0.1, 0.2])

    with pytest.raises(ValueError):
        extract_range(audio, 1, 1)
    with pytest.raises(ValueError):
        remove_range(audio, -1, 1)
    with pytest.raises(ValueError):
        insert_audio(audio, audio, 3)
