"""
Base classes for nodes in the node graph system
"""

from PyQt5.QtWidgets import (
    QGraphicsItem, QGraphicsRectItem, QGraphicsTextItem,
    QVBoxLayout, QWidget, QLabel
)
from PyQt5.QtCore import Qt, QRectF, QPointF, pyqtSignal
from PyQt5.QtGui import QPen, QBrush, QColor, QPainter, QFont


class Port:
    """A connection port on a node"""

    def __init__(self, name, port_type, is_input=True):
        self.name = name
        self.port_type = port_type
        self.is_input = is_input
        self.connections = []
        self.node = None

    def connect(self, other_port):
        """Connect this port to another port"""
        if other_port not in self.connections:
            self.connections.append(other_port)
            other_port.connections.append(self)

    def disconnect(self, other_port):
        """Disconnect this port from another port"""
        if other_port in self.connections:
            self.connections.remove(other_port)
            other_port.connections.remove(self)

    def get_scene_position(self):
        """Get the scene position of this port"""
        if self.node:
            port_pos = self.node.get_port_position(self)
            return self.node.mapToScene(port_pos)
        return QPointF(0, 0)


class PortedNode(QGraphicsItem):
    """Base class for nodes with input/output ports"""

    def __init__(self, title="Node", color="#607d8b"):
        super().__init__()
        self.title = title
        self.color = color
        self.width = 150
        self.height = 80

        # Ports
        self.input_ports = []
        self.output_ports = []

        # Set flags
        self.setFlag(QGraphicsItem.ItemIsMovable)
        self.setFlag(QGraphicsItem.ItemIsSelectable)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges)

        # Initialize appearance
        self.init_node()

    def init_node(self):
        """Initialize node appearance"""
        pass

    def add_input_port(self, name, port_type="data"):
        """Add an input port"""
        port = Port(name, port_type, is_input=True)
        port.node = self
        self.input_ports.append(port)
        self.update_size()
        return port

    def add_output_port(self, name, port_type="data"):
        """Add an output port"""
        port = Port(name, port_type, is_input=False)
        port.node = self
        self.output_ports.append(port)
        self.update_size()
        return port

    def update_size(self):
        """Update node size based on ports"""
        port_count = max(len(self.input_ports), len(self.output_ports))
        self.height = max(80, 40 + port_count * 20)

    def boundingRect(self):
        """Return the bounding rectangle"""
        return QRectF(0, 0, self.width, self.height)

    def paint(self, painter, option, widget):
        """Paint the node"""
        # Draw node background
        painter.setPen(QPen(QColor(self.color), 2))
        painter.setBrush(QBrush(QColor(self.color).darker(120)))
        painter.drawRoundedRect(0, 0, self.width, self.height, 5, 5)

        # Draw title
        painter.setPen(QPen(Qt.white))
        painter.setFont(QFont("Arial", 10, QFont.Bold))
        painter.drawText(10, 20, self.title)

        # Draw ports
        painter.setPen(QPen(Qt.white))
        painter.setBrush(QBrush(Qt.white))

        # Input ports
        for i, port in enumerate(self.input_ports):
            y = 40 + i * 20
            painter.drawEllipse(5, y - 5, 10, 10)

        # Output ports
        for i, port in enumerate(self.output_ports):
            y = 40 + i * 20
            painter.drawEllipse(self.width - 15, y - 5, 10, 10)

    def set_parent_widget(self, widget):
        """Set the parent widget for proper event handling"""
        # This method ensures proper QWidget parenting for context menus
        pass

    def get_port_position(self, port):
        """Get the position of a port relative to the node"""
        if port in self.input_ports:
            index = self.input_ports.index(port)
            return QPointF(10, 40 + index * 20)
        elif port in self.output_ports:
            index = self.output_ports.index(port)
            return QPointF(self.width - 10, 40 + index * 20)
        return QPointF(0, 0)

    def get_port_at_position(self, scene_pos):
        """Get port at the given scene position"""
        local_pos = self.mapFromScene(scene_pos)

        # Check input ports
        for i, port in enumerate(self.input_ports):
            port_pos = QPointF(10, 40 + i * 20)
            if (local_pos - port_pos).manhattanLength() < 10:
                return port

        # Check output ports
        for i, port in enumerate(self.output_ports):
            port_pos = QPointF(self.width - 10, 40 + i * 20)
            if (local_pos - port_pos).manhattanLength() < 10:
                return port

        return None


class Connection:
    """Represents a connection between two ports"""

    def __init__(self, input_port, output_port):
        self.input_port = input_port
        self.output_port = output_port
        self.line_item = None

        # Connect the ports
        input_port.connect(output_port)

    def remove(self):
        """Remove this connection"""
        self.input_port.disconnect(self.output_port)
        if self.line_item:
            self.line_item.scene().removeItem(self.line_item)


class ConnectionLine(QGraphicsItem):
    """Visual representation of a connection between ports"""

    def __init__(self, connection):
        super().__init__()
        self.connection = connection
        self.setZValue(-1)  # Draw behind nodes

    def boundingRect(self):
        """Return the bounding rectangle of the connection line"""
        input_pos = self.connection.input_port.node.mapToScene(
            self.connection.input_port.node.get_port_position(self.connection.input_port)
        )
        output_pos = self.connection.output_port.node.mapToScene(
            self.connection.output_port.node.get_port_position(self.connection.output_port)
        )

        # Create bounding rect that encompasses both points
        min_x = min(input_pos.x(), output_pos.x())
        min_y = min(input_pos.y(), output_pos.y())
        max_x = max(input_pos.x(), output_pos.x())
        max_y = max(input_pos.y(), output_pos.y())

        return QRectF(min_x - 5, min_y - 5, max_x - min_x + 10, max_y - min_y + 10)

    def paint(self, painter, option, widget):
        """Paint the connection line"""
        input_pos = self.connection.input_port.node.mapToScene(
            self.connection.input_port.node.get_port_position(self.connection.input_port)
        )
        output_pos = self.connection.output_port.node.mapToScene(
            self.connection.output_port.node.get_port_position(self.connection.output_port)
        )

        # Draw connection line
        painter.setPen(QPen(Qt.white, 2))
        painter.drawLine(input_pos, output_pos)