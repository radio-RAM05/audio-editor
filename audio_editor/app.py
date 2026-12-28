import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .audio import AudioData, load_audio, save_audio


class AudioEditorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Audio Editor")
        self.geometry("680x360")
        self.minsize(560, 300)
        self.audio: AudioData | None = None
        self.source_path: Path | None = None
        self._build_widgets()

    def _build_widgets(self) -> None:
        container = ttk.Frame(self, padding=20)
        container.pack(fill=tk.BOTH, expand=True)

        ttk.Label(container, text="Audio Editor", font=("TkDefaultFont", 18, "bold")).pack(anchor=tk.W)
        ttk.Label(
            container,
            text="Ouvrez un fichier audio pour afficher ses informations.",
        ).pack(anchor=tk.W, pady=(8, 20))

        self.file_label = ttk.Label(container, text="Aucun fichier chargé", wraplength=620)
        self.file_label.pack(anchor=tk.W, fill=tk.X)

        self.info_label = ttk.Label(container, text="", wraplength=620)
        self.info_label.pack(anchor=tk.W, pady=(12, 24))

        actions = ttk.Frame(container)
        actions.pack(fill=tk.X)

        ttk.Button(actions, text="Ouvrir…", command=self.open_file).pack(side=tk.LEFT)
        self.save_button = ttk.Button(
            actions,
            text="Enregistrer une copie…",
            command=self.save_copy,
            state=tk.DISABLED,
        )
        self.save_button.pack(side=tk.LEFT, padx=(8, 0))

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
        self.audio = audio
        self.source_path = Path(path)
        self.file_label.configure(text=str(self.source_path))
        self.info_label.configure(
            text=(
                f"Fréquence : {audio.sample_rate} Hz\n"
                f"Canaux : {audio.channels}\n"
                f"Durée : {audio.duration:.2f} s"
            )
        )
        self.save_button.configure(state=tk.NORMAL)

    def save_copy(self) -> None:
        if self.audio is None:
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Enregistrer une copie",
            defaultextension=".wav",
            filetypes=[
                ("WAV", "*.wav"),
                ("FLAC", "*.flac"),
                ("OGG", "*.ogg"),
            ],
        )
        if not path:
            return
        try:
            save_audio(path, self.audio)
        except Exception as error:
            messagebox.showerror("Erreur d’enregistrement", str(error), parent=self)
            return
        messagebox.showinfo("Enregistrement terminé", path, parent=self)


def main() -> None:
    app = AudioEditorApp()
    app.mainloop()
