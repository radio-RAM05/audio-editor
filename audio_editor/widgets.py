import math
import tkinter as tk


class ToolTip:
    def __init__(self, widget: tk.Widget, text: str) -> None:
        self.widget = widget
        self.text = text
        self.window: tk.Toplevel | None = None
        widget.bind("<Enter>", self.show, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<ButtonPress>", self.hide, add="+")

    def show(self, _event: tk.Event | None = None) -> None:
        if self.window is not None:
            return
        x = self.widget.winfo_rootx()
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.window = tk.Toplevel(self.widget)
        self.window.wm_overrideredirect(True)
        self.window.wm_geometry(f"+{x}+{y}")
        tk.Label(
            self.window,
            text=self.text,
            background="#ffffe0",
            foreground="#000000",
            relief=tk.SOLID,
            borderwidth=1,
            padx=4,
            pady=2,
        ).pack()

    def hide(self, _event: tk.Event | None = None) -> None:
        if self.window is not None:
            self.window.destroy()
            self.window = None


def make_transport_icon(kind: str) -> tk.PhotoImage:
    image = tk.PhotoImage(width=20, height=20)
    image.blank()
    color = "#f44336" if kind == "record" else "#e6e6e6"

    def pixel(x: int, y: int) -> None:
        image.put(color, (x, y))

    if kind == "play":
        for y in range(3, 17):
            half_width = int(min(y - 3, 16 - y) * 1.8)
            for x in range(5, 6 + half_width):
                pixel(x, y)
    elif kind == "pause":
        for start_x, end_x in ((5, 8), (12, 15)):
            for x in range(start_x, end_x + 1):
                for y in range(4, 16):
                    pixel(x, y)
    elif kind == "stop":
        for x in range(4, 16):
            for y in range(4, 16):
                pixel(x, y)
    elif kind == "record":
        for y in range(3, 17):
            for x in range(3, 17):
                if (x - 10) ** 2 + (y - 10) ** 2 <= 49:
                    pixel(x, y)
    else:
        raise ValueError(f"Icône de transport inconnue : {kind}")
    return image


class VUMeter(tk.Frame):
    def __init__(self, parent, label: str, analog: bool = False, gain_reduction: bool = False) -> None:
        super().__init__(parent, background="#2b2b2b")
        self.analog = analog
        self.gain_reduction = gain_reduction
        self.width = 240
        self.height = 105 if analog else 48
        self.pivot_x = 120
        self.pivot_y = 95
        self.radius = 75
        self.levels = (0.0, 0.0)
        tk.Label(
            self,
            text=label,
            background="#2b2b2b",
            foreground="#e6e6e6",
            font=("TkDefaultFont", 9, "bold"),
        ).pack(anchor=tk.W)
        self.canvas = tk.Canvas(
            self,
            width=self.width,
            height=self.height,
            background="#1e1e1e",
            highlightthickness=0,
        )
        self.canvas.pack(fill=tk.X)
        self._draw()

    def clear(self) -> None:
        if self.gain_reduction:
            self.set_gain_reduction(0.0, 0.0)
        else:
            self.set_levels(0.0, 0.0)

    def set_levels(self, left: float, right: float) -> None:
        self.levels = (max(0.0, float(left)), max(0.0, float(right)))
        self._draw()

    def set_gain_reduction(self, left: float, right: float) -> None:
        self.levels = (max(0.0, float(left)), max(0.0, float(right)))
        self._draw()

    def _db(self, level: float) -> float:
        if level <= 0.000001:
            return -60.0
        maximum = 3.0 if self.analog else 0.0
        return max(-60.0, min(maximum, 20 * math.log10(level)))

    @staticmethod
    def _angle(db: float) -> float:
        ratio = (max(-60.0, min(3.0, db)) + 60) / 63
        return 210 + 120 * ratio

    def _scale_angle(self, db: float) -> float:
        if self.gain_reduction:
            ratio = min(30.0, max(0.0, -db)) / 30
            return 210 + 120 * ratio
        return self._angle(db)

    def _needle_db(self, value: float) -> float:
        return -value if self.gain_reduction else self._db(value)

    def _draw(self) -> None:
        if self.analog:
            self._draw_analog()
        else:
            self._draw_digital()

    def _draw_digital(self) -> None:
        canvas = self.canvas
        canvas.delete("all")
        bar_start = 24
        bar_end = self.width - 38
        for row, (name, level) in enumerate(zip(("L", "R"), self.levels)):
            y = 7 + row * 20
            db = self._db(level)
            ratio = (db + 60) / 60
            canvas.create_text(4, y + 5, text=name, anchor=tk.W, fill="#e6e6e6")
            canvas.create_rectangle(bar_start, y, bar_end, y + 10, fill="#3a3a3a", outline="")
            if ratio > 0:
                color = "#4caf50" if db < -12 else "#ffc107" if db < -3 else "#f44336"
                canvas.create_rectangle(
                    bar_start,
                    y,
                    bar_start + (bar_end - bar_start) * ratio,
                    y + 10,
                    fill=color,
                    outline="",
                )
            value = "-inf" if level <= 0.000001 else f"{db:.0f}"
            canvas.create_text(self.width - 3, y + 5, text=value, anchor=tk.E, fill="#e6e6e6")

    def _draw_analog(self) -> None:
        canvas = self.canvas
        canvas.delete("all")
        cx = self.pivot_x
        cy = self.pivot_y
        radius = self.radius
        bounds = (cx - radius, cy - radius, cx + radius, cy + radius)
        canvas.create_arc(bounds, start=210, extent=120, style=tk.ARC, outline="#e6e6e6", width=2)
        red_start = self._scale_angle(-24 if self.gain_reduction else -3)
        canvas.create_arc(
            bounds,
            start=red_start,
            extent=330 - red_start,
            style=tk.ARC,
            outline="#f44336",
            width=3,
        )
        ticks = (0, -6, -12, -18, -24, -30) if self.gain_reduction else (-60, -20, -10, -6, -3, 0, 3)
        for db in ticks:
            angle = math.radians(self._scale_angle(db))
            x1 = cx + 65 * math.cos(angle)
            y1 = cy + 65 * math.sin(angle)
            x2 = cx + 73 * math.cos(angle)
            y2 = cy + 73 * math.sin(angle)
            label_x = cx + 85 * math.cos(angle)
            label_y = cy + 85 * math.sin(angle)
            canvas.create_line(x1, y1, x2, y2, fill="#e6e6e6", width=1)
            canvas.create_text(label_x, label_y, text=str(db), fill="#e6e6e6", font=("TkDefaultFont", 8))
        for name, level, color, label_x in (
            ("L", self.levels[0], "#65b5ff", 12),
            ("R", self.levels[1], "#f44336", 228),
        ):
            angle = math.radians(self._scale_angle(self._needle_db(level)))
            x = cx + 62 * math.cos(angle)
            y = cy + 62 * math.sin(angle)
            canvas.create_line(cx, cy, x, y, fill=color, width=2)
            canvas.create_text(label_x, 91, text=name, fill=color, font=("TkDefaultFont", 9, "bold"))
        canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill="#e6e6e6", outline="")


