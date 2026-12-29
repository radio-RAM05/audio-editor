import sys
import tkinter as tk
from collections.abc import Callable
from tkinter import filedialog, messagebox, ttk

from .audio import AudioData, levels_at, load_audio, save_audio
from .compression import CompressionGainMeter, bus_compress
from .editing import extract_range, insert_audio, remove_range
from .playback import AudioPlayer
from .processing import automatic_equalization, normalize, reduce_noise
from .tracks import Track, create_track, mix_tracks
from .tascam import RecordingSession, TascamPlayer, default_audio_devices, list_audio_devices
from .voice_matching import match_voice_to_reference
from .widgets import Knob, ToolTip, VUMeter, make_transport_icon


def format_time(seconds: float) -> str:
    minutes = int(seconds // 60)
    remaining = int(seconds % 60)
    return f"{minutes}:{remaining:02d}"


def format_timecode(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    remaining = seconds % 60
    return f"{hours:02d}h{minutes:02d}m{remaining:05.2f}s"


class AudioEditorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self._configure_style()
        self._build_menu()
        self.title("Audio Editor — Audacity 4.0")
        self.geometry("1100x840")
        self.minsize(850, 520)
        self.tracks: list[Track] = []
        self.reference_track: Track | None = None
        self.output_device: int | None = None
        self.input_device: int | None = None
        self.recording_session: RecordingSession | None = None
        self._compression_source_audio: AudioData | None = None
        self._compression_meter_audio: AudioData | None = None
        self._compression_meter: CompressionGainMeter | None = None
        self._compression_meter_settings: tuple[float, float, float, float] | None = None
        self._output_devices: dict[str, dict] = {}
        self._input_devices: dict[str, dict] = {}
        self.selected_index: int | None = None
        self.multitrack_var = tk.BooleanVar(value=False)
        self.player = AudioPlayer()
        self._updating_tree = False
        self._playback_after_id: str | None = None
        self._recording_after_id: str | None = None
        self.status_var = tk.StringVar(value="Importez un ou plusieurs fichiers audio pour commencer.")
        self.time_var = tk.StringVar(value="00h00m00.00s")
        self.duration_var = tk.StringVar(value="00h00m00.00s")
        self.audio_clipboard: AudioData | None = None
        self.selection_start_frame: int | None = None
        self.selection_end_frame: int | None = None
        self._selection_dragging = False
        self._track_rows: list[tuple[int, float, float]] = []
        self._timeline_x_start = 10.0
        self._timeline_x_end = 200.0
        self._timeline_duration = 0.0
        self.selection_var = tk.StringVar(value="Aucune sélection")
        self._build_widgets()
        if sys.platform == "win32":
            self.refresh_devices(show_errors=False, use_defaults=True)
        self._update_buttons()
        self.draw_waveforms()

    @property
    def selected_track(self) -> Track | None:
        if self.selected_index is None or self.selected_index >= len(self.tracks):
            return None
        return self.tracks[self.selected_index]

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TFrame", background="#2b2b2b")
        style.configure("TLabel", background="#2b2b2b", foreground="#e6e6e6")
        style.configure("TButton", background="#3a3a3a", foreground="#e6e6e6", bordercolor="#555555")
        style.map("TButton", background=[("active", "#4a4a4a")], foreground=[("disabled", "#888888")])
        style.configure("TCheckbutton", background="#2b2b2b", foreground="#e6e6e6")
        style.configure("TLabelFrame", background="#2b2b2b", bordercolor="#555555")
        style.configure("TLabelFrame.Label", background="#2b2b2b", foreground="#e6e6e6")
        style.configure("Treeview", background="#333333", fieldbackground="#333333", foreground="#e6e6e6", rowheight=28)
        style.configure("Treeview.Heading", background="#3a3a3a", foreground="#e6e6e6")
        style.configure("TNotebook", background="#2b2b2b", bordercolor="#555555")
        style.configure("TNotebook.Tab", background="#3a3a3a", foreground="#e6e6e6")
        style.map("TNotebook.Tab", background=[("selected", "#4a90d9")], foreground=[("selected", "#ffffff")])
        style.configure("TCombobox", fieldbackground="#333333", foreground="#e6e6e6", background="#3a3a3a")
        style.configure("TProgressbar", background="#4a90d9", troughcolor="#1e1e1e")
        self.configure(background="#2b2b2b")

    def _build_menu(self) -> None:
        menu_bar = tk.Menu(
            self,
            bg="#2d2d2d",
            fg="#e6e6e6",
            activebackground="#4a4a4a",
            activeforeground="#ffffff",
            borderwidth=0,
        )

        def make_menu():
            return tk.Menu(
                menu_bar,
                tearoff=0,
                bg="#2d2d2d",
                fg="#e6e6e6",
                activebackground="#4a4a4a",
                activeforeground="#ffffff",
            )

        file_menu = make_menu()
        file_menu.add_command(label="Importer un fichier…", command=self.import_file)
        file_menu.add_command(label="Charger la piste de référence…", command=self.load_reference)
        file_menu.add_separator()
        file_menu.add_command(label="Exporter…", command=self.export_audio)
        menu_bar.add_cascade(label="Fichier", menu=file_menu)

        edit_menu = make_menu()
        edit_menu.add_command(label="Couper", command=self.cut_selection)
        edit_menu.add_command(label="Copier", command=self.copy_selection)
        edit_menu.add_command(label="Coller", command=self.paste_audio)
        edit_menu.add_command(label="Supprimer", command=self.delete_selection)
        menu_bar.add_cascade(label="Édition", menu=edit_menu)

        selection_menu = make_menu()
        selection_menu.add_command(label="Sélectionner toute la piste", state=tk.DISABLED)
        menu_bar.add_cascade(label="Sélectionner", menu=selection_menu)

        display_menu = make_menu()
        display_menu.add_command(
            label="Vue mono-piste",
            command=lambda: (self.multitrack_var.set(False), self._on_mode_change()),
        )
        display_menu.add_command(
            label="Vue multipiste",
            command=lambda: (self.multitrack_var.set(True), self._on_mode_change()),
        )
        menu_bar.add_cascade(label="Affichage", menu=display_menu)

        record_menu = make_menu()
        record_menu.add_command(label="Enregistrer", command=self.start_recording)
        record_menu.add_command(label="Arrêter l’enregistrement", command=self.stop_recording)
        menu_bar.add_cascade(label="Enregistrer", menu=record_menu)

        tracks_menu = make_menu()
        tracks_menu.add_command(label="Ajouter une piste", command=self.import_file)
        tracks_menu.add_command(label="Supprimer la piste", command=self.remove_track)
        tracks_menu.add_command(label="Muet / Activer", command=self.toggle_mute)
        menu_bar.add_cascade(label="Pistes", menu=tracks_menu)

        for label in ("Générer", "Effet", "Analyser", "Outils"):
            menu = make_menu()
            menu.add_command(label="Bientôt disponible", state=tk.DISABLED)
            menu_bar.add_cascade(label=label, menu=menu)

        help_menu = make_menu()
        help_menu.add_command(
            label="À propos",
            command=lambda: messagebox.showinfo("À propos", "Audio Editor — interface inspirée d’Audacity 4.0", parent=self),
        )
        menu_bar.add_cascade(label="Aide", menu=help_menu)
        self.config(menu=menu_bar)

    def _make_transport_button(self, parent, icon, label: str, command, state=tk.NORMAL, tooltip: str | None = None):
        frame = ttk.Frame(parent)
        button = ttk.Button(frame, image=icon, command=command, state=state)
        button.pack()
        ttk.Label(frame, text=label, anchor=tk.CENTER).pack(pady=(2, 0))
        frame.pack(side=tk.LEFT, padx=(0, 6))
        ToolTip(button, tooltip or label)
        return button

    def _build_widgets(self) -> None:
        container = ttk.Frame(self, padding=10)
        container.pack(fill=tk.BOTH, expand=True)

        tabs = ttk.Frame(container)
        tabs.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(tabs, text="Accueil").pack(side=tk.LEFT, padx=(0, 16))
        ttk.Label(tabs, text="Projet", font=("TkDefaultFont", 10, "bold")).pack(side=tk.LEFT)

        header = ttk.Frame(container)
        header.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(header, text="Audio Editor", font=("TkDefaultFont", 18, "bold")).pack(side=tk.LEFT)
        self.export_button = ttk.Button(
            header,
            text="Exporter la piste…",
            command=self.export_audio,
            state=tk.DISABLED,
        )
        self.export_button.pack(side=tk.RIGHT)

        toolbar = ttk.Frame(container)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        ttk.Button(toolbar, text="Importer un fichier…", command=self.import_file).pack(side=tk.LEFT)
        ttk.Checkbutton(
            toolbar,
            text="Vue multipiste",
            variable=self.multitrack_var,
            command=self._on_mode_change,
        ).pack(side=tk.LEFT, padx=(10, 0))

        transport = ttk.Frame(container)
        transport.pack(fill=tk.X, pady=(6, 0))
        self._transport_icons = {
            "play": make_transport_icon("play"),
            "pause": make_transport_icon("pause"),
            "stop": make_transport_icon("stop"),
            "record": make_transport_icon("record"),
        }
        self.play_button = self._make_transport_button(
            transport,
            self._transport_icons["play"],
            "Lecture",
            self.play_audio,
            state=tk.DISABLED,
        )
        self.pause_button = self._make_transport_button(
            transport,
            self._transport_icons["pause"],
            "Pause",
            self.pause_audio,
            state=tk.DISABLED,
        )
        self.stop_button = self._make_transport_button(
            transport,
            self._transport_icons["stop"],
            "Stop",
            self.stop_audio,
            state=tk.DISABLED,
            tooltip="Stop — lecture et enregistrement",
        )
        self.record_button = self._make_transport_button(
            transport,
            self._transport_icons["record"],
            "Enregistrer",
            self.start_recording,
        )
        ttk.Label(transport, textvariable=self.time_var, font=("TkDefaultFont", 14, "bold")).pack(side=tk.LEFT, padx=12)
        self.progress_bar = ttk.Progressbar(transport, maximum=1, mode="determinate")
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)

        vu_panel = ttk.Frame(container)
        vu_panel.pack(fill=tk.X, pady=(6, 0))
        self.playback_vu = VUMeter(vu_panel, label="Lecture")
        self.playback_vu.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        recording_controls = ttk.Frame(vu_panel)
        recording_controls.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.recording_vu = VUMeter(recording_controls, label="Enregistrement")
        self.recording_vu.pack(fill=tk.X)
        self.recording_gain_var = tk.DoubleVar(value=0.0)
        self.recording_gain_value_var = tk.StringVar(value="+0.0 dB")
        gain_header = ttk.Frame(recording_controls)
        gain_header.pack(fill=tk.X, pady=(4, 0))
        ttk.Label(gain_header, text="Gain enregistrement").pack(side=tk.LEFT)
        ttk.Label(gain_header, textvariable=self.recording_gain_value_var).pack(side=tk.RIGHT)
        self.recording_gain_slider = ttk.Scale(
            recording_controls,
            from_=-30,
            to=30,
            orient=tk.HORIZONTAL,
            variable=self.recording_gain_var,
            command=self._on_recording_gain_change,
        )
        self.recording_gain_slider.pack(fill=tk.X)

        main = ttk.Frame(container)
        main.pack(fill=tk.BOTH, expand=True)

        left = ttk.Frame(main, width=320)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        left.pack_propagate(False)
        ttk.Label(left, text="Pistes").pack(anchor=tk.W, pady=(0, 6))
        ttk.Button(left, text="+ Ajouter une piste…", command=self.import_file).pack(fill=tk.X, pady=(0, 6))

        tree_container = ttk.Frame(left)
        tree_container.pack(fill=tk.BOTH, expand=True)
        self.track_tree = ttk.Treeview(
            tree_container,
            columns=("info", "state"),
            show="tree headings",
            selectmode="browse",
        )
        self.track_tree.heading("#0", text="Piste")
        self.track_tree.heading("info", text="Format / durée")
        self.track_tree.heading("state", text="État")
        self.track_tree.column("#0", width=140)
        self.track_tree.column("info", width=110)
        self.track_tree.column("state", width=70, anchor=tk.CENTER)
        tree_scrollbar = ttk.Scrollbar(tree_container, orient=tk.VERTICAL, command=self.track_tree.yview)
        self.track_tree.configure(yscrollcommand=tree_scrollbar.set)
        self.track_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.track_tree.bind("<<TreeviewSelect>>", self._on_track_select)

        track_actions = ttk.Frame(left)
        track_actions.pack(fill=tk.X, pady=(6, 0))
        self.remove_button = ttk.Button(
            track_actions,
            text="Supprimer",
            command=self.remove_track,
            state=tk.DISABLED,
        )
        self.remove_button.pack(side=tk.LEFT)
        self.mute_button = ttk.Button(
            track_actions,
            text="Muet / Activer",
            command=self.toggle_mute,
            state=tk.DISABLED,
        )
        self.mute_button.pack(side=tk.LEFT, padx=(6, 0))

        right = ttk.Frame(main)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.wave_canvas = tk.Canvas(right, background="#1e1e1e", highlightthickness=0)
        wave_scrollbar = ttk.Scrollbar(right, orient=tk.VERTICAL, command=self.wave_canvas.yview)
        self.wave_canvas.configure(yscrollcommand=wave_scrollbar.set)
        self.wave_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        wave_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.wave_canvas.bind("<Configure>", lambda _event: self.draw_waveforms())
        self.wave_canvas.bind("<Button-1>", self._on_canvas_press)
        self.wave_canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.wave_canvas.bind("<ButtonRelease-1>", self._on_canvas_release)

        notebook = ttk.Notebook(container)
        notebook.pack(fill=tk.X, pady=(10, 0))

        matching_tab = ttk.Frame(notebook, padding=10)
        notebook.add(matching_tab, text="Matching vocal")
        ttk.Button(
            matching_tab,
            text="Charger la piste de référence…",
            command=self.load_reference,
        ).pack(side=tk.LEFT)
        ttk.Button(
            matching_tab,
            text="Matcher la deuxième voix au profil studio",
            command=self.match_voice,
        ).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Label(matching_tab, text="  Référence explicite · Cible : piste sélectionnée").pack(
            side=tk.LEFT,
            padx=(10, 0),
        )

        edit_tab = ttk.Frame(notebook, padding=10)
        notebook.add(edit_tab, text="Édition")
        self.cut_button = ttk.Button(edit_tab, text="Couper", command=self.cut_selection, state=tk.DISABLED)
        self.cut_button.pack(side=tk.LEFT)
        self.copy_button = ttk.Button(edit_tab, text="Copier", command=self.copy_selection, state=tk.DISABLED)
        self.copy_button.pack(side=tk.LEFT, padx=(8, 0))
        self.paste_button = ttk.Button(edit_tab, text="Coller", command=self.paste_audio, state=tk.DISABLED)
        self.paste_button.pack(side=tk.LEFT, padx=(8, 0))
        self.delete_button = ttk.Button(edit_tab, text="Supprimer", command=self.delete_selection, state=tk.DISABLED)
        self.delete_button.pack(side=tk.LEFT, padx=(8, 0))

        processing_tab = ttk.Frame(notebook, padding=10)
        notebook.add(processing_tab, text="Retouche")
        self.noise_button = ttk.Button(
            processing_tab,
            text="Réduire le bruit",
            command=self.reduce_noise,
            state=tk.DISABLED,
        )
        self.noise_button.pack(side=tk.LEFT)
        self.equalization_button = ttk.Button(
            processing_tab,
            text="Égalisation auto",
            command=self.equalize_automatically,
            state=tk.DISABLED,
        )
        self.equalization_button.pack(side=tk.LEFT, padx=(8, 0))
        self.normalize_button = ttk.Button(
            processing_tab,
            text="Normaliser",
            command=self.normalize_audio,
            state=tk.DISABLED,
        )
        self.normalize_button.pack(side=tk.LEFT, padx=(8, 0))
        self.reset_button = ttk.Button(
            processing_tab,
            text="Réinitialiser la piste",
            command=self.reset_audio,
            state=tk.DISABLED,
        )
        self.reset_button.pack(side=tk.LEFT, padx=(8, 0))

        ssl_tab = tk.Frame(notebook, background="#e8dcc0", padx=16, pady=12)
        notebook.add(ssl_tab, text="Glu-Comp")
        tk.Label(
            ssl_tab,
            text="Glu-Comp",
            background="#e8dcc0",
            foreground="#4a2f1a",
            font=("Georgia", 14, "bold"),
        ).pack(anchor=tk.W)
        tk.Label(
            ssl_tab,
            text="Vintage series — dynamics analogiques",
            background="#e8dcc0",
            foreground="#6b4f2a",
            font=("Georgia", 9, "italic"),
        ).pack(anchor=tk.W, pady=(0, 12))
        ssl_controls = tk.Frame(ssl_tab, background="#e8dcc0")
        ssl_controls.pack(anchor=tk.W)
        self.ssl_enabled_var = tk.BooleanVar(value=False)
        self.ssl_led = tk.Canvas(
            ssl_controls,
            width=18,
            height=18,
            background="#e8dcc0",
            highlightthickness=0,
        )
        self.ssl_led.pack(side=tk.LEFT)
        self._draw_ssl_led()
        tk.Checkbutton(
            ssl_controls,
            text="Activer Glu-Comp",
            variable=self.ssl_enabled_var,
            command=self._on_ssl_toggle,
            background="#e8dcc0",
            foreground="#4a2f1a",
            activebackground="#e8dcc0",
            activeforeground="#4a2f1a",
            selectcolor="#e8dcc0",
            font=("Georgia", 10),
        ).pack(side=tk.LEFT, padx=(6, 12))
        self.ssl_threshold_knob = Knob(
            ssl_controls,
            label="Seuil",
            from_=-60,
            to=0,
            value=-18,
            decimals=1,
            suffix=" dB",
            command=self._on_ssl_change,
            vintage=True,
        )
        self.ssl_threshold_knob.pack(side=tk.LEFT, padx=(10, 0))
        self.ssl_ratio_knob = Knob(
            ssl_controls,
            label="Ratio",
            from_=1,
            to=20,
            value=4,
            decimals=1,
            suffix=":1",
            command=self._on_ssl_change,
            vintage=True,
        )
        self.ssl_ratio_knob.pack(side=tk.LEFT, padx=(10, 0))
        self.ssl_attack_knob = Knob(
            ssl_controls,
            label="Attack",
            from_=0.1,
            to=100,
            value=10,
            decimals=1,
            suffix=" ms",
            command=self._on_ssl_change,
            vintage=True,
        )
        self.ssl_attack_knob.pack(side=tk.LEFT, padx=(10, 0))
        self.ssl_release_knob = Knob(
            ssl_controls,
            label="Release",
            from_=10,
            to=1000,
            value=100,
            decimals=0,
            suffix=" ms",
            command=self._on_ssl_change,
            vintage=True,
        )
        self.ssl_release_knob.pack(side=tk.LEFT, padx=(10, 0))

        glu_vu_panel = tk.Frame(ssl_controls, background="#e8dcc0")
        glu_vu_panel.pack(side=tk.RIGHT, padx=(12, 0))
        self.glu_playback_vu = VUMeter(
            glu_vu_panel,
            label="Compression L",
            analog=True,
            gain_reduction=True,
        )
        self.glu_playback_vu.pack(side=tk.LEFT, padx=(0, 12))
        self.glu_recording_vu = VUMeter(
            glu_vu_panel,
            label="Compression R",
            analog=True,
            gain_reduction=True,
        )
        self.glu_recording_vu.pack(side=tk.LEFT)

        devices_tab = ttk.Frame(notebook, padding=10)
        notebook.add(devices_tab, text="Périphériques")
        ttk.Button(
            devices_tab,
            text="Actualiser les périphériques",
            command=self.refresh_devices,
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W)
        ttk.Label(devices_tab, text="Sortie :").grid(row=1, column=0, sticky=tk.W, pady=(10, 0))
        self.output_combo = ttk.Combobox(devices_tab, state="readonly")
        self.output_combo.grid(row=1, column=1, sticky=tk.EW, pady=(10, 0))
        self.output_combo.bind("<<ComboboxSelected>>", self._on_output_select)
        ttk.Label(devices_tab, text="Entrée :").grid(row=2, column=0, sticky=tk.W)
        self.input_combo = ttk.Combobox(devices_tab, state="readonly")
        self.input_combo.grid(row=2, column=1, sticky=tk.EW)
        self.input_combo.bind("<<ComboboxSelected>>", self._on_input_select)
        self.record_button_devices = ttk.Button(
            devices_tab,
            image=self._transport_icons["record"],
            command=self.start_recording,
        )
        self.record_button_devices.grid(row=3, column=0, sticky=tk.W, pady=(10, 0))
        ToolTip(self.record_button_devices, "Enregistrer")
        ttk.Label(devices_tab, text="Enregistrer").grid(row=4, column=0, sticky=tk.W)
        self.stop_record_button = ttk.Button(
            devices_tab,
            text="Arrêter l’enregistrement",
            command=self.stop_recording,
            state=tk.DISABLED,
        )
        self.stop_record_button.grid(row=3, column=1, sticky=tk.W, pady=(10, 0))
        devices_tab.columnconfigure(1, weight=1)

        bottom = ttk.Frame(container)
        bottom.pack(fill=tk.X, pady=(6, 0))
        ttk.Label(bottom, text="Sélection").pack(side=tk.LEFT)
        ttk.Label(bottom, textvariable=self.selection_var).pack(side=tk.LEFT, padx=8)
        ttk.Label(bottom, text="Durée").pack(side=tk.LEFT, padx=(20, 0))
        ttk.Label(bottom, textvariable=self.duration_var).pack(side=tk.LEFT)
        ttk.Label(bottom, textvariable=self.status_var, wraplength=500).pack(side=tk.RIGHT)

    def _update_buttons(self) -> None:
        state = tk.NORMAL if self.selected_track is not None else tk.DISABLED
        for button in (
            self.remove_button,
            self.mute_button,
            self.noise_button,
            self.equalization_button,
            self.normalize_button,
            self.reset_button,
        ):
            button.configure(state=state)
        multitrack = self.multitrack_var.get()
        has_active_tracks = any(not track.muted for track in self.tracks)
        if multitrack:
            self.export_button.configure(text="Exporter le mix…", state=tk.NORMAL if has_active_tracks else tk.DISABLED)
            can_play = has_active_tracks
        else:
            self.export_button.configure(text="Exporter la piste…", state=state)
            can_play = self.selected_track is not None
        self.play_button.configure(state=tk.NORMAL if can_play else tk.DISABLED)
        self.pause_button.configure(state=tk.NORMAL if self.player.is_playing else tk.DISABLED)
        recording = self.recording_session is not None
        self.stop_button.configure(
            state=tk.NORMAL if recording or self.player.audio is not None else tk.DISABLED
        )
        record_state = tk.DISABLED if recording else tk.NORMAL
        for button in (self.record_button, self.record_button_devices):
            button.configure(state=record_state)
        self.stop_record_button.configure(state=tk.NORMAL if recording else tk.DISABLED)
        selection_state = tk.NORMAL if self._selection_range() is not None else tk.DISABLED
        for button in (self.cut_button, self.copy_button, self.delete_button):
            button.configure(state=selection_state)
        paste_state = tk.NORMAL if self.selected_track is not None and self.audio_clipboard is not None else tk.DISABLED
        self.paste_button.configure(state=paste_state)

    def _refresh_track_tree(self) -> None:
        self._updating_tree = True
        try:
            children = self.track_tree.get_children()
            if children:
                self.track_tree.delete(*children)
            for index, track in enumerate(self.tracks):
                info = f"{track.channel_label} · {track.audio.duration:.1f} s"
                state = "Muet" if track.muted else "Actif"
                label = track.name + (" [Référence]" if track is self.reference_track else "")
                self.track_tree.insert(
                    "",
                    tk.END,
                    iid=str(index),
                    text=label,
                    values=(info, state),
                )
            if self.tracks:
                if self.selected_index is None:
                    self.selected_index = 0
                self.selected_index = min(self.selected_index, len(self.tracks) - 1)
                iid = str(self.selected_index)
                self.track_tree.selection_set(iid)
                self.track_tree.focus(iid)
            else:
                self.selected_index = None
        finally:
            self._updating_tree = False
        if self.tracks:
            self.duration_var.set(format_timecode(max(track.audio.duration for track in self.tracks)))
        else:
            self.duration_var.set(format_timecode(0))
        self._update_buttons()
        self.draw_waveforms()

    def _on_track_select(self, _event: tk.Event) -> None:
        if self._updating_tree:
            return
        selection = self.track_tree.selection()
        self.selected_index = int(selection[0]) if selection else None
        self._clear_selection()
        self._reset_playback()
        self.draw_waveforms()

    def _on_mode_change(self) -> None:
        self._clear_selection()
        self._reset_playback()
        self.draw_waveforms()
        mode = "multipiste" if self.multitrack_var.get() else "mono-piste"
        self.status_var.set(f"Vue {mode} activée.")

    def _reset_playback(self) -> None:
        self._cancel_playback_progress()
        self.player.stop()
        self._compression_source_audio = None
        self.playback_vu.clear()
        self.glu_playback_vu.clear()
        self.glu_recording_vu.clear()
        self.progress_bar.configure(value=0)
        self.time_var.set("00h00m00.00s")
        self._update_buttons()

    def import_file(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Importer un fichier audio comme nouvelle piste",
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
            messagebox.showerror("Erreur d’import", str(error), parent=self)
            return
        track = create_track(path, audio)
        self._clear_selection()
        self._reset_playback()
        self.tracks.append(track)
        self.selected_index = len(self.tracks) - 1
        self._refresh_track_tree()
        self.status_var.set(f"Piste « {track.name} » importée.")

    def remove_track(self) -> None:
        track = self.selected_track
        if track is None or self.selected_index is None:
            return
        index = self.selected_index
        removed = self.tracks.pop(index)
        if removed is self.reference_track:
            self.reference_track = None
        self._clear_selection()
        self._reset_playback()
        if not self.tracks:
            self.selected_index = None
        else:
            self.selected_index = min(index, len(self.tracks) - 1)
        self._refresh_track_tree()
        self.status_var.set(f"Piste « {removed.name} » supprimée.")

    def toggle_mute(self) -> None:
        track = self.selected_track
        if track is None:
            return
        track.muted = not track.muted
        self._clear_selection()
        self._reset_playback()
        self._refresh_track_tree()
        state = "mis en sourdine" if track.muted else "reactivé"
        self.status_var.set(f"Piste « {track.name} » {state}.")

    def _apply_processing(self, operation: Callable[[AudioData], AudioData]) -> None:
        track = self.selected_track
        if track is None:
            return
        self.status_var.set(f"Traitement de « {track.name} »…")
        self.update_idletasks()
        try:
            processed = operation(track.audio)
        except Exception as error:
            self.status_var.set("Échec du traitement.")
            messagebox.showerror("Erreur de traitement", str(error), parent=self)
            return
        track.audio = processed
        self._clear_selection()
        self._reset_playback()
        self._refresh_track_tree()
        self.status_var.set(f"Retouche appliquée à « {track.name} ».")

    def reduce_noise(self) -> None:
        self._apply_processing(reduce_noise)

    def equalize_automatically(self) -> None:
        self._apply_processing(automatic_equalization)

    def normalize_audio(self) -> None:
        self._apply_processing(normalize)

    def reset_audio(self) -> None:
        track = self.selected_track
        if track is None:
            return
        track.audio = track.original_audio
        self._clear_selection()
        self._reset_playback()
        self._refresh_track_tree()
        self.status_var.set(f"Piste « {track.name} » réinitialisée.")

    def _selection_range(self) -> tuple[int, int] | None:
        track = self.selected_track
        if track is None or self.selection_start_frame is None or self.selection_end_frame is None:
            return None
        start = min(self.selection_start_frame, self.selection_end_frame)
        end = max(self.selection_start_frame, self.selection_end_frame)
        start = max(0, start)
        end = min(track.audio.samples.shape[0], end)
        if end <= start:
            return None
        return start, end

    def _clear_selection(self) -> None:
        self.selection_start_frame = None
        self.selection_end_frame = None
        self._selection_dragging = False
        self.selection_var.set("Aucune sélection")
        self._update_buttons()

    def _update_selection_label(self) -> None:
        track = self.selected_track
        selection = self._selection_range()
        if track is None or selection is None:
            self.selection_var.set("Aucune sélection")
            return
        start, end = selection
        sample_rate = track.audio.sample_rate
        self.selection_var.set(
            f"{format_timecode(start / sample_rate)} → {format_timecode(end / sample_rate)} "
            f"({(end - start) / sample_rate:.2f} s)"
        )

    def copy_selection(self) -> None:
        track = self.selected_track
        selection = self._selection_range()
        if track is None or selection is None:
            messagebox.showinfo("Sélection requise", "Sélectionnez d’abord une partie de la piste.", parent=self)
            return
        self.audio_clipboard = extract_range(track.audio, *selection)
        self._update_selection_label()
        self._update_buttons()
        self.status_var.set("Sélection copiée.")

    def cut_selection(self) -> None:
        track = self.selected_track
        selection = self._selection_range()
        if track is None or selection is None:
            messagebox.showinfo("Sélection requise", "Sélectionnez d’abord une partie de la piste.", parent=self)
            return
        self.audio_clipboard = extract_range(track.audio, *selection)
        track.audio = remove_range(track.audio, *selection)
        self._clear_selection()
        self._reset_playback()
        self._refresh_track_tree()
        self.status_var.set("Sélection coupée et copiée dans le presse-papiers.")

    def delete_selection(self) -> None:
        track = self.selected_track
        selection = self._selection_range()
        if track is None or selection is None:
            messagebox.showinfo("Sélection requise", "Sélectionnez d’abord une partie de la piste.", parent=self)
            return
        track.audio = remove_range(track.audio, *selection)
        self._clear_selection()
        self._reset_playback()
        self._refresh_track_tree()
        self.status_var.set("Sélection supprimée.")

    def paste_audio(self) -> None:
        track = self.selected_track
        if track is None or self.audio_clipboard is None:
            messagebox.showinfo("Coller impossible", "Copiez ou coupez d’abord une sélection.", parent=self)
            return
        selection = self._selection_range()
        if selection is None:
            position = track.audio.samples.shape[0]
        else:
            position = min(selection[0], track.audio.samples.shape[0])
        try:
            track.audio = insert_audio(track.audio, self.audio_clipboard, position)
        except Exception as error:
            messagebox.showerror("Erreur de collage", str(error), parent=self)
            return
        self._clear_selection()
        self._reset_playback()
        self._refresh_track_tree()
        self.status_var.set(f"Audio collé à {position / track.audio.sample_rate:.2f} s.")

    def load_reference(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Charger la piste de référence",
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
            messagebox.showerror("Erreur de référence", str(error), parent=self)
            return
        track = create_track(path, audio)
        self._clear_selection()
        self._reset_playback()
        self.tracks.append(track)
        self.reference_track = track
        if self.selected_index is None:
            self.selected_index = len(self.tracks) - 1
        self._refresh_track_tree()
        self.status_var.set(f"Référence chargée : {track.name}. Sélectionnez la voix à matcher.")

    def match_voice(self) -> None:
        reference = self.reference_track
        if reference is None:
            messagebox.showinfo(
                "Matching vocal",
                "Chargez d’abord la piste de référence avec le bouton dédié.",
                parent=self,
            )
            return
        target = self.selected_track
        if target is None or target is reference:
            messagebox.showinfo(
                "Matching vocal",
                "Sélectionnez la seconde voix à matcher.",
                parent=self,
            )
            return
        self.status_var.set(f"Matching de « {target.name} » sur « {reference.name} »…")
        self.update_idletasks()
        try:
            target.audio = match_voice_to_reference(target.audio, reference.audio)
        except Exception as error:
            self.status_var.set("Échec du matching vocal.")
            messagebox.showerror("Erreur de matching vocal", str(error), parent=self)
            return
        self._clear_selection()
        self._reset_playback()
        self._refresh_track_tree()
        self.status_var.set(f"Profil de « {target.name} » matché sur « {reference.name} ».")

    def export_audio(self) -> None:
        multitrack = self.multitrack_var.get()
        selected = self.selected_track
        if multitrack:
            active_count = sum(not track.muted for track in self.tracks)
            if active_count == 0:
                messagebox.showinfo("Export impossible", "Aucune piste active.", parent=self)
                return
        else:
            if selected is None:
                return
            active_count = 1
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Exporter l’audio",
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
            audio_to_export = mix_tracks(self.tracks) if multitrack else selected.audio
            audio_to_export = self._apply_ssl_bus(audio_to_export)
            save_audio(path, audio_to_export)
        except Exception as error:
            messagebox.showerror("Erreur d’export", str(error), parent=self)
            return
        if multitrack:
            self.status_var.set(f"Mix de {active_count} piste(s) exporté vers {path}")
        else:
            self.status_var.set(f"Piste « {selected.name} » exportée vers {path}")
        messagebox.showinfo("Export terminé", path, parent=self)

    @staticmethod
    def _device_label(device: dict) -> str:
        return f"{device['index']} : {device['name']} ({device['host_api']})"

    def refresh_devices(self, show_errors: bool = True, use_defaults: bool = False) -> None:
        try:
            devices = list_audio_devices()
        except Exception as error:
            if show_errors:
                messagebox.showerror("Périphériques audio", str(error), parent=self)
            else:
                self.status_var.set("Périphériques audio indisponibles.")
            return
        output_devices = [device for device in devices if device["outputs"] > 0]
        input_devices = [device for device in devices if device["inputs"] > 0]
        self._output_devices = {self._device_label(device): device for device in output_devices}
        self._input_devices = {self._device_label(device): device for device in input_devices}
        self.output_combo.configure(values=list(self._output_devices))
        self.input_combo.configure(values=list(self._input_devices))
        if use_defaults:
            try:
                default_output, default_input = default_audio_devices()
            except Exception:
                default_output = default_input = None
            if default_output is not None:
                for label, device in self._output_devices.items():
                    if device["index"] == default_output:
                        self.output_combo.set(label)
                        self.output_device = default_output
                        break
            if default_input is not None:
                for label, device in self._input_devices.items():
                    if device["index"] == default_input:
                        self.input_combo.set(label)
                        self.input_device = default_input
                        break
            if default_output is not None or default_input is not None:
                self._replace_player()
        self.status_var.set(f"{len(devices)} périphérique(s) audio détecté(s).")

    def _replace_player(self) -> None:
        self._cancel_playback_progress()
        old_player = self.player
        old_player.stop()
        old_player.close()
        if self.output_device is None:
            self.player = AudioPlayer()
        else:
            self.player = TascamPlayer(self.output_device)
        self.progress_bar.configure(value=0)
        self.time_var.set("00h00m00.00s")
        self._update_buttons()

    def _on_output_select(self, _event: tk.Event) -> None:
        device = self._output_devices.get(self.output_combo.get())
        self.output_device = device["index"] if device is not None else None
        self._replace_player()

    def _on_input_select(self, _event: tk.Event) -> None:
        device = self._input_devices.get(self.input_combo.get())
        self.input_device = device["index"] if device is not None else None

    def _on_recording_gain_change(self, value: str) -> None:
        gain_db = float(value)
        self.recording_gain_value_var.set(f"{gain_db:+.1f} dB")
        if self.recording_session is not None:
            self.recording_session.gain_db = gain_db

    def start_recording(self) -> None:
        if self.recording_session is not None:
            return
        device = self._input_devices.get(self.input_combo.get())
        if device is None:
            messagebox.showinfo("Enregistrement", "Sélectionnez une entrée audio.", parent=self)
            return
        channels = max(1, min(2, device["inputs"]))
        try:
            session = RecordingSession(
                device=device["index"],
                sample_rate=44100,
                channels=channels,
                gain_db=self.recording_gain_var.get(),
            )
            session.start()
        except Exception as error:
            messagebox.showerror("Erreur d’enregistrement", str(error), parent=self)
            return
        self.recording_session = session
        self.recording_vu.clear()
        self.glu_recording_vu.clear()
        self._update_buttons()
        self._update_recording_meter()
        self.status_var.set(f"Enregistrement via {device['name']}…")

    def stop_recording(self) -> None:
        if self.recording_session is None:
            return
        try:
            audio = self.recording_session.stop()
        except Exception as error:
            messagebox.showerror("Erreur d’enregistrement", str(error), parent=self)
            return
        self._cancel_recording_meter()
        self.recording_session = None
        self._update_buttons()
        if audio is None:
            self.status_var.set("Enregistrement arrêté.")
            return
        track = Track(
            name=f"Enregistrement {len(self.tracks) + 1}",
            audio=audio,
            original_audio=audio,
        )
        self._clear_selection()
        self._reset_playback()
        self.tracks.append(track)
        self.selected_index = len(self.tracks) - 1
        self._refresh_track_tree()
        self.status_var.set(f"Enregistrement ajouté comme piste « {track.name} ».")

    def _apply_ssl_bus(self, audio: AudioData) -> AudioData:
        if not self.ssl_enabled_var.get():
            return audio
        return bus_compress(
            audio,
            threshold_dbfs=self.ssl_threshold_knob.value,
            ratio=self.ssl_ratio_knob.value,
            attack_ms=self.ssl_attack_knob.value,
            release_ms=self.ssl_release_knob.value,
        )

    def _draw_ssl_led(self) -> None:
        enabled = self.ssl_enabled_var.get()
        self.ssl_led.delete("all")
        self.ssl_led.create_oval(
            3,
            3,
            15,
            15,
            fill="#b03a2e" if enabled else "#8a8a8a",
            outline="#4a2f1a",
        )

    def _on_ssl_toggle(self) -> None:
        self._reset_playback()
        self._draw_ssl_led()
        self._update_glu_compression_meter()
        state = "activé" if self.ssl_enabled_var.get() else "désactivé"
        self.status_var.set(f"Glu-Comp {state}.")

    def _on_ssl_change(self, _value: float) -> None:
        self._update_glu_compression_meter()
        self.status_var.set("Réglages de Glu-Comp modifiés.")

    def _raw_playback_audio(self) -> AudioData | None:
        if self.multitrack_var.get():
            if not any(not track.muted for track in self.tracks):
                return None
            return mix_tracks(self.tracks)
        track = self.selected_track
        return track.audio if track is not None else None

    def _playback_audio(self) -> AudioData | None:
        audio = self._raw_playback_audio()
        return self._apply_ssl_bus(audio) if audio is not None else None

    def _update_glu_compression_meter(self) -> None:
        if self._compression_source_audio is None:
            self._compression_source_audio = self._raw_playback_audio()
        audio = self._compression_source_audio
        if audio is None or not self.ssl_enabled_var.get():
            self.glu_playback_vu.clear()
            self.glu_recording_vu.clear()
            return
        settings = (
            self.ssl_threshold_knob.value,
            self.ssl_ratio_knob.value,
            self.ssl_attack_knob.value,
            self.ssl_release_knob.value,
        )
        if self._compression_meter_audio is not audio or self._compression_meter_settings != settings:
            self._compression_meter = CompressionGainMeter(audio, *settings)
            self._compression_meter_audio = audio
            self._compression_meter_settings = settings
        position = self.player.position if self.player.audio is not None else 0.0
        reduction = self._compression_meter.at(position)
        self.glu_playback_vu.set_gain_reduction(*reduction)
        self.glu_recording_vu.set_gain_reduction(*reduction)

    def play_audio(self) -> None:
        audio = self.player.audio
        position = self.player.position
        if audio is None or position >= audio.duration:
            audio = self._playback_audio()
            position = 0.0
        if audio is None:
            messagebox.showinfo("Lecture impossible", "Aucune piste active.", parent=self)
            return
        self._cancel_playback_progress()
        self._compression_source_audio = self._raw_playback_audio()
        self.playback_vu.clear()
        self.glu_playback_vu.clear()
        self.glu_recording_vu.clear()
        try:
            self.player.play(audio, position)
        except Exception as error:
            messagebox.showerror("Erreur de lecture", str(error), parent=self)
            return
        self._update_buttons()
        self.status_var.set("Lecture…")
        self._update_playback_progress()

    def pause_audio(self) -> None:
        if not self.player.is_playing:
            return
        self._cancel_playback_progress()
        self.player.pause()
        self.playback_vu.clear()
        self.glu_playback_vu.clear()
        self.glu_recording_vu.clear()
        self._update_time_display()
        self._update_buttons()
        self.status_var.set("Lecture en pause.")

    def stop_audio(self) -> None:
        was_recording = self.recording_session is not None
        if was_recording:
            self.stop_recording()
        self._reset_playback()
        if not was_recording:
            self.status_var.set("Lecture arrêtée.")
        elif self.recording_session is None:
            self.status_var.set("Lecture et enregistrement arrêtés.")

    def _cancel_recording_meter(self) -> None:
        if self._recording_after_id is not None:
            self.after_cancel(self._recording_after_id)
            self._recording_after_id = None
        self.recording_vu.clear()
        self.glu_playback_vu.clear()
        self.glu_recording_vu.clear()

    def _update_recording_meter(self) -> None:
        self._recording_after_id = None
        session = self.recording_session
        if session is None:
            self.recording_vu.clear()
            self._update_glu_compression_meter()
            return
        levels = session.levels
        self.recording_vu.set_levels(*levels)
        self._update_glu_compression_meter()
        self._recording_after_id = self.after(100, self._update_recording_meter)

    def _cancel_playback_progress(self) -> None:
        if self._playback_after_id is not None:
            self.after_cancel(self._playback_after_id)
            self._playback_after_id = None

    def _update_time_display(self) -> None:
        duration = self.player.duration
        position = self.player.position
        self.progress_bar.configure(maximum=max(duration, 0.001), value=min(position, duration))
        self.time_var.set(format_timecode(position))

    def _update_playback_progress(self) -> None:
        self._playback_after_id = None
        if not self.player.is_playing:
            self.playback_vu.clear()
            self.glu_playback_vu.clear()
            self.glu_recording_vu.clear()
            self._update_time_display()
            self._update_buttons()
            if self.player.duration > 0 and self.player.position >= self.player.duration:
                self.status_var.set("Lecture terminée.")
            return
        levels = levels_at(self.player.audio, self.player.position)
        self.playback_vu.set_levels(*levels)
        self._update_glu_compression_meter()
        self._update_time_display()
        self._playback_after_id = self.after(100, self._update_playback_progress)

    @staticmethod
    def _time_step(duration: float) -> float:
        for step in (0.01, 0.05, 0.1, 0.5, 1, 2, 5, 10, 30, 60, 120, 300, 600, 1200):
            if duration / step <= 12:
                return step
        return 1200

    def _draw_ruler(self, width: int, height: int, duration: float, total_height: int) -> None:
        self.wave_canvas.create_rectangle(0, 0, width, height, fill="#1e1e1e", outline="")
        if duration <= 0:
            return
        step = self._time_step(duration)
        tick = 0.0
        while tick <= duration + step * 0.001:
            x = 10 + (tick / duration) * (width - 20)
            self.wave_canvas.create_line(x, height, x, total_height, fill="#3a3a3a")
            self.wave_canvas.create_text(x + 3, 6, text=f"{tick:g} s", anchor=tk.NW, fill="#dddddd")
            tick += step

    def _draw_waveform(
        self,
        samples,
        x: int,
        center_y: float,
        amplitude: float,
        color: str,
        width: int,
    ) -> None:
        if samples.size == 0 or width <= 0:
            return
        top_points = []
        bottom_points = []
        frame_count = samples.shape[0]
        for pixel in range(width):
            start = int(pixel * frame_count / width)
            end = min(max(start + 1, int((pixel + 1) * frame_count / width)), frame_count)
            segment = samples[start:end]
            if segment.size == 0:
                continue
            minimum = max(-1.0, float(segment.min()))
            maximum = min(1.0, float(segment.max()))
            top_points.append((x + pixel, center_y - maximum * amplitude))
            bottom_points.append((x + pixel, center_y - minimum * amplitude))
        if not top_points:
            return
        polygon = top_points + list(reversed(bottom_points))
        self.wave_canvas.create_polygon(polygon, fill=color, outline="")

    def _time_from_x(self, x: float) -> float:
        if self._timeline_duration <= 0 or self._timeline_x_end <= self._timeline_x_start:
            return 0.0
        ratio = (x - self._timeline_x_start) / (self._timeline_x_end - self._timeline_x_start)
        ratio = max(0.0, min(1.0, ratio))
        return ratio * self._timeline_duration

    def _time_to_x(self, seconds: float) -> float:
        if self._timeline_duration <= 0:
            return self._timeline_x_start
        ratio = max(0.0, min(1.0, seconds / self._timeline_duration))
        return self._timeline_x_start + ratio * (self._timeline_x_end - self._timeline_x_start)

    def _frame_from_x(self, x: float) -> int:
        track = self.selected_track
        if track is None:
            return 0
        frame = int(self._time_from_x(x) * track.audio.sample_rate)
        return max(0, min(frame, track.audio.samples.shape[0]))

    def _select_track_from_canvas(self, index: int) -> None:
        if index == self.selected_index:
            return
        self.selected_index = index
        self._updating_tree = True
        try:
            self.track_tree.selection_set(str(index))
            self.track_tree.focus(str(index))
        finally:
            self._updating_tree = False
        self._clear_selection()
        self._reset_playback()

    def _on_canvas_press(self, event: tk.Event) -> None:
        row = next(
            (actual for actual, top, bottom in self._track_rows if top <= event.y <= bottom),
            None,
        )
        if row is None:
            return
        self._select_track_from_canvas(row)
        if self.selected_track is None:
            return
        self._selection_dragging = True
        self.selection_start_frame = self._frame_from_x(event.x)
        self.selection_end_frame = self.selection_start_frame
        self._update_selection_label()
        self._update_buttons()
        self.draw_waveforms()

    def _on_canvas_drag(self, event: tk.Event) -> None:
        if not self._selection_dragging:
            return
        self.selection_end_frame = self._frame_from_x(event.x)
        self._update_selection_label()
        self.draw_waveforms()

    def _on_canvas_release(self, event: tk.Event) -> None:
        if not self._selection_dragging:
            return
        self._selection_dragging = False
        self.selection_end_frame = self._frame_from_x(event.x)
        selection = self._selection_range()
        if selection is None:
            self._clear_selection()
        else:
            self.selection_start_frame, self.selection_end_frame = selection
            self._update_selection_label()
            track = self.selected_track
            if track is not None:
                start, end = selection
                self.status_var.set(
                    f"Sélection : {start / track.audio.sample_rate:.2f} s → "
                    f"{end / track.audio.sample_rate:.2f} s."
                )
        self._update_buttons()
        self.draw_waveforms()

    def draw_waveforms(self) -> None:
        canvas = self.wave_canvas
        canvas.delete("all")
        self._track_rows = []
        width = max(canvas.winfo_width(), 200)
        if self.multitrack_var.get():
            indexed_tracks = list(enumerate(self.tracks))
        else:
            track = self.selected_track
            indexed_tracks = [(self.selected_index, track)] if track is not None else []
        if not indexed_tracks:
            self._timeline_duration = 0.0
            message = "Importez un ou plusieurs fichiers audio." if not self.tracks else "Sélectionnez une piste."
            canvas.create_text(width / 2, 120, text=message, fill="#dddddd")
            canvas.configure(scrollregion=(0, 0, width, 240))
            return
        timeline_width = max(200, width - 60)
        ruler_height = 36
        row_heights = [90 if track.audio.channels == 1 else 140 for _, track in indexed_tracks]
        total_height = ruler_height + sum(row_heights) + 20
        canvas.configure(scrollregion=(0, 0, width, total_height))
        duration = max(track.audio.duration for _, track in indexed_tracks)
        self._timeline_x_start = 10.0
        self._timeline_x_end = float(timeline_width - 10)
        self._timeline_duration = duration
        self._draw_ruler(timeline_width, ruler_height, duration, total_height)
        selection = self._selection_range()
        y = ruler_height + 10
        for (actual_index, track), row_height in zip(indexed_tracks, row_heights):
            self._track_rows.append((actual_index, y, y + row_height))
            selected = actual_index == self.selected_index
            background = "#2b3a4a" if selected else "#252525"
            canvas.create_rectangle(0, y, timeline_width, y + row_height, fill=background, outline="")
            if selected and selection is not None:
                start_frame, end_frame = selection
                x_start = self._time_to_x(start_frame / track.audio.sample_rate)
                x_end = self._time_to_x(end_frame / track.audio.sample_rate)
                canvas.create_rectangle(x_start, y, x_end, y + row_height, fill="#35546e", outline="")
            if track.muted:
                color = "#777777"
            elif selected:
                color = "#65b5ff"
            else:
                color = "#4f9dd9"
            label = track.name + (" [Muet]" if track.muted else "")
            canvas.create_text(10, y + 6, text=label, anchor=tk.NW, fill="#eeeeee")
            if track.audio.channels == 1:
                centers = [y + row_height * 0.65]
                amplitudes = [row_height * 0.25]
            else:
                centers = [y + row_height * 0.45, y + row_height * 0.78]
                amplitudes = [row_height * 0.18, row_height * 0.18]
            track_width = max(1, int((timeline_width - 20) * (track.audio.duration / duration))) if duration > 0 else timeline_width - 20
            for channel_index, center in enumerate(centers):
                if track.audio.channels > channel_index:
                    channel = track.audio.samples[:, channel_index]
                else:
                    channel = track.audio.samples[:, 0]
                canvas.create_line(10, center, 10 + track_width, center, fill="#444444")
                self._draw_waveform(channel, 10, center, amplitudes[channel_index], color, track_width)
            if selected:
                canvas.create_rectangle(0, y, timeline_width, y + row_height, outline="#65b5ff", width=2)
            y += row_height
        volume_x = timeline_width + 10
        canvas.create_rectangle(volume_x, 0, width, total_height, fill="#1e1e1e", outline="")
        for db in range(0, -37, -2):
            scale_y = 40 + (abs(db) / 36) * (total_height - 60)
            canvas.create_line(volume_x, scale_y, width - 10, scale_y, fill="#3a3a3a")
            canvas.create_text(volume_x + 4, scale_y - 6, text=str(db), anchor=tk.NW, fill="#dddddd")

    def destroy(self) -> None:
        self._cancel_playback_progress()
        self._cancel_recording_meter()
        if self.recording_session is not None:
            self.recording_session.stop()
            self.recording_session = None
        self.player.close()
        super().destroy()


def main() -> None:
    app = AudioEditorApp()
    app.mainloop()
