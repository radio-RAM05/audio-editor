import io
import os
import sys
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame
import soundfile as sf

from .audio import AudioData


class AudioPlayer:
    def __init__(self) -> None:
        self._channel = None
        self._sound = None
        self._audio: AudioData | None = None
        self._position = 0.0
        self._started_at = 0.0

    @property
    def audio(self) -> AudioData | None:
        return self._audio

    @property
    def duration(self) -> float:
        return self._audio.duration if self._audio is not None else 0.0

    @property
    def is_playing(self) -> bool:
        return self._channel is not None and self._channel.get_busy()

    @property
    def position(self) -> float:
        if self._audio is None:
            return 0.0
        if self.is_playing:
            elapsed = time.monotonic() - self._started_at
            return min(self._audio.duration, self._position + elapsed)
        if self._channel is not None:
            return self._audio.duration
        return self._position

    def _ensure_mixer(self) -> None:
        if pygame.mixer.get_init():
            return
        if sys.platform != "win32":
            pygame.mixer.pre_init(44100, -16, 2, buffer=1024)
            pygame.mixer.init()
            return
        drivers = [os.environ.get("SDL_AUDIODRIVER"), "directsound", "winmm"]
        errors = []
        for driver in drivers:
            if driver is None:
                os.environ.pop("SDL_AUDIODRIVER", None)
            else:
                os.environ["SDL_AUDIODRIVER"] = driver
            try:
                pygame.mixer.pre_init(44100, -16, 2, buffer=1024)
                pygame.mixer.init()
                return
            except Exception as error:
                errors.append(f"{driver or 'WASAPI'}: {error}")
                pygame.mixer.quit()
        raise RuntimeError("Impossible d’initialiser la carte son : " + " | ".join(errors))

    def _make_sound(self, audio: AudioData):
        buffer = io.BytesIO()
        sf.write(buffer, audio.samples, audio.sample_rate, format="WAV", subtype="PCM_16")
        buffer.seek(0)
        return pygame.mixer.Sound(buffer)

    def play(self, audio: AudioData, start_position: float = 0.0) -> None:
        self.stop()
        if start_position < 0 or start_position >= audio.duration:
            return
        self._ensure_mixer()
        start_frame = int(start_position * audio.sample_rate)
        segment = AudioData(samples=audio.samples[start_frame:], sample_rate=audio.sample_rate)
        sound = self._make_sound(segment)
        channel = sound.play()
        if channel is None:
            raise RuntimeError("Impossible de démarrer la lecture audio.")
        self._sound = sound
        self._channel = channel
        self._audio = audio
        self._position = start_position
        self._started_at = time.monotonic()

    def pause(self) -> None:
        if not self.is_playing:
            return
        self._position = self.position
        self._channel.stop()
        self._channel = None
        self._sound = None

    def stop(self) -> None:
        if self._channel is not None:
            self._channel.stop()
        self._channel = None
        self._sound = None
        self._audio = None
        self._position = 0.0
        self._started_at = 0.0

    def close(self) -> None:
        self.stop()
        if pygame.mixer.get_init():
            pygame.mixer.quit()
