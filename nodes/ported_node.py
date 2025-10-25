"""Enhanced base node with port system (Material Maker style)"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QSizePolicy, QLayout
from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import QPainter, QPen, QBrush
try:
    from PyQt5.QtGui import QColor
except ImportError:
    from PyQt5.QtCore import QColor

from nodes.port_types import Port, PortDefinition, PortType


class PortedNode(QWidget):
    """Base class for nodes with explicit input/output ports"""
    
    def __init__(self, title="Node"):
        super().__init__()
        self.title = title
        self.x = 0
        self.y = 0
        self.width = 200
        self.height = 100
        self.parent_widget = None
        
        # Port system (Material Maker style)
        self.input_ports = []   # List of Port objects
        self.output_ports = []  # List of Port objects
        
        self.setup_ui()
        self.setup_ports()
        
    def setup_ui(self):
        """Setup node UI"""
        self.setMinimumSize(self.width, self.height)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.setStyleSheet("""
            QWidget {
                background-color: #2a2a2a;
                border: 2px solid #4a4a4a;
                border-radius: 8px;
            }
            QLabel {
                color: white;
                font-weight: bold;
                border: none;
                font-size: 11px;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        layout.setSizeConstraint(QLayout.SetMinimumSize)

        # Title
        title_label = QLabel(self.title)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        self.content_widget = QWidget(self)
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(4, 4, 4, 4)
        self.content_layout.setSpacing(6)
        layout.addWidget(self.content_widget)

        layout.addStretch()
        
    def setup_ports(self):
        """Setup ports (override in subclasses)"""
        # Example:
        # self.add_input("in", PortType.RGBA, "Input")
        # self.add_output("out", PortType.RGBA, "Output")
        pass
    
    def get_input_defs(self):
        """Get input port definitions (Material Maker style)"""
        return [p.definition for p in self.input_ports]
    
    def get_output_defs(self):
        """Get output port definitions (Material Maker style)"""
        return [p.definition for p in self.output_ports]
    
    def add_input(self, name: str, port_type: str, label: str = None, description: str = None):
        """Add input port"""
        definition = PortDefinition(name, port_type, label, description)
        port = Port(self, definition, is_input=True, index=len(self.input_ports))
        self.input_ports.append(port)
        self.adjust_height()
        return port
    
    def add_output(self, name: str, port_type: str, label: str = None, description: str = None):
        """Add output port"""
        definition = PortDefinition(name, port_type, label, description)
        port = Port(self, definition, is_input=False, index=len(self.output_ports))
        self.output_ports.append(port)
        self.adjust_height()
        return port
    
    def adjust_height(self):
        """Adjust node height based on port count"""
        port_count = max(len(self.input_ports), len(self.output_ports))
        if port_count > 0:
            new_height = max(100, 60 + port_count * 25)
            self.height = new_height
            self.setMinimumHeight(self.height)
            self.updateGeometry()

    def get_content_layout(self) -> QVBoxLayout:
        return self.content_layout
    
    def get_port_at_local_pos(self, local_pos: QPointF):
        """Get port at local position"""
        port_radius = 15  # Increased detection radius for easier clicking
        
        # Check input ports
        for i, port in enumerate(self.input_ports):
            port_pos = self.get_input_port_local_pos(i)
            distance = ((local_pos.x() - port_pos.x())**2 + (local_pos.y() - port_pos.y())**2)**0.5
            if distance < port_radius:
                return port
        
        # Check output ports
        for i, port in enumerate(self.output_ports):
            port_pos = self.get_output_port_local_pos(i)
            distance = ((local_pos.x() - port_pos.x())**2 + (local_pos.y() - port_pos.y())**2)**0.5
            if distance < port_radius:
                return port
        
        return None
    
    def get_input_port_local_pos(self, index: int) -> QPointF:
        """Get input port position in local coordinates"""
        port_spacing = 25
        start_y = 40  # Below title
        y = start_y + index * port_spacing
        return QPointF(0, y)
    
    def get_output_port_local_pos(self, index: int) -> QPointF:
        """Get output port position in local coordinates"""
        port_spacing = 25
        start_y = 40  # Below title
        y = start_y + index * port_spacing
        return QPointF(self.width, y)
    
    def get_input_port_global_pos(self, index: int) -> QPointF:
        """Get input port position in parent coordinates"""
        local = self.get_input_port_local_pos(index)
        return QPointF(self.x + local.x(), self.y + local.y())
    
    def get_output_port_global_pos(self, index: int) -> QPointF:
        """Get output port position in parent coordinates"""
        local = self.get_output_port_local_pos(index)
        return QPointF(self.x + local.x(), self.y + local.y())
    
    def set_position(self, x, y):
        """Set node position"""
        self.x = x
        self.y = y
        self.move(int(x), int(y))
        
    def set_parent_widget(self, parent):
        """Set parent widget"""
        self.parent_widget = parent
        self.setParent(parent)
        
    def paintEvent(self, event):
        """Draw ports with zoom scaling"""
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Apply zoom scaling if parent has zoom
        if hasattr(self, 'parent_widget') and hasattr(self.parent_widget, 'zoom_level'):
            scale_factor = self.parent_widget.zoom_level
            painter.scale(scale_factor, scale_factor)
            pen_width = max(1, int(2 / scale_factor))
            port_radius = max(3, int(6 / (scale_factor ** 0.5)))
        else:
            pen_width = 2
            port_radius = 6
        
        # Draw input ports
        for i, port in enumerate(self.input_ports):
            pos = self.get_input_port_local_pos(i)
            
            # Port circle
            painter.setBrush(QBrush(port.color))
            painter.setPen(QPen(Qt.white, pen_width))
            painter.drawEllipse(int(pos.x() - port_radius), int(pos.y() - port_radius), 
                               port_radius * 2, port_radius * 2)
            
            # Port label
            painter.setPen(QPen(Qt.white))
            painter.drawText(int(pos.x() + 12), int(pos.y() + 5), port.definition.label)
        
        # Draw output ports
        for i, port in enumerate(self.output_ports):
            pos = self.get_output_port_local_pos(i)
            
            # Port circle
            painter.setBrush(QBrush(port.color))
            painter.setPen(QPen(Qt.white, pen_width))
            painter.drawEllipse(int(pos.x() - port_radius), int(pos.y() - port_radius), 
                               port_radius * 2, port_radius * 2)
            
            # Port label (right-aligned)
            label = port.definition.label
            label_width = painter.fontMetrics().horizontalAdvance(label)
            painter.setPen(QPen(Qt.white))
            painter.drawText(int(pos.x() - label_width - 12), int(pos.y() + 5), label)
    
    def get_source(self, input_index: int):
        """Get source port connected to input (Material Maker style)"""
        if input_index < len(self.input_ports):
            port = self.input_ports[input_index]
            if port.connected_port:
                return port.connected_port
        return None
    
    # Compatibility with old connection system
    def get_input_port_pos(self):
        """Get input port position (compatibility method for old node_graph)"""
        if self.input_ports:
            return self.get_input_port_global_pos(0)
        return QPointF(self.x, self.y + self.height // 2)
    
    def get_output_port_pos(self):
        """Get output port position (compatibility method for old node_graph)"""
        if self.output_ports:
            return self.get_output_port_global_pos(0)
        return QPointF(self.x + self.width, self.y + self.height // 2)
    
    def update_style(self):
        """Update node style (compatibility method for old node_graph)"""
        # Can be overridden in subclasses for selection highlighting
        pass
    
    def set_parent_widget(self, parent_widget):
        """Set parent widget reference"""
        self.parent_widget = parent_widget
        # Set as child widget for proper event handling
        self.setParent(parent_widget)
    
    def process(self, input_data):
        """Process data (override in subclasses)"""
        return input_data
    
    def serialize(self):
        """Serialize node to dict (Material Maker .mmg style)"""
        return {
            "name": self.title,
            "type": self.__class__.__name__,
            "node_position": {"x": self.x, "y": self.y},
            "parameters": {}
        }
    
    def deserialize(self, data):
        """Deserialize node from dict"""
        if "node_position" in data:
            pos = data["node_position"]
            self.set_position(pos.get("x", 0), pos.get("y", 0))
