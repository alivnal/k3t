"""Shader effect node - applies plugin-based effects to video"""

from PyQt5.QtWidgets import QPushButton, QLabel, QComboBox, QSlider, QVBoxLayout
from PyQt5.QtCore import Qt
from nodes.base_node import BaseNode
import numpy as np


class ShaderEffectNode(BaseNode):
    """Node for applying shader effects using plugin system"""
    
    def __init__(self, plugin_manager=None):
        super().__init__("Shader Effect")
        self.plugin_manager = plugin_manager
        self.has_input = True
        self.has_output = True
        self.height = 220
        self.setFixedHeight(self.height)
        self.current_effect = None
        self.effect_instances = {}
        self.add_controls()
        
    def add_controls(self):
        """Add shader effect controls"""
        layout = self.layout()
        
        # Effect selector
        self.effect_combo = QComboBox()
        
        # Add effects from plugin manager
        if self.plugin_manager:
            effect_classes = self.plugin_manager.get_effect_classes()
            for effect_name in sorted(effect_classes.keys()):
                self.effect_combo.addItem(effect_name)
                # Create instance
                self.effect_instances[effect_name] = effect_classes[effect_name]()
        
        self.effect_combo.currentTextChanged.connect(self.on_effect_changed)
        layout.insertWidget(1, self.effect_combo)
        
        # Parameter container
        self.param_container = QLabel("Parameters will appear here")
        self.param_container.setStyleSheet("color: #888; font-size: 9px; border: none; padding: 5px;")
        self.param_container.setWordWrap(True)
        layout.insertWidget(2, self.param_container)
        
        # Intensity slider (for backward compatibility)
        intensity_label = QLabel("Intensity")
        intensity_label.setStyleSheet("color: #aaa; font-size: 10px; border: none;")
        layout.insertWidget(3, intensity_label)
        
        self.intensity_slider = QSlider(Qt.Horizontal)
        self.intensity_slider.setMinimum(0)
        self.intensity_slider.setMaximum(100)
        self.intensity_slider.setValue(100)
        self.intensity_slider.valueChanged.connect(self.on_intensity_changed)
        layout.insertWidget(4, self.intensity_slider)
        
        # Select first effect
        if self.effect_combo.count() > 0:
            self.on_effect_changed(self.effect_combo.currentText())
        
    def on_effect_changed(self, effect_name):
        """Handle effect selection change"""
        if effect_name in self.effect_instances:
            self.current_effect = self.effect_instances[effect_name]
            print(f"[ShaderEffect] Changed to: {effect_name}")
            
            # Show parameter info
            if self.current_effect.parameters:
                param_text = "Parameters:\n"
                for param_name, param_def in self.current_effect.parameters.items():
                    param_text += f"• {param_def.get('description', param_name)}\n"
                self.param_container.setText(param_text)
            else:
                self.param_container.setText("No parameters")
        
    def on_intensity_changed(self, value):
        """Handle intensity slider change - try to apply to current effect"""
        if self.current_effect and "intensity" in self.current_effect.parameters:
            # Map slider value (0-100) to parameter range
            param_def = self.current_effect.parameters["intensity"]
            param_type = param_def.get("type", float)
            param_min = param_def.get("min", 0)
            param_max = param_def.get("max", 100)
            
            if param_type == int:
                mapped_value = int(param_min + (value / 100.0) * (param_max - param_min))
            else:
                mapped_value = param_min + (value / 100.0) * (param_max - param_min)
            self.current_effect.set_parameter("intensity", mapped_value)
            
    def process(self, input_data):
        """Process input frame with effect plugin"""
        if input_data is None:
            print(f"[ShaderEffect] Received None input")
            return None
        if self.current_effect is None:
            print(f"[ShaderEffect] No effect selected!")
            return input_data
        
        # Process frame through effect
        result = self.current_effect.process_frame(input_data)
        return result

