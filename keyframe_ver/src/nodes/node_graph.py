"""
Node graph widget for visual node-based editing
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QGraphicsView, QGraphicsScene,
    QGraphicsItem, QGraphicsRectItem, QGraphicsTextItem, QGraphicsLineItem
)
from PyQt5.QtCore import Qt, QRectF, QPointF, pyqtSignal
from PyQt5.QtGui import QPen, QBrush, QColor, QPainter

from nodes.ported_node import PortedNode, Port, Connection, ConnectionLine


class NodeGraphWidget(QWidget):
    """Widget for displaying and editing node graphs"""

    node_selected = pyqtSignal(object)  # Emitted when a node is selected

    def __init__(self, binding_manager=None):
        super().__init__()
        self.binding_manager = binding_manager
        self.nodes = []
        self.connections = []
        self.selected_node = None

        # Connection creation state
        self.connection_start_port = None
        self.connection_line = None

        self.init_ui()

    def init_ui(self):
        """Initialize the user interface"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Create graphics view
        self.view = NodeGraphicsView()
        self.scene = QGraphicsScene()
        self.view.setScene(self.scene)

        # Set scene background
        self.scene.setBackgroundBrush(QColor(30, 30, 30))

        layout.addWidget(self.view)

    def add_node(self, node_class, position=(0, 0)):
        """Add a node to the graph"""
        if callable(node_class):
            if self.binding_manager:
                node = node_class(binding_manager=self.binding_manager)
            else:
                node = node_class()
        else:
            # For backward compatibility, assume it's a class
            if self.binding_manager:
                node = node_class(binding_manager=self.binding_manager)
            else:
                node = node_class()

        # Set node position
        node.setPos(position[0], position[1])

        # Add to scene and track
        self.scene.addItem(node)
        self.nodes.append(node)

        return node

    def select_node(self, node):
        """Select a node and emit signal"""
        self.selected_node = node
        self.node_selected.emit(node)

    def remove_node(self, node):
        """Remove a node from the graph"""
        if node in self.nodes:
            self.scene.removeItem(node)
            self.nodes.remove(node)

    def add_connection(self, port1, port2):
        """Add a connection between two ports"""
        if port1.is_input == port2.is_input:
            return False  # Can't connect input to input or output to output

        # Ensure port1 is input and port2 is output, or vice versa
        if port1.is_input:
            input_port, output_port = port1, port2
        else:
            input_port, output_port = port2, port1

        # Create connection
        connection = Connection(input_port, output_port)
        self.connections.append(connection)

        # Add visual connection line
        line_item = ConnectionLine(connection)
        self.scene.addItem(line_item)
        connection.line_item = line_item

        return True

    def remove_connection(self, connection):
        """Remove a connection"""
        if connection in self.connections:
            self.connections.remove(connection)
            if connection.line_item:
                self.scene.removeItem(connection.line_item)

    def get_port_at_position(self, scene_pos):
        """Get port at the given scene position"""
        items = self.scene.items(scene_pos)
        for item in items:
            if isinstance(item, PortedNode):
                # Check if position is near any port
                port = item.get_port_at_position(scene_pos)
                if port:
                    return port
        return None

    def start_connection(self, port):
        """Start creating a connection from a port"""
        self.connection_start_port = port

        # Create temporary connection line
        self.connection_line = QGraphicsLineItem()
        self.connection_line.setPen(QPen(Qt.yellow, 2))
        start_pos = port.get_scene_position()
        self.connection_line.setLine(start_pos.x(), start_pos.y(), start_pos.x(), start_pos.y())
        self.scene.addItem(self.connection_line)

    def update_connection(self, end_pos):
        """Update the temporary connection line"""
        if self.connection_line and self.connection_start_port:
            start_pos = self.connection_start_port.get_scene_position()
            self.connection_line.setLine(start_pos.x(), start_pos.y(), end_pos.x(), end_pos.y())

    def finish_connection(self, end_port):
        """Finish creating a connection"""
        if self.connection_start_port and end_port and self.connection_start_port != end_port:
            self.add_connection(self.connection_start_port, end_port)

        # Clean up
        self.cleanup_connection()

    def cleanup_connection(self):
        """Clean up temporary connection elements"""
        if self.connection_line:
            self.scene.removeItem(self.connection_line)
            self.connection_line = None
        self.connection_start_port = None

    def update_animated_parameters(self, time):
        """Update parameters that are animated"""
        for node in self.nodes:
            if hasattr(node, 'update_parameter_display'):
                node.update_parameter_display(time)


class NodeGraphicsView(QGraphicsView):
    """Custom graphics view for node graph interaction"""

    def __init__(self):
        super().__init__()
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)

        # Enable mouse tracking for hover effects
        self.setMouseTracking(True)

    def mousePressEvent(self, event):
        """Handle mouse press events"""
        if event.button() == Qt.LeftButton:
            scene_pos = self.mapToScene(event.pos())
            node_graph_widget = self.parent()

            if hasattr(node_graph_widget, 'scene'):
                # First check if we clicked on a port
                port = node_graph_widget.get_port_at_position(scene_pos)
                if port:
                    # Start connection from this port
                    node_graph_widget.start_connection(port)
                    event.accept()
                    return

                # Check if we clicked on a node
                items = node_graph_widget.scene.items(scene_pos)
                for item in items:
                    if isinstance(item, PortedNode):
                        node_graph_widget.select_node(item)
                        break
                else:
                    # Clicked on empty space, deselect
                    node_graph_widget.select_node(None)

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        """Handle mouse move events for connection dragging"""
        node_graph_widget = self.parent()
        if hasattr(node_graph_widget, 'connection_line'):
            scene_pos = self.mapToScene(event.pos())
            node_graph_widget.update_connection(scene_pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        """Handle mouse release events for finishing connections"""
        if event.button() == Qt.LeftButton:
            node_graph_widget = self.parent()
            if hasattr(node_graph_widget, 'connection_start_port'):
                scene_pos = self.mapToScene(event.pos())
                end_port = node_graph_widget.get_port_at_position(scene_pos)
                node_graph_widget.finish_connection(end_port)
        super().mouseReleaseEvent(event)