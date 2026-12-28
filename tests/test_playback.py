import numpy as np
import pytest

from audio_editor import playback
from audio_editor.audio import AudioData
from audio_editor.playback import AudioPlayer


class FakeChannel:
    def __init__(self):
        self.busy = True

    def get_busy(self):
        return self.busy

    def stop(self):
        self.busy = False


class FakeSound:
    def __init__(self):
        self.channel = FakeChannel()

    def play(self):
        return self.channel


def make_player(monkeypatch):
    player = AudioPlayer()
    monkeypatch.setattr(player, "_ensure_mixer", lambda: None)
    monkeypatch.setattr(player, "_make_sound", lambda audio: FakeSound())
    return player


def test_play_pause_resume_and_stop(monkeypatch):
    player = make_player(monkeypatch)
    audio = AudioData(samples=np.zeros((1000, 1)), sample_rate=1000)

    player.play(audio)
    assert player.is_playing
    assert player.duration == 1.0

    started_at = player._started_at
    monkeypatch.setattr(playback.time, "monotonic", lambda: started_at + 0.25)
    assert player.position == pytest.approx(0.25)

    player.pause()
    assert not player.is_playing
    assert player.position == pytest.approx(0.25)

    player.play(audio, player.position)
    assert player.is_playing
    assert player.position == pytest.approx(0.25)

    player.stop()
    assert not player.is_playing
    assert player.position == 0.0


def test_finished_and_invalid_playback_positions(monkeypatch):
    player = make_player(monkeypatch)
    audio = AudioData(samples=np.zeros((1000, 1)), sample_rate=1000)

    player.play(audio)
    player._channel.busy = False
    assert player.position == audio.duration

    player.play(audio, audio.duration)
    assert not player.is_playing
    assert player.position == 0.0


def test_windows_mixer_falls_back_to_directsound(monkeypatch):
    class FakeMixer:
        def __init__(self):
            self.initialized = None
            self.init_drivers = []

        def get_init(self):
            return self.initialized

        def pre_init(self, *args, **kwargs):
            pass

        def init(self):
            driver = playback.os.environ.get("SDL_AUDIODRIVER")
            self.init_drivers.append(driver)
            if driver != "directsound":
                raise RuntimeError("WASAPI can't initialize audio client")
            self.initialized = (44100, -16, 2)

        def quit(self):
            self.initialized = None

    fake_mixer = FakeMixer()
    monkeypatch.setattr(playback.pygame, "mixer", fake_mixer)
    monkeypatch.setattr(playback.sys, "platform", "win32")
    monkeypatch.delenv("SDL_AUDIODRIVER", raising=False)

    player = AudioPlayer()
    player._ensure_mixer()

    assert fake_mixer.initialized is not None
    assert fake_mixer.init_drivers == [None, "directsound"]
