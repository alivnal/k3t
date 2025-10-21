"""
Integration: Port-Based Nodes + ShaderGraph System
Combines the visual port system with dynamic shader compilation
"""

import numpy as np
from nodes.ported_node import PortedNode
from nodes.port_types import PortType
from nodes.shader_graph import ShaderGraphCompiler
from nodes.shader_graph_effects import (
    WaveDistortionGraphNode, SwirlGraphNode, RGBSplitGraphNode,
    HueSaturationGraphNode, EdgeDetectGraphNode, VignetteGraphNode,
    GlitchBlocksGraphNode, PosterizeGraphNode, ColorInvertGraphNode
)
from nodes.custom_shader_node import CustomShaderNode, CustomShaderLibrary

# Import GLSL shader implementations
try:
    from plugins.advanced_glsl_shaders import (
        WaveDistortionShader, SwirlShader, RGBSplitShader,
        HueSaturationShader, EdgeDetectShader, VignetteShader,
        GlitchBlocksShader, PosterizeShader, ColorInvertShader
    )
    SHADERS_AVAILABLE = True
except ImportError:
    SHADERS_AVAILABLE = False
    print("[ShaderGraphPortedNode] Warning: GLSL shaders not available, using passthrough")


class ShaderGraphPortedNode(PortedNode):
    """
    Base class for shader graph nodes with port connections
    Combines visual ports with shader code generation
    """
    
    def __init__(self, title: str = "Shader Node"):
        super().__init__(title)
        
        # ShaderGraph node
        self.shader_node = None
        self.compiler = ShaderGraphCompiler()
        
        # GPU processor for real-time shader execution
        self.gpu_processor = None
        self.compiled_shader = None
        
        # GLSL shader processor (fallback if GPU fails)
        self.shader_effect = None
        
        # Parameter panel (initialized in subclasses)
        self.param_panel = None
        self.params = {}
        
        # Add default ports
        self.add_input("input", PortType.VIDEO, "Video Input")
        self.add_output("output", PortType.VIDEO, "Video Output")
    
    def init_param_panel(self):
        """Initialize parameter panel (call this in subclass __init__)"""
        from nodes.parameter_widgets import ParameterPanel
        from PyQt5.QtWidgets import QVBoxLayout
        
        layout = self.findChild(QVBoxLayout)
        if layout:
            self.param_panel = ParameterPanel()
            layout.insertWidget(1, self.param_panel)
            return True
        return False
    
    def update_shader_params(self):
        """Update shader effect parameters from self.params"""
        if self.shader_effect and hasattr(self.shader_effect, 'params'):
            self.shader_effect.params.update(self.params)
    
    def compile_shader(self) -> str:
        """Get the actual working GLSL fragment shader for this effect"""
        # For now, return None to use the fallback GLSL shader
        # ShaderGraph code generation is for visualization/stats
        return None
    
    def get_shader_stats(self) -> dict:
        """Get shader compilation stats"""
        shader_code = self.compile_shader()
        
        if not shader_code:
            return {"lines": 0, "uniforms": 0, "functions": 0}
        
        return {
            "lines": len(shader_code.split('\n')),
            "uniforms": shader_code.count('uniform'),
            "functions": shader_code.count('vec2') + shader_code.count('vec4'),
            "hash": self.shader_node.compute_hash() if self.shader_node else ""
        }
    
    def process(self, input_frame):
        """Process video frame with GPU-accelerated shader"""
        if input_frame is None:
            print(f"[{self.title}] WARNING: No input frame!")
            return None
        
        # Use GLSL shader effect if available (priority)
        if SHADERS_AVAILABLE and self.shader_effect is not None:
            try:
                # Update params before processing
                self.update_shader_params()
                
                # Pass frame with frame_index for time-based effects
                result = self.shader_effect.process_frame(input_frame, frame_index=-1)
                if result is not None:
                    print(f"[{self.title}] ✅ Effect applied! Shape: {result.shape}")
                    return result
                else:
                    print(f"[{self.title}] ⚠️ Effect returned None!")
            except Exception as e:
                print(f"[{self.title}] ❌ Shader error: {e}")
                import traceback
                traceback.print_exc()
        
        # Fallback: passthrough
        print(f"[{self.title}] Passthrough (no effect applied)")
        return input_frame
    
    def get_shader_params(self) -> dict:
        """Get shader parameters (override in subclasses)"""
        return self.params.copy()


