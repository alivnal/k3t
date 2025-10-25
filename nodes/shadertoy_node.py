"""Node that renders Shadertoy-compatible shaders in real time."""

from __future__ import annotations

import time
from pathlib import Path

from PyQt5.QtWidgets import (
    QPushButton,
    QLabel,
    QFileDialog,
    QHBoxLayout,
    QSlider,
    QComboBox,
)
from PyQt5.QtCore import Qt

from nodes.ported_node import PortedNode
from nodes.port_types import PortType
from video.shadertoy_renderer import ShadertoyRenderer, DEFAULT_SHADER

import numpy as np

SAMPLE_SHADERS = {
    "Default": DEFAULT_SHADER,
    "Tunnel": """
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    uv = uv * 2.0 - 1.0;
    uv.x *= iResolution.x / iResolution.y;
    float a = atan(uv.y, uv.x);
    float r = length(uv);
    float t = iTime * 0.5;
    float f = sin(10.0 * r - t * 8.0 + sin(5.0 * a + t) * 0.5);
    vec3 col = vec3(0.3 + 0.7 * sin(a + t), 0.3 + 0.7 * sin(a + t + 2.0), 0.3 + 0.7 * sin(a + t + 4.0));
    col *= 1.0 / (1.0 + 10.0 * r * r);
    col *= 0.5 + 0.5 * f;
    fragColor = vec4(col, 1.0);
}
""",
    "Plasma": """
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    float t = iTime;
    float v = sin(uv.x * 10.0 + t) + sin(uv.y * 10.0 + t * 1.2);
    vec3 color = 0.5 + 0.5 * cos(vec3(v + t, v + 2.0, v + 4.0));
    fragColor = vec4(color, 1.0);
}
""",
}


class ShadertoyNode(PortedNode):
    """A generator node that renders fragment shaders using the Shadertoy API."""

    def __init__(self):
        self.renderer = ShadertoyRenderer(640, 360)
        self.shader_path: Path | None = None
        self.time_scale = 1.0
        self.last_time = time.perf_counter()
        self.elapsed_time = 0.0
        self.frame_data = None

        super().__init__("Shadertoy")

        self.has_input = True
        self.has_output = True

        self.width = 320
        self.height = 200
        self.setMinimumSize(self.width, self.height)

    def setup_ports(self):
        self.add_input("channel0", PortType.VIDEO, "Channel0")
        self.add_output("out", PortType.VIDEO, "Output")

    def setup_ui(self):
        super().setup_ui()

        layout = self.get_content_layout()

        button_row = QHBoxLayout()
        self.load_button = QPushButton("📂 Load Shader")
        self.load_button.clicked.connect(self._load_shader)
        button_row.addWidget(self.load_button)

        self.sample_combo = QComboBox()
        for name in SAMPLE_SHADERS.keys():
            self.sample_combo.addItem(name)
        self.sample_combo.currentTextChanged.connect(self._apply_sample_shader)
        button_row.addWidget(self.sample_combo)

        layout.addLayout(button_row)

        self.shader_label = QLabel("Using: Default shader")
        self.shader_label.setStyleSheet("color: #bbbbbb; font-size: 10px;")
        self.shader_label.setWordWrap(True)
        layout.addWidget(self.shader_label)

        speed_row = QHBoxLayout()
        speed_row.addWidget(QLabel("Speed:"))
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(10, 400)  # 0.1x to 4x
        self.speed_slider.setValue(100)
        self.speed_slider.valueChanged.connect(self._update_speed)
        speed_row.addWidget(self.speed_slider)
        layout.addLayout(speed_row)

        res_row = QHBoxLayout()
        res_row.addWidget(QLabel("Resolution:"))
        self.res_slider = QSlider(Qt.Horizontal)
        self.res_slider.setRange(25, 100)
        self.res_slider.setValue(100)
        self.res_slider.valueChanged.connect(self._update_resolution)
        res_row.addWidget(self.res_slider)
        layout.addLayout(res_row)

    # ------------------------------------------------------------------ UI callbacks
    def _apply_sample_shader(self, name: str) -> None:
        code = SAMPLE_SHADERS.get(name)
        if not code:
            return
        self.renderer.set_shader_source(code)
        self.shader_path = None
        self.shader_label.setText(f"Using sample: {name}")

    def _load_shader(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Shadertoy GLSL file",
            str(self.shader_path or Path.cwd()),
            "GLSL Files (*.glsl *.frag *.shader);;All Files (*.*)",
        )

        if not file_path:
            return

        self.shader_path = Path(file_path)
        try:
            self.renderer.load_shader_from_file(self.shader_path)
            self.shader_label.setText(f"Using file: {self.shader_path.name}")
        except Exception as exc:
            self.shader_label.setText(f"Error loading shader: {exc}")

    def _update_speed(self, value: int) -> None:
        self.time_scale = value / 100.0

    def _update_resolution(self, value: int) -> None:
        scale = max(0.25, value / 100.0)
        width = int(640 * scale)
        height = int(360 * scale)
        self.renderer.resize(width, height)

    # ------------------------------------------------------------------ Processing
    def process(self, input_data=None):
        now = time.perf_counter()
        delta = now - self.last_time
        self.last_time = now
        self.elapsed_time += delta * self.time_scale

        channel0 = None
        if input_data is not None:
            channel0 = np.ascontiguousarray(input_data)
        frame = self.renderer.render(
            self.elapsed_time,
            delta,
            channel0=channel0,
        )

        self.frame_data = frame
        return frame

