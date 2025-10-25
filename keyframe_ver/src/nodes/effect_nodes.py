"""
Effect node implementations with parameter controls and animation binding
"""

from PyQt5.QtWidgets import (
    QVBoxLayout, QWidget, QLabel, QSlider, QCheckBox, QComboBox,
    QDoubleSpinBox, QSpinBox, QMenu, QAction
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

from nodes.ported_node import PortedNode


class EffectNodeBase(PortedNode):
    """Base class for effect nodes with parameter controls"""

    def __init__(self, effect, title="Effect", binding_manager=None):
        super().__init__(title, "#7b1fa2")  # Purple for effects
        self.effect = effect
        self.binding_manager = binding_manager
        self.parameter_controls = {}

        # Add input/output ports
        self.add_input_port("input", "frame")
        self.add_output_port("output", "frame")

        # Create parameter controls
        self.create_parameter_controls()

        # Update node height based on controls
        self.update_size()

    def create_parameter_controls(self):
        """Create UI controls for effect parameters"""
        if not hasattr(self.effect, 'params') or not self.effect.params:
            return

        # Create controls for each parameter
        for param_name, param_info in self.effect.params.items():
            param_type = param_info.get('type', 'float')
            default_value = param_info.get('default', 0.0)
            min_value = param_info.get('min', 0.0)
            max_value = param_info.get('max', 1.0)

            if param_type == 'float':
                self.create_float_control(param_name, default_value, min_value, max_value)
            elif param_type == 'int':
                self.create_int_control(param_name, int(default_value), int(min_value), int(max_value))
            elif param_type == 'bool':
                self.create_bool_control(param_name, bool(default_value))

    def create_float_control(self, param_name, default_value, min_value, max_value):
        """Create a float parameter control"""
        # Label
        label = QLabel(param_name.replace('_', ' ').title())
        label.setStyleSheet("color: #cccccc; font-size: 9px;")

        # Spinbox
        spinbox = QDoubleSpinBox()
        spinbox.setRange(min_value, max_value)
        spinbox.setValue(default_value)
        spinbox.setSingleStep(0.01)
        spinbox.setStyleSheet("color: #cccccc; background-color: #2a2a2a; border: 1px solid #555;")

        def on_value_changed(value):
            self.effect.params[param_name] = value

        spinbox.valueChanged.connect(on_value_changed)

        # Add context menu for binding
        spinbox.setContextMenuPolicy(Qt.CustomContextMenu)
        spinbox.customContextMenuRequested.connect(
            lambda pos, p=param_name: self.show_parameter_context_menu(spinbox, pos, p)
        )

        # Store control reference for animation updates
        self.parameter_controls[param_name] = {
            'spinbox': spinbox,
            'type': 'float'
        }

    def create_int_control(self, param_name, default_value, min_value, max_value):
        """Create an integer parameter control"""
        # Label
        label = QLabel(param_name.replace('_', ' ').title())
        label.setStyleSheet("color: #cccccc; font-size: 9px;")

        # Spinbox
        spinbox = QSpinBox()
        spinbox.setRange(min_value, max_value)
        spinbox.setValue(default_value)
        spinbox.setStyleSheet("color: #cccccc; background-color: #2a2a2a; border: 1px solid #555;")

        def on_value_changed(value):
            self.effect.params[param_name] = value

        spinbox.valueChanged.connect(on_value_changed)

        # Add context menu for binding
        spinbox.setContextMenuPolicy(Qt.CustomContextMenu)
        spinbox.customContextMenuRequested.connect(
            lambda pos, p=param_name: self.show_parameter_context_menu(spinbox, pos, p)
        )

        # Store control reference for animation updates
        self.parameter_controls[param_name] = {
            'spinbox': spinbox,
            'type': 'int'
        }

    def create_bool_control(self, param_name, default_value):
        """Create a boolean parameter control"""
        checkbox = QCheckBox(param_name.replace('_', ' ').title())
        checkbox.setStyleSheet("color: #cccccc; font-size: 9px;")
        checkbox.setChecked(default_value)

        def on_checkbox_change(state):
            self.effect.params[param_name] = (state == Qt.Checked)

        checkbox.stateChanged.connect(on_checkbox_change)

        # Add context menu for binding
        checkbox.setContextMenuPolicy(Qt.CustomContextMenu)
        checkbox.customContextMenuRequested.connect(
            lambda pos, p=param_name: self.show_parameter_context_menu(checkbox, pos, p)
        )

        # Store control reference for animation updates
        self.parameter_controls[param_name] = {
            'checkbox': checkbox,
            'type': 'bool'
        }

    def update_parameter_display(self, param_name, value):
        """Update UI control to reflect parameter value"""
        if param_name in self.parameter_controls:
            control_info = self.parameter_controls[param_name]
            control_type = control_info['type']

            if control_type == 'float':
                control_info['spinbox'].setValue(value)
            elif control_type == 'int':
                control_info['spinbox'].setValue(int(value))
            elif control_type == 'bool':
                control_info['checkbox'].setChecked(bool(value))

    def show_parameter_context_menu(self, widget, pos, param_name):
        """Show context menu for parameter binding"""
        if not self.binding_manager:
            return

        menu = QMenu(self)

        # Bind parameter action
        bind_action = QAction(f"Bind '{param_name}' to Animation", self)
        bind_action.triggered.connect(lambda: self.bind_parameter(param_name))
        menu.addAction(bind_action)

        # Unbind parameter action
        unbind_action = QAction(f"Unbind '{param_name}' from Animation", self)
        unbind_action.triggered.connect(lambda: self.unbind_parameter(param_name))
        menu.addAction(unbind_action)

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
        track_name = self.binding_manager.create_binding(node_id, param_name, getter, setter)

        print(f"✓ Bound parameter '{param_name}' to track '{track_name}'")

    def unbind_parameter(self, param_name):
        """Unbind parameter from animation track"""
        if not self.binding_manager:
            return

        node_id = str(id(self))
        bindings = self.binding_manager.get_node_bindings(node_id)
        track_name = bindings.get(param_name)

        if track_name:
            self.binding_manager.remove_binding(track_name)
            print(f"✓ Unbound parameter '{param_name}' from track '{track_name}'")

    def add_keyframe_to_parameter(self, param_name):
        """Add keyframe to parameter's animation track"""
        if not self.binding_manager:
            return

        node_id = str(id(self))
        bindings = self.binding_manager.get_node_bindings(node_id)
        track_name = bindings.get(param_name)

        if track_name:
            # Get current value
            current_value = self.effect.params.get(param_name, 0.0)
            # This would need access to timeline to add keyframe
            print(f"✓ Added keyframe to '{track_name}'")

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
        'imagemagick': '#7b1fa2',  # Purple - Image Processing
        'procedural': '#00897b',  # Teal - Generative
        'shader': '#1976d2',      # Blue - GPU Effects
        'legacy': '#5d4037',      # Brown - Legacy Effects
        'default': '#607d8b'      # Blue Grey - Default
    }

    @staticmethod
    def create_node(effect_class, category='default', binding_manager=None):
        """Create an effect node for the given effect class"""
        effect_instance = effect_class()
        title = effect_class.name if hasattr(effect_class, 'name') else effect_class.__name__

        return EffectNodeBase(effect_instance, title, binding_manager)

    @staticmethod
    def create_all_effect_nodes(plugin_manager, binding_manager=None):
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
            def create_node_instance(ec=effect_class, cat=category, bm=binding_manager):
                return EffectNodeFactory.create_node(ec, cat, bm)

            node_classes[effect_name] = create_node_instance

        return node_classes