class WaveDistortionPortedNode(ShaderGraphPortedNode):
    """Wave distortion with ports and shader generation"""
    
    def __init__(self):
        super().__init__("Wave (ShaderGraph)")
        self.width = 280
        self.height = 200
        
        # Initialize parameters
        self.params = {
            'amplitude': 0.02,
            'frequency': 15.0,
            'speed': 2.0
        }
        
        # Create shader node
        self.shader_node = WaveDistortionGraphNode(
            node_id=f"wave_{id(self)}",
            amplitude=self.params['amplitude'],
            frequency=self.params['frequency'],
            speed=self.params['speed']
        )
        
        # Initialize GLSL shader if available
        if SHADERS_AVAILABLE:
            self.shader_effect = WaveDistortionShader()
            self.shader_effect.params = self.params.copy()
        
        # Add parameter panel
        if self.init_param_panel():
            self.param_panel.add_float_slider(
                'amplitude', 'Amplitude',
                min_val=0.0, max_val=0.5, default=0.02, decimals=2,
                callback=lambda v: self._update_param('amplitude', v)
            )
            
            self.param_panel.add_float_slider(
                'frequency', 'Frequency',
                min_val=1.0, max_val=50.0, default=15.0, decimals=1,
                callback=lambda v: self._update_param('frequency', v)
            )
            
            self.param_panel.add_float_slider(
                'speed', 'Speed',
                min_val=0.0, max_val=10.0, default=2.0, decimals=1,
                callback=lambda v: self._update_param('speed', v)
            )
        
        self.setToolTip("Sine wave distortion effect\n\nShader: Dynamic GLSL generation")
    
    def _update_param(self, name: str, value):
        """Update parameter"""
        self.params[name] = value
        print(f"[Wave ShaderGraph] {name} = {value}")


class SwirlPortedNode(ShaderGraphPortedNode):
    """Swirl effect with ports"""
    
    def __init__(self):
        super().__init__("Swirl")
        
        self.strength = 1.0
        self.radius = 0.5
        
        self.shader_node = SwirlGraphNode(
            node_id=f"swirl_{id(self)}",
            strength=self.strength,
            radius=self.radius
        )
        
        self.setToolTip("Vortex/twirl distortion\n\nShader: Dynamic GLSL generation")


class RGBSplitPortedNode(ShaderGraphPortedNode):
    """RGB split with ports"""
    
    def __init__(self):
        super().__init__("RGB Split")
        
        self.offset = 0.005
        self.angle = 0.0
        
        self.shader_node = RGBSplitGraphNode(
            node_id=f"rgb_{id(self)}",
            offset=self.offset,
            angle=self.angle
        )
        
        self.setToolTip("Chromatic aberration effect\n\nShader: Dynamic GLSL generation")


class GlitchBlocksPortedNode(ShaderGraphPortedNode):
    """Glitch blocks with ports"""
    
    def __init__(self):
        super().__init__("Glitch Blocks")
        
        self.block_size = 20.0
        self.intensity = 0.5
        
        self.shader_node = GlitchBlocksGraphNode(
            node_id=f"glitch_{id(self)}",
            block_size=self.block_size,
            intensity=self.intensity
        )
        
        self.setToolTip("Digital glitch effect\n\nShader: Dynamic GLSL generation")


class HueSaturationPortedNode(ShaderGraphPortedNode):
    """Hue/Saturation adjustment with ports"""
    
    def __init__(self):
        super().__init__("Hue Saturation")
        
        self.hue_shift = 0.0
        self.saturation = 1.0
        self.value = 1.0
        
        self.shader_node = HueSaturationGraphNode(
            node_id=f"hue_{id(self)}",
            hue_shift=self.hue_shift,
            saturation=self.saturation,
            value=self.value
        )
        
        self.setToolTip("HSV color adjustment\n\nShader: Dynamic GLSL generation")


class EdgeDetectPortedNode(ShaderGraphPortedNode):
    """Edge detection with ports"""
    
    def __init__(self):
        super().__init__("Edge Detect")
        
        self.threshold = 0.2
        
        self.shader_node = EdgeDetectGraphNode(
            node_id=f"edge_{id(self)}",
            threshold=self.threshold
        )
        
        self.setToolTip("Sobel edge detection\n\nShader: Dynamic GLSL generation")


class VignettePortedNode(ShaderGraphPortedNode):
    """Vignette effect with ports"""
    
    def __init__(self):
        super().__init__("Vignette")
        
        self.intensity = 0.5
        self.radius = 0.75
        
        self.shader_node = VignetteGraphNode(
            node_id=f"vignette_{id(self)}",
            intensity=self.intensity,
            radius=self.radius
        )
        
        self.setToolTip("Darkening at edges\n\nShader: Dynamic GLSL generation")


class ColorInvertPortedNode(ShaderGraphPortedNode):
    """Color invert with ports"""
    
    def __init__(self):
        super().__init__("Color Invert")
        
        self.shader_node = ColorInvertGraphNode(
            node_id=f"invert_{id(self)}"
        )
        
        self.setToolTip("Invert colors\n\nShader: Dynamic GLSL generation")


class PosterizePortedNode(ShaderGraphPortedNode):
    """Posterize effect with ports"""
    
    def __init__(self):
        super().__init__("Posterize")
        
        self.levels = 8.0
        
        self.shader_node = PosterizeGraphNode(
            node_id=f"posterize_{id(self)}",
            levels=self.levels
        )
        
        self.setToolTip("Color quantization\n\nShader: Dynamic GLSL generation")


