import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .audio import AudioData, load_audio, save_audio
from .processing import automatic_equalization, normalize, reduce_noise


class AudioEditorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Audio Editor")
        self.geometry("720x430")
        self.minsize(620, 380)
        self.original_audio: AudioData | None = None
        self.audio: AudioData | None = None
        self.source_path: Path | None = None
        self.status_var = tk.StringVar(value="Ouvrez un fichier audio pour commencer.")
        self._build_widgets()

    def _build_widgets(self) -> None:
        container = ttk.Frame(self, padding=20)
        container.pack(fill=tk.BOTH, expand=True)

        ttk.Label(container, text="Audio Editor", font=("TkDefaultFont", 18, "bold")).pack(anchor=tk.W)
        ttk.Label(
            container,
            text="Ouvrez un fichier, appliquez les retouches souhaitées, puis exportez le résultat.",
        ).pack(anchor=tk.W, pady=(8, 16))

        self.file_label = ttk.Label(container, text="Aucun fichier chargé", wraplength=660)
        self.file_label.pack(anchor=tk.W, fill=tk.X)
        self.info_label = ttk.Label(container, text="", wraplength=660)
        self.info_label.pack(anchor=tk.W, pady=(10, 18))

        actions = ttk.Frame(container)
        actions.pack(fill=tk.X, pady=(0, 16))
        ttk.Button(actions, text="Ouvrir…", command=self.open_file).pack(side=tk.LEFT)
        self.export_button = ttk.Button(
            actions,
            text="Exporter…",
            command=self.export_audio,
            state=tk.DISABLED,
        )
        self.export_button.pack(side=tk.LEFT, padx=(8, 0))
        self.reset_button = ttk.Button(
            actions,
            text="Réinitialiser",
            command=self.reset_audio,
            state=tk.DISABLED,
        )
        self.reset_button.pack(side=tk.LEFT, padx=(8, 0))

        processing_frame = ttk.LabelFrame(container, text="Retouche", padding=12)
        processing_frame.pack(fill=tk.X)
        self.noise_button = ttk.Button(
            processing_frame,
            text="Réduire le bruit",
            command=self.reduce_noise,
            state=tk.DISABLED,
        )
        self.noise_button.pack(side=tk.LEFT)
        self.equalization_button = ttk.Button(
            processing_frame,
            text="Égalisation auto",
            command=self.equalize_automatically,
            state=tk.DISABLED,
        )
        self.equalization_button.pack(side=tk.LEFT, padx=(8, 0))
        self.normalize_button = ttk.Button(
            processing_frame,
            text="Normaliser",
            command=self.normalize_audio,
            state=tk.DISABLED,
        )
        self.normalize_button.pack(side=tk.LEFT, padx=(8, 0))

        ttk.Label(
            container,
            textvariable=self.status_var,
            wraplength=660,
        ).pack(anchor=tk.W, pady=(18, 0))

    def _set_processing_state(self, state: str) -> None:
        for button in (
            self.export_button,
            self.reset_button,
            self.noise_button,
            self.equalization_button,
            self.normalize_button,
        ):
            button.configure(state=state)

    def _update_info(self) -> None:
        if self.audio is None:
            self.info_label.configure(text="")
            return
        self.info_label.configure(
            text=(
                f"Fréquence : {self.audio.sample_rate} Hz\n"
                f"Canaux : {self.audio.channels}\n"
                f"Durée : {self.audio.duration:.2f} s"
            )
        )

    def open_file(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Ouvrir un fichier audio",
            filetypes=[
                ("Fichiers audio", "*.wav *.flac *.ogg *.mp3"),
                ("Tous les fichiers", "*.*"),
            ],
        )
        if not path:
            return
        try:
            audio = load_audio(path)
        except Exception as error:
            messagebox.showerror("Erreur d’ouverture", str(error), parent=self)
            return
        self.original_audio = audio
        self.audio = audio
        self.source_path = Path(path)
        self.file_label.configure(text=str(self.source_path))
        self._update_info()
        self._set_processing_state(tk.NORMAL)
        self.status_var.set("Fichier chargé. Choisissez une retouche.")

    def _apply_processing(self, operation: Callable[[AudioData], AudioData]) -> None:
        if self.audio is None:
            return
        self.status_var.set("Traitement en cours…")
        self.update_idletasks()
        try:
            processed = operation(self.audio)
        except Exception as error:
            self.status_var.set("Échec du traitement.")
            messagebox.showerror("Erreur de traitement", str(error), parent=self)
            return
        self.audio = processed
        self._update_info()
        self.status_var.set("Retouche appliquée. Vous pouvez enchaîner les traitements.")

    def reduce_noise(self) -> None:
        self._apply_processing(reduce_noise)

    def equalize_automatically(self) -> None:
        self._apply_processing(automatic_equalization)

    def normalize_audio(self) -> None:
        self._apply_processing(normalize)

    def reset_audio(self) -> None:
        if self.original_audio is None:
            return
        self.audio = self.original_audio
        self._update_info()
        self.status_var.set("Version originale restaurée.")

    def export_audio(self) -> None:
        if self.audio is None:
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Exporter l’audio retravaillé",
            defaultextension=".wav",
            filetypes=[
                ("WAV", "*.wav"),
                ("FLAC", "*.flac"),
                ("OGG", "*.ogg"),
                ("MP3", "*.mp3"),
            ],
        )
        if not path:
            return
        try:
            save_audio(path, self.audio)
        except Exception as error:
            messagebox.showerror("Erreur d’export", str(error), parent=self)
            return
        self.status_var.set(f"Audio exporté vers {path}")
        messagebox.showinfo("Export terminé", path, parent=self)


def main() -> None:
    app = AudioEditorApp()
    app.mainloop()
