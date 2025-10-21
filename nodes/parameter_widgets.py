"""
Parameter control widgets for nodes
Reusable UI components for node parameters
"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider, QDoubleSpinBox, QCheckBox
from PyQt5.QtCore import Qt, pyqtSignal


class ParameterWidget(QWidget):
    """Base class for parameter widgets"""
    
    valueChanged = pyqtSignal(object)  # Emits when value changes
    
    def __init__(self, name: str, label: str = None):
        super().__init__()
        self.name = name
        self.label = label or name
        self.setup_ui()
    
    def setup_ui(self):
        """Setup UI (override in subclasses)"""
        pass
    
    def get_value(self):
        """Get current value"""
        raise NotImplementedError
    
    def set_value(self, value):
        """Set value"""
        raise NotImplementedError


class FloatSliderWidget(ParameterWidget):
    """Float parameter with slider"""
    
    def __init__(self, name: str, label: str = None, min_val: float = 0.0, 
                 max_val: float = 1.0, default: float = 0.5, decimals: int = 2):
        self.min_val = min_val
        self.max_val = max_val
        self.default_val = default
        self.decimals = decimals
        self.current_value = default
        super().__init__(name, label)
    
    def setup_ui(self):
        """Setup slider UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(2)
        
        # Label
        self.label_widget = QLabel(f"{self.label}: {self.default_val:.{self.decimals}f}")
        self.label_widget.setStyleSheet("color: white; font-size: 10px;")
        layout.addWidget(self.label_widget)
        
        # Slider
        self.slider = QSlider(Qt.Horizontal)
        steps = int((self.max_val - self.min_val) * (10 ** self.decimals))
        self.slider.setRange(0, steps)
        default_pos = int((self.default_val - self.min_val) * (10 ** self.decimals))
        self.slider.setValue(default_pos)
        self.slider.valueChanged.connect(self._on_slider_changed)
        layout.addWidget(self.slider)
    
    def _on_slider_changed(self, value: int):
        """Handle slider change"""
        self.current_value = self.min_val + (value / (10 ** self.decimals))
        self.label_widget.setText(f"{self.label}: {self.current_value:.{self.decimals}f}")
        self.valueChanged.emit(self.current_value)
    
    def get_value(self):
        return self.current_value
    
    def set_value(self, value: float):
        self.current_value = value
        pos = int((value - self.min_val) * (10 ** self.decimals))
        self.slider.setValue(pos)


class IntSliderWidget(ParameterWidget):
    """Integer parameter with slider"""
    
    def __init__(self, name: str, label: str = None, min_val: int = 0, 
                 max_val: int = 100, default: int = 50):
        self.min_val = min_val
        self.max_val = max_val
        self.default_val = default
        self.current_value = default
        super().__init__(name, label)
    
    def setup_ui(self):
        """Setup slider UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(2)
        
        # Label
        self.label_widget = QLabel(f"{self.label}: {self.default_val}")
        self.label_widget.setStyleSheet("color: white; font-size: 10px;")
        layout.addWidget(self.label_widget)
        
        # Slider
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(self.min_val, self.max_val)
        self.slider.setValue(self.default_val)
        self.slider.valueChanged.connect(self._on_slider_changed)
        layout.addWidget(self.slider)
    
    def _on_slider_changed(self, value: int):
        """Handle slider change"""
        self.current_value = value
        self.label_widget.setText(f"{self.label}: {value}")
        self.valueChanged.emit(value)
    
    def get_value(self):
        return self.current_value
    
    def set_value(self, value: int):
        self.current_value = value
        self.slider.setValue(value)


class BoolCheckboxWidget(ParameterWidget):
    """Boolean parameter with checkbox"""
    
    def __init__(self, name: str, label: str = None, default: bool = False):
        self.default_val = default
        self.current_value = default
        super().__init__(name, label)
    
    def setup_ui(self):
        """Setup checkbox UI"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        
        self.checkbox = QCheckBox(self.label)
        self.checkbox.setChecked(self.default_val)
        self.checkbox.setStyleSheet("color: white; font-size: 10px;")
        self.checkbox.stateChanged.connect(self._on_checkbox_changed)
        layout.addWidget(self.checkbox)
    
    def _on_checkbox_changed(self, state: int):
        """Handle checkbox change"""
        self.current_value = (state == Qt.Checked)
        self.valueChanged.emit(self.current_value)
    
    def get_value(self):
        return self.current_value
    
    def set_value(self, value: bool):
        self.current_value = value
        self.checkbox.setChecked(value)


class ParameterPanel(QWidget):
    """Panel to hold multiple parameter widgets"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parameters = {}
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(4, 4, 4, 4)
        self.layout.setSpacing(4)
        self.layout.addStretch()
    
    def add_float_slider(self, name: str, label: str = None, min_val: float = 0.0,
                        max_val: float = 1.0, default: float = 0.5, decimals: int = 2,
                        callback=None):
        """Add float slider parameter"""
        widget = FloatSliderWidget(name, label, min_val, max_val, default, decimals)
        if callback:
            widget.valueChanged.connect(callback)
        
        self.layout.insertWidget(self.layout.count() - 1, widget)
        self.parameters[name] = widget
        return widget
    
    def add_int_slider(self, name: str, label: str = None, min_val: int = 0,
                      max_val: int = 100, default: int = 50, callback=None):
        """Add integer slider parameter"""
        widget = IntSliderWidget(name, label, min_val, max_val, default)
        if callback:
            widget.valueChanged.connect(callback)
        
        self.layout.insertWidget(self.layout.count() - 1, widget)
        self.parameters[name] = widget
        return widget
    
    def add_bool_checkbox(self, name: str, label: str = None, default: bool = False,
                         callback=None):
        """Add boolean checkbox parameter"""
        widget = BoolCheckboxWidget(name, label, default)
        if callback:
            widget.valueChanged.connect(callback)
        
        self.layout.insertWidget(self.layout.count() - 1, widget)
        self.parameters[name] = widget
        return widget
    
    def get_value(self, name: str):
        """Get parameter value by name"""
        if name in self.parameters:
            return self.parameters[name].get_value()
        return None
    
    def set_value(self, name: str, value):
        """Set parameter value by name"""
        if name in self.parameters:
            self.parameters[name].set_value(value)
    
    def get_all_values(self) -> dict:
        """Get all parameter values as dict"""
        return {name: widget.get_value() for name, widget in self.parameters.items()}
