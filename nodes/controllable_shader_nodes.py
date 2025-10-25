"""
Controllable Shader Nodes - All GPU shaders with parameter controls
Inspired by Material Maker's controllable parameters
"""

from PyQt5.QtWidgets import QLabel, QSlider, QVBoxLayout, QCheckBox
from PyQt5.QtCore import Qt
from nodes.ported_node import PortedNode, PortType


class ControllableShaderNode(PortedNode):
    """Base class for controllable shader nodes"""
    
    def __init__(self, title, effect_class):
        # Initialize effect FIRST
        self.effect = effect_class()
        
        # Initialize params from effect's parameters
        self.params = {}
        for param_name, param_info in self.effect.parameters.items():
            if 'default' in param_info:
                self.params[param_name] = param_info['default']
        
        # Copy to effect
        self.effect.params = self.params.copy()
        
        # Initialize parent (this calls setup_ports())
        super().__init__(title)
        
        # Calculate and set height based on number of parameters
        num_params = len(self.effect.parameters)
        self.width = 280
        self.height = max(120, 80 + (num_params * 50))  # 50px per parameter
        self.setFixedSize(self.width, self.height)
        
        # Add widgets AFTER everything is initialized
        self._add_parameter_widgets()
    
    def setup_ports(self):
        """Setup ports - called by parent __init__"""
        self.add_input("in", PortType.VIDEO, "Input")
        self.add_output("out", PortType.VIDEO, "Output")
        
        print(f"[{self.title}] 🔌 setup_ports() called:")
        print(f"  Input ports: {len(self.input_ports)}")
        print(f"  Output ports: {len(self.output_ports)}")
    
    def _add_parameter_widgets(self):
        """Add parameter control widgets"""
        layout = self.findChild(QVBoxLayout)
        if layout is None:
            return
        
        for param_name, param_info in self.effect.parameters.items():
            param_type = param_info.get('type', 'float')
            
            if param_type == 'float':
                self._add_float_slider(layout, param_name, param_info)
            elif param_type == 'int':
                self._add_int_slider(layout, param_name, param_info)
            elif param_type == 'bool':
                self._add_bool_checkbox(layout, param_name, param_info)
    
    def _add_float_slider(self, layout, param_name, param_info):
        """Add float parameter slider"""
        min_val = param_info.get('min', 0.0)
        max_val = param_info.get('max', 1.0)
        default_val = param_info.get('default', 0.5)
        description = param_info.get('description', param_name)
        
        # Create label
        label_text = f"{description}: {default_val:.2f}"
        label = QLabel(label_text)
        label.setStyleSheet("color: white; font-size: 10px; border: none;")
        
        # Create slider
        slider = QSlider(Qt.Horizontal)
        
        # Scale to 0-100 range for smooth control
        slider.setRange(0, 100)
        slider.setValue(int((default_val - min_val) / (max_val - min_val) * 100))
        
        # Connect slider
        def on_value_changed(slider_val):
            # Convert back to actual range
            actual_val = min_val + (slider_val / 100.0) * (max_val - min_val)
            self.params[param_name] = actual_val
            self.effect.params[param_name] = actual_val
            label.setText(f"{description}: {actual_val:.2f}")
            print(f"[{self.title}] {param_name} = {actual_val:.2f}")
        
        slider.valueChanged.connect(on_value_changed)
        
        layout.addWidget(label)
        layout.addWidget(slider)
    
    def _add_int_slider(self, layout, param_name, param_info):
        """Add integer parameter slider"""
        min_val = param_info.get('min', 0)
        max_val = param_info.get('max', 10)
        default_val = param_info.get('default', 5)
        description = param_info.get('description', param_name)
        
        # Create label
        label_text = f"{description}: {default_val}"
        label = QLabel(label_text)
        label.setStyleSheet("color: white; font-size: 10px; border: none;")
        
        # Create slider
        slider = QSlider(Qt.Horizontal)
        slider.setRange(int(min_val), int(max_val))
        slider.setValue(int(default_val))
        
        # Connect slider
        def on_value_changed(slider_val):
            self.params[param_name] = slider_val
            self.effect.params[param_name] = slider_val
            label.setText(f"{description}: {slider_val}")
            print(f"[{self.title}] {param_name} = {slider_val}")
        
        slider.valueChanged.connect(on_value_changed)
        
        layout.addWidget(label)
        layout.addWidget(slider)
    
    def _add_bool_checkbox(self, layout, param_name, param_info):
        """Add boolean parameter checkbox"""
        default_val = param_info.get('default', False)
        description = param_info.get('description', param_name)
        
        # Create checkbox
        checkbox = QCheckBox(description)
        checkbox.setChecked(default_val)
        checkbox.setStyleSheet("color: white; font-size: 10px;")
        
        # Connect checkbox
        def on_state_changed(state):
            value = state == Qt.Checked
            self.params[param_name] = value
            self.effect.params[param_name] = value
            print(f"[{self.title}] {param_name} = {value}")
        
        checkbox.stateChanged.connect(on_state_changed)
        
        layout.addWidget(checkbox)
    
    def process(self, input_data):
        """Process video frame through effect"""
        if input_data is None:
            return None
        
        print(f"[{self.title}] 🔧 process() called, input_data: {type(input_data)}")
        
        # Apply effect
        if hasattr(self.effect, 'process_frame'):
            result = self.effect.process_frame(input_data)
            print(f"[{self.title}]   ✅✅ EFFECT APPLIED! Result: {result.shape if result is not None else None}")
            return result
        elif hasattr(self.effect, 'apply'):
            result = self.effect.apply(input_data)
            print(f"[{self.title}]   ✅✅ EFFECT APPLIED! Result: {result.shape if result is not None else None}")
            return result
        else:
            print(f"[{self.title}]   ❌ Effect has no process_frame or apply method!")
            return input_data


