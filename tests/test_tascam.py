from types import SimpleNamespace

import numpy as np

from audio_editor import tascam
from audio_editor.audio import AudioData
from audio_editor.tascam import RecordingSession, TascamPlayer, default_audio_devices, list_audio_devices


class FakeStream:
    def __init__(self):
        self.active = True
        self.callback = None

    def start(self):
        self.active = True
        if self.callback is not None:
            self.callback(np.ones((10, 2), dtype="float32"), 10, None, None)

    def stop(self):
        self.active = False

    def close(self):
        self.active = False


class FakeSD:
    def __init__(self):
        self.stream = FakeStream()
        self.play_args = None
        self.input_kwargs = None
        self.default = SimpleNamespace(device=[1, 0])

    def play(self, samples, sample_rate, device, blocking):
        self.play_args = {
            "samples": samples,
            "sample_rate": sample_rate,
            "device": device,
            "blocking": blocking,
        }
        self.stream.active = True

    def get_stream(self):
        return self.stream

    def InputStream(self, **kwargs):
        self.input_kwargs = kwargs
        stream = FakeStream()
        stream.callback = kwargs["callback"]
        return stream

    def query_devices(self):
        return [
            {
                "name": "Tascam US-2x2",
                "hostapi": 0,
                "max_input_channels": 2,
                "max_output_channels": 2,
                "default_samplerate": 48000,
            }
        ]

    def query_hostapis(self):
        return [{"name": "ASIO"}]


def test_tascam_player_play_pause_and_stop(monkeypatch):
    fake_sd = FakeSD()
    monkeypatch.setattr(tascam, "_sd", lambda: fake_sd)
    player = TascamPlayer(device=3)
    audio = AudioData(samples=np.zeros((1000, 1)), sample_rate=1000)

    player.play(audio)
    assert player.is_playing
    assert fake_sd.play_args["device"] == 3

    started_at = player._started_at
    monkeypatch.setattr(tascam.time, "monotonic", lambda: started_at + 0.25)
    assert player.position == 0.25

    player.pause()
    assert not player.is_playing
    assert player.position == 0.25

    player.stop()
    assert player.position == 0.0


def test_recording_session_returns_audio(monkeypatch):
    fake_sd = FakeSD()
    monkeypatch.setattr(tascam, "_sd", lambda: fake_sd)
    session = RecordingSession(device=2, sample_rate=1000, channels=2)

    session.start()
    assert session.is_recording
    assert session.levels == (1.0, 1.0)
    audio = session.stop()

    assert audio.samples.shape == (10, 2)
    assert audio.sample_rate == 1000


def test_list_audio_devices(monkeypatch):
    fake_sd = FakeSD()
    monkeypatch.setattr(tascam, "_sd", lambda: fake_sd)

    devices = list_audio_devices()

    assert devices[0]["name"] == "Tascam US-2x2"
    assert devices[0]["host_api"] == "ASIO"
    assert devices[0]["inputs"] == 2
    assert devices[0]["outputs"] == 2


def test_recording_session_applies_recording_gain(monkeypatch):
    fake_sd = FakeSD()
    monkeypatch.setattr(tascam, "_sd", lambda: fake_sd)
    session = RecordingSession(device=2, sample_rate=1000, channels=2, gain_db=6)

    session.start()
    audio = session.stop()

    expected = 10 ** (6 / 20)
    assert np.allclose(session.levels, (expected, expected))
    assert np.allclose(audio.samples, expected)


def test_default_audio_devices(monkeypatch):
    fake_sd = FakeSD()
    monkeypatch.setattr(tascam, "_sd", lambda: fake_sd)

    assert default_audio_devices() == (0, 1)
