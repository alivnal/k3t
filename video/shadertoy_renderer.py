"""Lightweight Shadertoy-compatible renderer using ModernGL."""

from __future__ import annotations

import time
import pathlib
from typing import Optional

import moderngl
import numpy as np

DEFAULT_SHADER = """
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    vec3 col = 0.5 + 0.5 * cos(iTime + uv.xyx + vec3(0.0, 2.0, 4.0));
    fragColor = vec4(col, 1.0);
}
"""


class ShadertoyRenderer:
    """Compile and run Shadertoy-style fragment shaders."""

    def __init__(self, width: int = 640, height: int = 360, shader_source: str | None = None):
        self.width = int(width)
        self.height = int(height)
        self.ctx = moderngl.create_standalone_context()
        self.ctx.gc_mode = "auto"

        self.vertex_source = """
            #version 330
            in vec2 in_position;
            out vec2 v_uv;
            void main() {
                v_uv = in_position * 0.5 + 0.5;
                gl_Position = vec4(in_position, 0.0, 1.0);
            }
        """

        self.vbo = self.ctx.buffer(
            np.array(
                [
                    -1.0, -1.0,
                    1.0, -1.0,
                    -1.0, 1.0,
                    1.0, 1.0,
                ],
                dtype="f4",
            ).tobytes()
        )

        self.shader_program = None
        self.vao = None
        self.channel0_texture = None
        self.framebuffer = None

        self.frame_index = 0
        self.last_time = time.perf_counter()

        self.set_shader_source(shader_source or DEFAULT_SHADER)

    # ------------------------------------------------------------------ Shader compilation
    def _compose_fragment_shader(self, user_code: str) -> str:
        return (
            """
            #version 330
            uniform vec3 iResolution;
            uniform float iTime;
            uniform float iTimeDelta;
            uniform int iFrame;
            uniform vec4 iMouse;
            uniform sampler2D iChannel0;

            in vec2 v_uv;
            out vec4 fragColor;

            {user_code}

            void main() {{
                vec4 outColor = vec4(0.0);
                mainImage(outColor, vec2(gl_FragCoord.xy));
                fragColor = outColor;
            }}
            """
        ).format(user_code=user_code)

    def set_shader_source(self, source: str) -> None:
        fragment_shader = self._compose_fragment_shader(source)
        if self.shader_program:
            self.shader_program.release()

        self.shader_program = self.ctx.program(
            vertex_shader=self.vertex_source,
            fragment_shader=fragment_shader,
        )

        self._build_pipeline()
        self.frame_index = 0

    def load_shader_from_file(self, path: str | pathlib.Path) -> None:
        shader_path = pathlib.Path(path)
        self.set_shader_source(shader_path.read_text(encoding="utf-8"))

    # ------------------------------------------------------------------ Pipeline helpers
    def _build_pipeline(self) -> None:
        if self.framebuffer:
            self.framebuffer.release()

        texture = self.ctx.texture((self.width, self.height), components=3, dtype="f1")
        texture.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.framebuffer = self.ctx.framebuffer(color_attachments=[texture])

        self.vao = self.ctx.simple_vertex_array(self.shader_program, self.vbo, "in_position")

    def resize(self, width: int, height: int) -> None:
        width = max(1, int(width))
        height = max(1, int(height))
        if width == self.width and height == self.height:
            return

        self.width = width
        self.height = height
        self._build_pipeline()

    # ------------------------------------------------------------------ Rendering
    def render(
        self,
        current_time: float,
        delta_time: float,
        channel0: Optional[np.ndarray] = None,
        mouse: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
    ) -> np.ndarray:
        if channel0 is not None:
            self._update_channel0(channel0)

        self.framebuffer.use()
        self.ctx.clear(0.0, 0.0, 0.0, 1.0)

        self._set_uniform("iResolution", (float(self.width), float(self.height), 1.0))
        self._set_uniform("iTime", float(current_time))
        self._set_uniform("iTimeDelta", float(delta_time))
        self._set_uniform("iFrame", int(self.frame_index))
        self._set_uniform("iMouse", mouse)

        if self.channel0_texture is not None:
            self.channel0_texture.use(location=0)
            self._set_uniform("iChannel0", 0)

        self.vao.render(moderngl.TRIANGLE_STRIP)

        data = self.framebuffer.read(components=3, alignment=1)
        frame = np.frombuffer(data, dtype=np.uint8).reshape(self.height, self.width, 3)
        frame = np.flipud(frame)
        frame_bgr = frame[:, :, ::-1].copy()

        self.frame_index += 1
        return frame_bgr

    def _update_channel0(self, image: np.ndarray) -> None:
        if image is None:
            return

        if image.ndim == 2:
            image = np.stack([image] * 3, axis=-1)

        if image.shape[2] == 4:
            image = image[:, :, :3]

        image_rgb = image[:, :, ::-1] if image.shape[2] == 3 else image
        h, w = image_rgb.shape[:2]

        if self.channel0_texture is None or self.channel0_texture.size != (w, h):
            if self.channel0_texture is not None:
                self.channel0_texture.release()
            self.channel0_texture = self.ctx.texture((w, h), components=3, dtype="f1")
            self.channel0_texture.filter = (moderngl.LINEAR, moderngl.LINEAR)

        self.channel0_texture.write(image_rgb.astype(np.uint8).tobytes())

    def _set_uniform(self, name: str, value) -> None:
        try:
            uniform = self.shader_program[name]
        except KeyError:
            return

        uniform.value = value