# ============================================================================
# DISTORTION EFFECTS
# ============================================================================

class WaveDistortionControllableNode(ControllableShaderNode):
    """Wave Distortion with controllable parameters"""
    
    def __init__(self):
        from plugins.advanced_glsl_shaders import WaveDistortionShader
        super().__init__("Wave Distortion", WaveDistortionShader)


class SwirlControllableNode(ControllableShaderNode):
    """Swirl with controllable parameters"""
    
    def __init__(self):
        from plugins.advanced_glsl_shaders import SwirlShader
        super().__init__("Swirl", SwirlShader)


class RGBSplitControllableNode(ControllableShaderNode):
    """RGB Split with controllable parameters"""
    
    def __init__(self):
        from plugins.advanced_glsl_shaders import RGBSplitShader
        super().__init__("RGB Split", RGBSplitShader)


class GlitchBlocksControllableNode(ControllableShaderNode):
    """Glitch Blocks with controllable parameters"""
    
    def __init__(self):
        from plugins.advanced_glsl_shaders import GlitchBlocksShader
        super().__init__("Glitch Blocks", GlitchBlocksShader)


# ============================================================================
# COLOR EFFECTS
# ============================================================================

class HueSaturationControllableNode(ControllableShaderNode):
    """Hue/Saturation with controllable parameters"""
    
    def __init__(self):
        from plugins.advanced_glsl_shaders import HueSaturationShader
        super().__init__("Hue/Saturation", HueSaturationShader)


class ColorInvertControllableNode(ControllableShaderNode):
    """Color Invert with controllable parameters"""
    
    def __init__(self):
        from plugins.advanced_glsl_shaders import ColorInvertShader
        super().__init__("Color Invert", ColorInvertShader)


class VignetteControllableNode(ControllableShaderNode):
    """Vignette with controllable parameters"""
    
    def __init__(self):
        from plugins.advanced_glsl_shaders import VignetteShader
        super().__init__("Vignette", VignetteShader)


# ============================================================================
# STYLIZATION EFFECTS
# ============================================================================

class EdgeDetectControllableNode(ControllableShaderNode):
    """Edge Detect with controllable parameters"""
    
    def __init__(self):
        from plugins.advanced_glsl_shaders import EdgeDetectShader
        super().__init__("Edge Detect", EdgeDetectShader)


class PosterizeControllableNode(ControllableShaderNode):
    """Posterize with controllable parameters"""
    
    def __init__(self):
        from plugins.advanced_glsl_shaders import PosterizeShader
        super().__init__("Posterize", PosterizeShader)


class OilPaintControllableNode(ControllableShaderNode):
    """Oil Paint with controllable parameters"""
    
    def __init__(self):
        from plugins.advanced_glsl_shaders import OilPaintShader
        super().__init__("Oil Paint", OilPaintShader)
