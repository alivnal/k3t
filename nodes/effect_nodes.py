"""
Individual Effect Nodes - Port-based effect system
Factory system for creating effect-specific nodes
"""

from nodes.ported_node import PortedNode
from nodes.port_types import PortType
from PyQt5.QtWidgets import QLabel, QSlider, QComboBox, QCheckBox, QHBoxLayout, QVBoxLayout
from PyQt5.QtCore import Qt
import numpy as np


class EffectNodeBase(PortedNode):
    """Base class for effect nodes with port-based I/O and parameter controls"""
    
    def __init__(self, effect_instance, title):
        self.effect = effect_instance
        
        super().__init__(title)
        
        # Compatibility attributes
        self.has_input = True
        self.has_output = True
        
        self.width = 280
        self.height = 120  # Base height, will expand with parameters
        self.setFixedSize(self.width, self.height)
    
    def setup_ports(self):
        """Setup input and output ports"""
        self.add_input("in", PortType.VIDEO, "Input")
        self.add_output("out", PortType.VIDEO, "Output")
    
    def setup_ui(self):
        """Setup UI with parameter controls"""
        super().setup_ui()
        self.create_parameter_controls()
        
    def create_parameter_controls(self):
        """Create UI controls for effect parameters"""
        if not hasattr(self.effect, 'parameters'):
            return
            
        param_count = 0
        for param_name, param_info in self.effect.parameters.items():
            param_type = param_info.get('type', 'float')
            
            # Create parameter control based on type
            if param_type == 'float' or param_type == 'int':
                self.add_slider_parameter(param_name, param_info)
                param_count += 1
            elif param_type == 'select':
                self.add_dropdown_parameter(param_name, param_info)
                param_count += 1
            elif param_type == 'bool':
                self.add_checkbox_parameter(param_name, param_info)
                param_count += 1
                
        # Adjust height based on parameter count
        if param_count > 0:
            self.height = 120 + (param_count * 32)
            self.setFixedSize(self.width, self.height)
            
    def add_slider_parameter(self, param_name, param_info):
        """Add a slider control for numeric parameter"""
        layout = self.findChild(QVBoxLayout)
        if not layout:
            return
        
        # Parameter label row
        label_layout = QHBoxLayout()
        label_layout.setContentsMargins(0, 0, 0, 0)
        
        name_label = QLabel(param_name.replace('_', ' ').title())
        name_label.setStyleSheet("color: #cccccc; font-size: 9px;")
        label_layout.addWidget(name_label)
        
        value_label = QLabel(str(param_info.get('default', 0.0)))
        value_label.setStyleSheet("color: #4fc3f7; font-size: 9px; font-weight: bold;")
        value_label.setAlignment(Qt.AlignRight)
        label_layout.addWidget(value_label)
        
        layout.addLayout(label_layout)
        
        # Slider
        slider = QSlider(Qt.Horizontal)
        min_val = param_info.get('min', 0.0)
        max_val = param_info.get('max', 1.0)
        default_val = param_info.get('default', 0.0)
        
        # Convert to integer range for slider
        if param_info.get('type') == 'int':
            slider.setRange(int(min_val), int(max_val))
            slider.setValue(int(default_val))
        else:
            slider.setRange(0, 1000)
            normalized = (default_val - min_val) / (max_val - min_val) if max_val != min_val else 0
            slider.setValue(int(normalized * 1000))
        
        # Connect slider to effect parameter
        def on_slider_change(value):
            if param_info.get('type') == 'int':
                actual_value = value
            else:
                actual_value = min_val + (value / 1000.0) * (max_val - min_val)
            
            self.effect.params[param_name] = actual_value
            value_label.setText(f"{actual_value:.2f}" if param_info.get('type') != 'int' else str(actual_value))
            
        slider.valueChanged.connect(on_slider_change)
        layout.addWidget(slider)
        
    def add_dropdown_parameter(self, param_name, param_info):
        """Add a dropdown for selection parameter"""
        layout = self.findChild(QVBoxLayout)
        if not layout:
            return
        
        label = QLabel(param_name.replace('_', ' ').title())
        label.setStyleSheet("color: #cccccc; font-size: 9px;")
        layout.addWidget(label)
        
        combo = QComboBox()
        options = param_info.get('options', [])
        for option in options:
            combo.addItem(str(option))
            
        default_val = param_info.get('default')
        if default_val and default_val in options:
            combo.setCurrentText(str(default_val))
            
        def on_combo_change(text):
            self.effect.params[param_name] = text
            
        combo.currentTextChanged.connect(on_combo_change)
        layout.addWidget(combo)
        
    def add_checkbox_parameter(self, param_name, param_info):
        """Add a checkbox for boolean parameter"""
        layout = self.findChild(QVBoxLayout)
        if not layout:
            return
        
        checkbox = QCheckBox(param_name.replace('_', ' ').title())
        checkbox.setStyleSheet("color: #cccccc; font-size: 9px;")
        checkbox.setChecked(param_info.get('default', False))
        
        def on_checkbox_change(state):
            self.effect.params[param_name] = (state == Qt.Checked)
            
        checkbox.stateChanged.connect(on_checkbox_change)
        layout.addWidget(checkbox)
        
    def process(self, input_data):
        """Process frame through effect"""
        if input_data is None:
            return None
        try:
            return self.effect.process_frame(input_data)
        except Exception as e:
            print(f"[{self.title}] ⚠️ Error processing frame: {e}")
            return input_data  # Return original frame on error


class EffectNodeFactory:
    """Factory for creating effect nodes with appropriate colors"""
    
    # Category colors (Blender-inspired)
    COLORS = {
        'opencv': '#d84315',      # Deep Orange - Computer Vision
        'imagemagick': '#7b1fa2', # Purple - Image Processing
        'procedural': '#00897b',  # Teal - Generative
        'shader': '#1976d2',      # Blue - GPU Effects
        'legacy': '#5d4037',      # Brown - Legacy Effects
        'default': '#607d8b'      # Blue Grey - Default
    }
    
    @staticmethod
    def create_node(effect_class, category='default'):
        """Create an effect node for the given effect class"""
        effect_instance = effect_class()
        title = effect_class.name if hasattr(effect_class, 'name') else effect_class.__name__
        
        return EffectNodeBase(effect_instance, title)
    
    @staticmethod
    def create_all_effect_nodes(plugin_manager):
        """Create node classes for all registered effects"""
        node_classes = {}
        effect_classes = plugin_manager.get_effect_classes()
        
        for effect_name, effect_class in effect_classes.items():
            # Determine category based on class module or name
            category = 'default'
            if hasattr(effect_class, '__module__'):
                module = effect_class.__module__
                if 'opencv' in module:
                    category = 'opencv'
                elif 'imagemagick' in module:
                    category = 'imagemagick'
                elif 'procedural' in module:
                    category = 'procedural'
                elif 'gpu_effects' in module:
                    category = 'shader'
                elif 'legacy_effects' in module:
                    category = 'legacy'
            
            # Create node class
            def create_node_instance(ec=effect_class, cat=category):
                return EffectNodeFactory.create_node(ec, cat)
            
            node_classes[effect_name] = create_node_instance
            
        return node_classes