class CustomShaderPortedNode(ShaderGraphPortedNode):
    """Custom shader with ports"""
    
    def __init__(self, custom_code: str = None):
        super().__init__("Custom Shader")
        
        self.custom_code = custom_code
        
        self.shader_node = CustomShaderNode(
            node_id=f"custom_{id(self)}",
            custom_code=custom_code
        )
        
        self.setToolTip("User-editable GLSL shader\n\nShader: Dynamic GLSL generation")
    
    def set_code(self, code: str):
        """Update custom shader code"""
        self.custom_code = code
        if self.shader_node:
            self.shader_node.set_custom_code(code)


# Preset Custom Shader Nodes

class ChromaticAberrationPortedNode(ShaderGraphPortedNode):
    """Chromatic aberration preset"""
    
    def __init__(self):
        super().__init__("Chromatic Aberration")
        
        self.intensity = 1.0
        
        self.shader_node = CustomShaderLibrary.create_chromatic_aberration(
            node_id=f"chroma_{id(self)}",
            intensity=self.intensity
        )
        
        self.setToolTip("RGB split effect (preset)\n\nShader: Custom GLSL")


class PixelatePortedNode(ShaderGraphPortedNode):
    """Pixelate preset"""
    
    def __init__(self):
        super().__init__("Pixelate")
        
        self.pixel_size = 10.0
        
        self.shader_node = CustomShaderLibrary.create_pixelate(
            node_id=f"pixel_{id(self)}",
            pixel_size=self.pixel_size
        )
        
        self.setToolTip("Pixelation effect (preset)\n\nShader: Custom GLSL")


class KaleidoscopePortedNode(ShaderGraphPortedNode):
    """Kaleidoscope preset"""
    
    def __init__(self):
        super().__init__("Kaleidoscope")
        
        self.segments = 6.0
        
        self.shader_node = CustomShaderLibrary.create_kaleidoscope(
            node_id=f"kaleid_{id(self)}",
            segments=self.segments
        )
        
        self.setToolTip("Mirror kaleidoscope (preset)\n\nShader: Custom GLSL")


class ZoomBlurPortedNode(ShaderGraphPortedNode):
    """Zoom blur preset"""
    
    def __init__(self):
        super().__init__("Zoom Blur")
        
        self.strength = 0.5
        self.samples = 10.0
        
        self.shader_node = CustomShaderLibrary.create_zoom_blur(
            node_id=f"zoom_{id(self)}",
            strength=self.strength,
            samples=self.samples
        )
        
        self.setToolTip("Radial zoom blur (preset)\n\nShader: Custom GLSL")


class ColorGradingPortedNode(ShaderGraphPortedNode):
    """Color grading preset"""
    
    def __init__(self):
        super().__init__("Color Grading")
        
        self.contrast = 1.0
        self.brightness = 1.0
        self.saturation = 1.0
        
        self.shader_node = CustomShaderLibrary.create_color_grading(
            node_id=f"grade_{id(self)}",
            contrast=self.contrast,
            brightness=self.brightness,
            saturation=self.saturation
        )
        
        self.setToolTip("Color grading controls (preset)\n\nShader: Custom GLSL")


class GlitchLinesPortedNode(ShaderGraphPortedNode):
    """Glitch lines preset"""
    
    def __init__(self):
        super().__init__("Glitch Lines")
        
        self.line_height = 8.0
        self.intensity = 0.5
        
        self.shader_node = CustomShaderLibrary.create_glitch_lines(
            node_id=f"glines_{id(self)}",
            line_height=self.line_height,
            intensity=self.intensity
        )
        
        self.setToolTip("Horizontal glitch lines (preset)\n\nShader: Custom GLSL")


# Helper: Chain shader nodes automatically

def chain_shader_nodes(ported_nodes: list) -> bool:
    """
    Automatically chain shader nodes from ported nodes
    Returns True if successful
    """
    shader_nodes = []
    
    # Collect shader nodes
    for node in ported_nodes:
        if isinstance(node, ShaderGraphPortedNode) and node.shader_node:
            shader_nodes.append(node.shader_node)
    
    if len(shader_nodes) < 2:
        return False
    
    # Chain them
    for i in range(len(shader_nodes) - 1):
        shader_nodes[i+1].add_input(shader_nodes[i])
    
    return True


def compile_node_chain(ported_nodes: list) -> str:
    """
    Compile entire chain of ported nodes to single shader
    Returns GLSL shader code
    """
    shader_nodes = []
    
    for node in ported_nodes:
        if isinstance(node, ShaderGraphPortedNode) and node.shader_node:
            shader_nodes.append(node.shader_node)
    
    if not shader_nodes:
        return ""
    
    # Chain them
    chain_shader_nodes(ported_nodes)
    
    # Compile
    compiler = ShaderGraphCompiler()
    return compiler.compile_graph(shader_nodes[-1])
