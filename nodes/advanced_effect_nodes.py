"""
Advanced Effect Nodes - Integration of OpenCV, Procedural, and ImageMagick Effects
Comprehensive node wrappers for v1.3.0 advanced effects
"""

from nodes.base_node import BaseNode
from PyQt5.QtWidgets import QVBoxLayout, QLabel, QSlider, QComboBox, QCheckBox, QLineEdit, QGroupBox
from PyQt5.QtCore import Qt
import importlib


class AdvancedEffectNode(BaseNode):
    """Base node for advanced effects with dynamic parameter UI"""
    
    def __init__(self, effect_class, title=None):
        self.effect_class = effect_class
        self.effect_instance = effect_class()
        
        super().__init__(title or effect_class.name)
        self.has_input = True
        self.has_output = True
        
        self.width = 320
        self.height = self._calculate_height()
        self.setFixedSize(self.width, self.height)
        
        self._build_parameter_ui()
        
        print(f"[{self.title}] Created with {len(self.effect_instance.parameters)} parameters")
    
    def _calculate_height(self):
        """Calculate node height based on parameter count"""
        base_height = 80
        param_count = len(self.effect_instance.parameters)
        
        if param_count <= 3:
            return 180
        elif param_count <= 6:
            return 260
        elif param_count <= 10:
            return 380
        else:
            return min(600, base_height + param_count * 35)
    
    def _build_parameter_ui(self):
        """Build UI controls for all effect parameters"""
        layout = self.layout()
        
        # Scrollable parameter area
        param_group = QGroupBox("Parameters")
        param_layout = QVBoxLayout()
        param_group.setLayout(param_layout)
        
        self.param_widgets = {}
        
        for param_name, param_info in self.effect_instance.parameters.items():
            param_type = param_info.get('type', 'float')
            label_text = param_info.get('label', param_name)
            
            # Create label
            label = QLabel(f"{label_text}:")
            label.setStyleSheet("color: #aaa; font-size: 9px; border: none;")
            param_layout.addWidget(label)
            
            # Create appropriate widget based on type
            if param_type == 'float' or param_type == 'int':
                self._add_slider_control(param_layout, param_name, param_info)
            
            elif param_type == 'bool':
                self._add_checkbox_control(param_layout, param_name, param_info)
            
            elif param_type == 'choice':
                self._add_dropdown_control(param_layout, param_name, param_info)
            
            elif param_type == 'string':
                self._add_text_control(param_layout, param_name, param_info)
        
        layout.insertWidget(1, param_group)
    
    def _add_slider_control(self, layout, param_name, param_info):
        """Add slider for numeric parameters"""
        slider = QSlider(Qt.Horizontal)
        
        min_val = param_info.get('min', 0.0)
        max_val = param_info.get('max', 1.0)
        default = param_info.get('default', min_val)
        
        # Scale to integer range for slider
        slider.setMinimum(0)
        slider.setMaximum(1000)
        
        # Calculate initial position
        if max_val != min_val:
            initial_pos = int((default - min_val) / (max_val - min_val) * 1000)
        else:
            initial_pos = 0
        
        slider.setValue(initial_pos)
        slider.setStyleSheet("""
            QSlider::groove:horizontal {
                background: #2a2a2a;
                height: 6px;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #4a9eff;
                width: 12px;
                margin: -3px 0;
                border-radius: 6px;
            }
        """)
        
        # Value label
        value_label = QLabel(f"{default:.2f}" if param_info.get('type') == 'float' else f"{int(default)}")
        value_label.setStyleSheet("color: #4a9eff; font-size: 9px; border: none;")
        value_label.setFixedWidth(60)
        
        # Connect slider to update effect parameter
        def update_param(value):
            # Convert slider position to actual value
            ratio = value / 1000.0
            actual_value = min_val + ratio * (max_val - min_val)
            
            if param_info.get('type') == 'int':
                actual_value = int(actual_value)
                value_label.setText(f"{actual_value}")
            else:
                value_label.setText(f"{actual_value:.2f}")
            
            self.effect_instance.params[param_name] = actual_value
        
        slider.valueChanged.connect(update_param)
        
        # Add to layout
        layout.addWidget(slider)
        layout.addWidget(value_label)
        
        self.param_widgets[param_name] = {'slider': slider, 'label': value_label}
    
    def _add_checkbox_control(self, layout, param_name, param_info):
        """Add checkbox for boolean parameters"""
        checkbox = QCheckBox()
        checkbox.setChecked(param_info.get('default', False))
        checkbox.setStyleSheet("""
            QCheckBox {
                color: #aaa;
                font-size: 9px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border: 1px solid #4a9eff;
                background: #2a2a2a;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                background: #4a9eff;
            }
        """)
        
        def update_param(state):
            self.effect_instance.params[param_name] = (state == Qt.Checked)
        
        checkbox.stateChanged.connect(update_param)
        layout.addWidget(checkbox)
        
        self.param_widgets[param_name] = checkbox
    
    def _add_dropdown_control(self, layout, param_name, param_info):
        """Add dropdown for choice parameters"""
        combo = QComboBox()
        choices = param_info.get('choices', [])
        combo.addItems(choices)
        
        default = param_info.get('default', choices[0] if choices else '')
        if default in choices:
            combo.setCurrentText(default)
        
        combo.setStyleSheet("""
            QComboBox {
                background: #2a2a2a;
                color: #aaa;
                border: 1px solid #4a9eff;
                padding: 3px;
                font-size: 9px;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 4px solid #4a9eff;
            }
        """)
        
        def update_param(text):
            self.effect_instance.params[param_name] = text
        
        combo.currentTextChanged.connect(update_param)
        layout.addWidget(combo)
        
        self.param_widgets[param_name] = combo
    
    def _add_text_control(self, layout, param_name, param_info):
        """Add text input for string parameters"""
        line_edit = QLineEdit()
        line_edit.setText(param_info.get('default', ''))
        line_edit.setStyleSheet("""
            QLineEdit {
                background: #2a2a2a;
                color: #aaa;
                border: 1px solid #4a9eff;
                padding: 3px;
                font-size: 9px;
            }
        """)
        
        def update_param(text):
            self.effect_instance.params[param_name] = text
        
        line_edit.textChanged.connect(update_param)
        layout.addWidget(line_edit)
        
        self.param_widgets[param_name] = line_edit
    
    def process(self, input_frame):
        """Process frame through effect"""
        if input_frame is None:
            return None
        
        try:
            return self.effect_instance.process_frame(input_frame, -1)
        except Exception as e:
            print(f"[{self.title}] Error: {e}")
            return input_frame


