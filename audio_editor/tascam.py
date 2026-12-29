import time

import numpy as np

from .audio import AudioData, sample_levels


def _sd():
    import sounddevice as sd

    return sd


def default_audio_devices() -> tuple[int | None, int | None]:
    sd = _sd()
    defaults = sd.default.device
    if isinstance(defaults, (tuple, list)):
        input_index, output_index = defaults
    else:
        input_index = output_index = defaults

    def normalize(index):
        if index is None or index < 0:
            return None
        return int(index)

    return normalize(output_index), normalize(input_index)


def list_audio_devices() -> list[dict]:
    sd = _sd()
    host_apis = sd.query_hostapis()
    devices = []
    for index, device in enumerate(sd.query_devices()):
        devices.append(
            {
                "index": index,
                "name": device["name"],
                "host_api": host_apis[device["hostapi"]]["name"],
                "inputs": device["max_input_channels"],
                "outputs": device["max_output_channels"],
                "sample_rate": device["default_samplerate"],
            }
        )
    return devices


class TascamPlayer:
    def __init__(self, device=None) -> None:
        self.device = device
        self._stream = None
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
        return self._stream is not None and self._stream.active

    @property
    def position(self) -> float:
        if self._audio is None:
            return 0.0
        if self.is_playing:
            elapsed = time.monotonic() - self._started_at
            return min(self._audio.duration, self._position + elapsed)
        if self._stream is not None:
            return self._audio.duration
        return self._position

    def play(self, audio: AudioData, start_position: float = 0.0) -> None:
        self.stop()
        if start_position < 0 or start_position >= audio.duration:
            return
        sd = _sd()
        start_frame = int(start_position * audio.sample_rate)
        segment = audio.samples[start_frame:].astype("float32")
        sd.play(segment, audio.sample_rate, device=self.device, blocking=False)
        self._stream = sd.get_stream()
        self._audio = audio
        self._position = start_position
        self._started_at = time.monotonic()

    def pause(self) -> None:
        if not self.is_playing:
            return
        self._position = self.position
        self._stream.stop()
        self._stream.close()
        self._stream = None

    def stop(self) -> None:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
        self._stream = None
        self._audio = None
        self._position = 0.0
        self._started_at = 0.0

    def close(self) -> None:
        self.stop()


class RecordingSession:
    def __init__(self, device=None, sample_rate: int = 44100, channels: int = 2, gain_db: float = 0.0) -> None:
        self.device = device
        self.sample_rate = sample_rate
        self.channels = channels
        self.gain_db = float(gain_db)
        self._chunks = []
        self._stream = None
        self.status = None
        self.levels = (0.0, 0.0)

    @property
    def is_recording(self) -> bool:
        return self._stream is not None and self._stream.active

    def start(self) -> None:
        sd = _sd()
        self.levels = (0.0, 0.0)

        def callback(indata, frames, time_info, status):
            if status:
                self.status = status
            gained = indata * (10 ** (self.gain_db / 20))
            self.levels = sample_levels(gained)
            self._chunks.append(indata.copy())

        self._stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            device=self.device,
            dtype="float32",
            callback=callback,
        )
        self._stream.start()

    def stop(self) -> AudioData | None:
        if self._stream is None:
            return None
        self._stream.stop()
        self._stream.close()
        self._stream = None
        if not self._chunks:
            return None
        samples = np.concatenate(self._chunks, axis=0) * (10 ** (self.gain_db / 20))
        return AudioData(samples=samples, sample_rate=self.sample_rate)