class Knob(tk.Frame):
    def __init__(
        self,
        parent,
        label: str,
        from_: float,
        to: float,
        value: float,
        decimals: int = 1,
        suffix: str = "",
        command=None,
        vintage: bool = False,
    ) -> None:
        self.vintage = vintage
        self.panel_bg = "#e8dcc0" if vintage else "#2b2b2b"
        self.label_fg = "#4a2f1a" if vintage else "#e6e6e6"
        self.knob_fill = "#d8c49a" if vintage else "#1e1e1e"
        self.knob_outline = "#6b4f2a" if vintage else "#777777"
        self.arc_color = "#6b4f2a" if vintage else "#aaaaaa"
        self.pointer_color = "#7a1f1f" if vintage else "#65b5ff"
        super().__init__(parent, background=self.panel_bg)
        self.from_ = float(from_)
        self.to = float(to)
        self.value = max(self.from_, min(self.to, float(value)))
        self.decimals = decimals
        self.suffix = suffix
        self.command = command
        self.canvas = tk.Canvas(self, width=64, height=64, background=self.panel_bg, highlightthickness=0)
        self.canvas.pack()
        tk.Label(self, text=label, background=self.panel_bg, foreground=self.label_fg).pack()
        self.value_label = tk.Label(self, text="", background=self.panel_bg, foreground=self.label_fg)
        self.value_label.pack()
        self.value_label.configure(text=self._format(self.value))
        self.canvas.bind("<Button-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self._draw()

    def _format(self, value: float) -> str:
        return f"{value:.{self.decimals}f}{self.suffix}"

    def set_value(self, value: float) -> None:
        self.value = max(self.from_, min(self.to, float(value)))
        self._draw()
        self.value_label.configure(text=self._format(self.value))
        if self.command is not None:
            self.command(self.value)

    def _draw(self) -> None:
        canvas = self.canvas
        canvas.delete("all")
        canvas.create_oval(8, 8, 56, 56, fill=self.knob_fill, outline=self.knob_outline, width=2)
        canvas.create_arc(8, 8, 56, 56, start=135, extent=270, style=tk.ARC, outline=self.arc_color, width=3)
        ratio = (self.value - self.from_) / (self.to - self.from_) if self.to != self.from_ else 0.0
        angle = math.radians(135 + 270 * ratio)
        x = 32 + 22 * math.cos(angle)
        y = 32 + 22 * math.sin(angle)
        canvas.create_line(32, 32, x, y, fill=self.pointer_color, width=3)
        canvas.create_oval(29, 29, 35, 35, fill=self.pointer_color, outline="")

    def _on_press(self, event: tk.Event) -> None:
        self._drag_y = event.y
        self._drag_value = self.value

    def _on_drag(self, event: tk.Event) -> None:
        delta = self._drag_y - event.y
        value = self._drag_value + delta * (self.to - self.from_) / 150
        self.set_value(value)