# ============================================================================
# OPENCV EFFECT NODES
# ============================================================================

def create_opencv_nodes():
    """Factory function to create all OpenCV effect nodes"""
    try:
        from plugins.opencv_advanced_effects import (
            CannyEdgeEffect, MorphologicalEffect, BilateralFilterEffect,
            MedianBlurEffect, ColorSpaceEffect, PerspectiveWarpEffect, OpticalFlowEffect
        )
        
        return [
            type('CannyEdgeNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, CannyEdgeEffect)
            }),
            type('MorphologyNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, MorphologicalEffect)
            }),
            type('BilateralFilterNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, BilateralFilterEffect)
            }),
            type('MedianBlurNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, MedianBlurEffect)
            }),
            type('ColorSpaceNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, ColorSpaceEffect)
            }),
            type('PerspectiveWarpNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, PerspectiveWarpEffect)
            }),
            type('OpticalFlowNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, OpticalFlowEffect)
            })
        ]
    except ImportError as e:
        print(f"[OpenCV Nodes] Import error: {e}")
        return []


# ============================================================================
# PROCEDURAL EFFECT NODES
# ============================================================================

def create_procedural_nodes():
    """Factory function to create all procedural effect nodes"""
    try:
        from plugins.procedural_effects import (
            PerlinNoiseEffect, VoronoiEffect, MandelbrotEffect, JuliaSetEffect,
            CheckerboardEffect, WaveformEffect, LensDistortionEffect, TwirlEffect, RippleEffect
        )
        
        return [
            type('PerlinNoiseNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, PerlinNoiseEffect)
            }),
            type('VoronoiNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, VoronoiEffect)
            }),
            type('MandelbrotNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, MandelbrotEffect)
            }),
            type('JuliaSetNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, JuliaSetEffect)
            }),
            type('CheckerboardNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, CheckerboardEffect)
            }),
            type('WaveformNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, WaveformEffect)
            }),
            type('LensDistortionNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, LensDistortionEffect)
            }),
            type('TwirlNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, TwirlEffect)
            }),
            type('RippleNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, RippleEffect)
            })
        ]
    except ImportError as e:
        print(f"[Procedural Nodes] Import error: {e}")
        return []


