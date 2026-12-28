import math
import tkinter as tk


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
