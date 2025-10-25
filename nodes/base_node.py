"""Base node class for all node types"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QFrame
from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import QPainter, QPen, QColor, QBrush


class BaseNode(QWidget):
    """Base class for all node types"""
    
    def __init__(self, title="Node", color="#4a90e2"):
        super().__init__()
        self.title = title
        self.color = color  # Header color
        self.x = 0
        self.y = 0
        self.width = 220
        self.height = 120
        self.has_input = False
        self.has_output = False
        self.parent_widget = None
        self.is_selected = False
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup node UI - Blender-style"""
        self.setFixedSize(self.width, self.height)
        self.update_style()
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Header (title bar)
        self.header = QLabel(self.title)
        self.header.setAlignment(Qt.AlignCenter)
        self.header.setStyleSheet(f"""
            background-color: {self.color};
            color: white;
            font-weight: bold;
            font-size: 11px;
            padding: 8px;
            border: none;
            border-top-left-radius: 6px;
            border-top-right-radius: 6px;
        """)
        layout.addWidget(self.header)
        
        # Content area (for child widgets)
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(8, 6, 8, 6)
        self.content_layout.setSpacing(4)
        layout.addWidget(self.content_widget)
        
        layout.addStretch()
        
    def update_style(self):
        """Update node style based on state"""
        if self.is_selected:
            border_color = "#007acc"
            border_width = 3
        else:
            border_color = "#3e3e42"
            border_width = 2
            
        self.setStyleSheet(f"""
            QWidget {{
                background-color: #2d2d30;
                border: {border_width}px solid {border_color};
                border-radius: 6px;
            }}
            QLabel {{
                color: #cccccc;
                font-size: 10px;
                background-color: transparent;
                border: none;
            }}
            QPushButton {{
                background-color: #3c3c3c;
                color: #d4d4d4;
                border: 1px solid #555555;
                border-radius: 3px;
                padding: 4px 8px;
                font-size: 10px;
            }}
            QPushButton:hover {{
                background-color: #505050;
            }}
            QPushButton:pressed {{
                background-color: #2a2a2a;
            }}
            QSlider::groove:horizontal {{
                background-color: #3e3e42;
                height: 4px;
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background-color: {self.color};
                width: 12px;
                height: 12px;
                margin: -4px 0;
                border-radius: 6px;
            }}
            QComboBox {{
                background-color: #3c3c3c;
                color: #d4d4d4;
                border: 1px solid #555555;
                border-radius: 3px;
                padding: 3px 6px;
                font-size: 10px;
            }}
        """)
    
    def get_content_layout(self):
        """Return content layout for adding widgets"""
        return self.content_layout
        
    def set_position(self, x, y):
        """Set node position"""
        self.x = x
        self.y = y
        self.move(int(x), int(y))
        
    def set_parent_widget(self, parent):
        """Set parent widget"""
        self.parent_widget = parent
        self.setParent(parent)
        
    def get_input_port_pos(self):
        """Get input port position in parent coordinates"""
        return QPointF(self.x, self.y + self.height / 2)
        
    def get_output_port_pos(self):
        """Get output port position in parent coordinates"""
        return QPointF(self.x + self.width, self.y + self.height / 2)
        
    def paintEvent(self, event):
        """Draw input/output ports with zoom scaling"""
        # Draw the base widget first
        super().paintEvent(event)
        
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Apply zoom scaling if parent has zoom
        if hasattr(self, 'parent_widget') and hasattr(self.parent_widget, 'zoom_level'):
            scale_factor = self.parent_widget.zoom_level
            painter.scale(scale_factor, scale_factor)
            # Adjust pen width for zoom
            pen_width = max(1, int(2 / scale_factor))  # Thinner lines when zoomed in
            painter.setPen(QPen(Qt.white, pen_width))
        else:
            painter.setPen(QPen(Qt.white, 2))
        
        # Draw input port
        if self.has_input:
            painter.setBrush(QBrush(QColor(100, 150, 255)))
            port_radius = max(3, int(6 / (getattr(self.parent_widget, 'zoom_level', 1.0) ** 0.5)))
            painter.drawEllipse(-port_radius, int(self.height / 2) - port_radius, 
                              port_radius * 2, port_radius * 2)
            
        # Draw output port
        if self.has_output:
            painter.setBrush(QBrush(QColor(100, 255, 150)))
            port_radius = max(3, int(6 / (getattr(self.parent_widget, 'zoom_level', 1.0) ** 0.5)))
            painter.drawEllipse(self.width - port_radius, int(self.height / 2) - port_radius, 
                              port_radius * 2, port_radius * 2)
            
    def process(self, input_data):
        """Process data through node (override in subclasses)"""
        # Default: pass through unchanged
        return input_data