# ============================================================================
# IMAGEMAGICK EFFECT NODES
# ============================================================================

def create_imagemagick_nodes():
    """Factory function to create all ImageMagick effect nodes"""
    try:
        from plugins.imagemagick_effects import (
            ColorGradingEffect, LUTEffect, ToneMappingEffect,
            OilPaintingEffect, CharcoalEffect, SketchEffect, PosterizeEffect,
            VignetteEffect, TextOverlayEffect, PolaroidEffect,
            ImplodeEffect, WaveDistortionEffect, SwirlEffect
        )
        
        return [
            type('ColorGradingNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, ColorGradingEffect)
            }),
            type('LUTNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, LUTEffect)
            }),
            type('ToneMappingNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, ToneMappingEffect)
            }),
            type('OilPaintingNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, OilPaintingEffect)
            }),
            type('CharcoalNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, CharcoalEffect)
            }),
            type('SketchNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, SketchEffect)
            }),
            type('PosterizeNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, PosterizeEffect)
            }),
            type('VignetteNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, VignetteEffect)
            }),
            type('TextOverlayNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, TextOverlayEffect)
            }),
            type('PolaroidNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, PolaroidEffect)
            }),
            type('ImplodeNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, ImplodeEffect)
            }),
            type('WaveDistortionNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, WaveDistortionEffect)
            }),
            type('SwirlMagickNode', (AdvancedEffectNode,), {
                '__init__': lambda self: AdvancedEffectNode.__init__(self, SwirlEffect)
            })
        ]
    except ImportError as e:
        print(f"[ImageMagick Nodes] Import error: {e}")
        return []


# ============================================================================
# REGISTRY
# ============================================================================

def get_all_advanced_nodes():
    """Get all advanced effect node classes"""
    nodes = []
    
    opencv_nodes = create_opencv_nodes()
    if opencv_nodes:
        nodes.extend(opencv_nodes)
        print(f"[Advanced Nodes] Loaded {len(opencv_nodes)} OpenCV nodes")
    
    procedural_nodes = create_procedural_nodes()
    if procedural_nodes:
        nodes.extend(procedural_nodes)
        print(f"[Advanced Nodes] Loaded {len(procedural_nodes)} Procedural nodes")
    
    imagemagick_nodes = create_imagemagick_nodes()
    if imagemagick_nodes:
        nodes.extend(imagemagick_nodes)
        print(f"[Advanced Nodes] Loaded {len(imagemagick_nodes)} ImageMagick nodes")
    
    print(f"[Advanced Nodes] Total: {len(nodes)} advanced effect nodes available")
    return nodes


__all__ = [
    'AdvancedEffectNode',
    'get_all_advanced_nodes',
    'create_opencv_nodes',
    'create_procedural_nodes',
    'create_imagemagick_nodes'
]
