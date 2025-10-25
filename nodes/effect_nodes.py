"""
Individual Effect Nodes - Port-based effect system
Factory system for creating effect-specific nodes
"""

from nodes.ported_node import PortedNode
from nodes.port_types import PortType
from PyQt5.QtWidgets import QLabel, QSlider, QComboBox, QCheckBox, QHBoxLayout, QVBoxLayout, QMenu
from PyQt5.QtCore import Qt
import numpy as np


class EffectNodeBase(PortedNode):
    """Base class for effect nodes with port-based I/O and parameter controls"""
    
    def __init__(self, effect_instance, title, binding_manager=None):
        self.effect = effect_instance
        self.binding_manager = binding_manager
        # Store parameter controls early; setup_ui runs inside PortedNode.__init__
        self.parameter_controls = {}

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
            param_type = self._get_param_type(param_info)
            
            # Create parameter control based on type
            if param_type in ('float', 'int'):
                self.add_slider_parameter(param_name, param_info, param_type)
                param_count += 1
            elif param_type == 'select':
                self.add_dropdown_parameter(param_name, param_info, param_type)
                param_count += 1
            elif param_type == 'bool':
                self.add_checkbox_parameter(param_name, param_info, param_type)
                param_count += 1
                
        # Adjust height based on parameter count
        if param_count > 0:
            self.height = 120 + (param_count * 32)
            self.setFixedSize(self.width, self.height)
    
    def _get_param_type(self, param_info) -> str:
        """Normalize parameter type definitions to lowercase strings."""
        param_type = param_info.get('type', 'float')
        if isinstance(param_type, type):
            if param_type is float:
                return 'float'
            if param_type is int:
                return 'int'
            if param_type is bool:
                return 'bool'
            return param_type.__name__.lower()
        if isinstance(param_type, str):
            return param_type.lower()
        return str(param_type).lower()
            
    def add_slider_parameter(self, param_name, param_info, param_type=None):
        """Add a slider control for numeric parameter"""
        layout = self.get_content_layout()
        if layout is None:
            return
        
        if param_type is None:
            param_type = self._get_param_type(param_info)
        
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
        if param_type == 'int':
            slider.setRange(int(min_val), int(max_val))
            slider.setValue(int(default_val))
        else:
            slider.setRange(0, 1000)
            normalized = (default_val - min_val) / (max_val - min_val) if max_val != min_val else 0
            slider.setValue(int(normalized * 1000))
        
        # Connect slider to effect parameter
        def on_slider_change(value):
            if param_type == 'int':
                actual_value = value
            else:
                actual_value = min_val + (value / 1000.0) * (max_val - min_val)
            
            self.effect.params[param_name] = actual_value
            value_label.setText(f"{actual_value:.2f}" if param_type != 'int' else str(actual_value))
            
        slider.valueChanged.connect(on_slider_change)
        
        # Add context menu for binding
        slider.setContextMenuPolicy(Qt.CustomContextMenu)
        slider.customContextMenuRequested.connect(
            lambda pos, p=param_name: self.show_parameter_context_menu(slider, pos, p)
        )
        
        layout.addWidget(slider)
        
        # Store control references for animation updates
        self.parameter_controls[param_name] = {
            'slider': slider,
            'label': value_label,
            'type': param_type,
            'min': min_val,
            'max': max_val
        }
        
    def add_dropdown_parameter(self, param_name, param_info, param_type='select'):
        """Add a dropdown for selection parameter"""
        layout = self.get_content_layout()
        if layout is None:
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
        
        # Add context menu for binding
        combo.setContextMenuPolicy(Qt.CustomContextMenu)
        combo.customContextMenuRequested.connect(
            lambda pos, p=param_name: self.show_parameter_context_menu(combo, pos, p)
        )
        
        layout.addWidget(combo)
        
        # Store control reference for animation updates
        self.parameter_controls[param_name] = {
            'combo': combo,
            'type': param_type,
            'options': options
        }
        
    def show_parameter_context_menu(self, widget, pos, param_name):
        """Show context menu for parameter binding"""
        if not self.binding_manager:
            return
            
        menu = QMenu(self)
        
        # Check if parameter is already bound
        node_id = str(id(self))
        existing_binding = self.binding_manager.get_node_bindings(node_id).get(param_name)
        
        if existing_binding:
            # Unbind action
            unbind_action = menu.addAction(f"Unbind from '{existing_binding}'")
            unbind_action.triggered.connect(
                lambda: self.unbind_parameter(param_name)
            )
            
            # Add keyframe action
            add_keyframe_action = menu.addAction("Add Keyframe")
            add_keyframe_action.triggered.connect(
                lambda: self.add_keyframe_to_parameter(param_name)
            )
        else:
            # Bind action
            bind_action = menu.addAction("Bind to Animation")
            bind_action.triggered.connect(
                lambda: self.bind_parameter(param_name)
            )
        
        menu.exec_(widget.mapToGlobal(pos))
    
    def bind_parameter(self, param_name):
        """Bind parameter to animation track"""
        if not self.binding_manager:
            return
            
        node_id = str(id(self))
        
        # Create getter and setter functions
        def getter():
            return self.effect.params.get(param_name, 0.0)
            
        def setter(value):
            self.effect.params[param_name] = value
            # Update UI if needed
            self.update_parameter_display(param_name, value)
        
        # Create binding
        display_name = f"{self.title}.{param_name}"
        track_name = self.binding_manager.create_binding(
            node_id,
            param_name,
            getter,
            setter,
            display_name=display_name,
        )
        
        print(f"[Animation] Bound parameter '{param_name}' to track '{track_name}'")
    
    def unbind_parameter(self, param_name):
        """Unbind parameter from animation track"""
        if not self.binding_manager:
            return
            
        node_id = str(id(self))
        bindings = self.binding_manager.get_node_bindings(node_id)
        track_name = bindings.get(param_name)
        
        if track_name:
            self.binding_manager.remove_binding(track_name)
            print(f"[Animation] Unbound parameter '{param_name}' from track '{track_name}'")
    
    def add_keyframe_to_parameter(self, param_name):
        """Add keyframe at current time for parameter"""
        if not self.binding_manager:
            return
            
        node_id = str(id(self))
        bindings = self.binding_manager.get_node_bindings(node_id)
        track_name = bindings.get(param_name)
        
        if track_name:
            self.binding_manager.add_keyframe_to_binding(track_name)
            print(f"[Animation] Added keyframe to '{track_name}'")
    
    def update_parameter_display(self, param_name, value):
        """Update parameter display in UI (called when animation updates parameter)"""
        if param_name not in self.parameter_controls:
            return
            
        controls = self.parameter_controls[param_name]
        param_type = controls['type']
        
        if param_type == 'bool':
            checkbox = controls['checkbox']
            checkbox.blockSignals(True)
            checkbox.setChecked(bool(value))
            checkbox.blockSignals(False)
        elif param_type == 'select':
            combo = controls['combo']
            combo.blockSignals(True)
            combo.setCurrentText(str(value))
            combo.blockSignals(False)
        else:
            # Handle slider parameters
            slider = controls['slider']
            label = controls['label']
            min_val = controls['min']
            max_val = controls['max']
            
            # Update label
            if param_type == 'int':
                label.setText(str(int(value)))
            else:
                label.setText(f"{value:.2f}")
            
            # Update slider (block signals to avoid recursive updates)
            slider.blockSignals(True)
            if param_type == 'int':
                slider.setValue(int(value))
            else:
                # Convert back to slider range
                if max_val != min_val:
                    normalized = (value - min_val) / (max_val - min_val)
                    slider.setValue(int(normalized * 1000))
            slider.blockSignals(False)
        
    def add_checkbox_parameter(self, param_name, param_info, param_type='bool'):
        """Add a checkbox for boolean parameter"""
        layout = self.get_content_layout()
        if layout is None:
            return
        
        checkbox = QCheckBox(param_name.replace('_', ' ').title())
        checkbox.setStyleSheet("color: #cccccc; font-size: 9px;")
        checkbox.setChecked(param_info.get('default', False))
        
        def on_checkbox_change(state):
            self.effect.params[param_name] = (state == Qt.Checked)
            
        checkbox.stateChanged.connect(on_checkbox_change)
        
        # Add context menu for binding
        checkbox.setContextMenuPolicy(Qt.CustomContextMenu)
        checkbox.customContextMenuRequested.connect(
            lambda pos, p=param_name: self.show_parameter_context_menu(checkbox, pos, p)
        )
        
        layout.addWidget(checkbox)
        
        # Store control reference for animation updates
        self.parameter_controls[param_name] = {
            'checkbox': checkbox,
            'type': param_type
        }
        
    def process(self, input_data):
        """Process frame through effect"""
        if input_data is None:
            return None
        try:
            return self.effect.process_frame(input_data)
        except (AttributeError, TypeError) as e:
            # Specific exceptions for missing process_frame or wrong types
            print(f"[{self.title}] WARNING: Error processing frame: {e}")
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
    def create_node(effect_class, binding_manager=None):
        """Create an effect node for the given effect class"""
        effect_instance = effect_class()
        title = effect_class.name if hasattr(effect_class, 'name') else effect_class.__name__
        
        # Create node instance (category currently unused for behavior)
        return EffectNodeBase(effect_instance, title, binding_manager)
    
    @staticmethod
    def create_all_effect_nodes(plugin_manager, binding_manager=None):
        """Create node classes for all registered effects"""
        node_classes = {}
        effect_classes = plugin_manager.get_effect_classes()
        
        for effect_name, effect_class in effect_classes.items():
            # Create node class factory
            def create_node_instance(ec=effect_class, bm=binding_manager):
                return EffectNodeFactory.create_node(ec, bm)
            
            node_classes[effect_name] = create_node_instance
            
        return node_classes
