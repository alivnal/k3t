"""
Production-ready node graph with full port-based connection system
Supports drag-and-drop, visual feedback, and clean architecture
"""

from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import QPainter, QPen, QColor, QPainterPath, QBrush
from nodes.port_types import Port


class NodeGraphWidget(QWidget):
    """Visual node graph with port-based connections"""
    
    def __init__(self):
        super().__init__()
        
        # Node storage
        self.nodes = []
        
        # Legacy compatibility
        self.connections = []  # Old connection list for compatibility
        
        # Connection dragging state
        self.dragging_port = None  # Port being dragged from
        self.drag_preview_pos = None  # Mouse position for preview
        
        # Node dragging state
        self.dragging_node = None
        self.drag_offset = QPointF(0, 0)
        self.selected_node = None
        
        # Grid settings
        self.grid_size = 20
        self.show_grid = True
        
        # UI settings
        self.setMinimumSize(800, 600)
        self.setStyleSheet("background-color: #1e1e1e;")
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        
    def add_node(self, node):
        """Add a node to the graph with automatic positioning"""
        # Grid-based positioning (4 columns)
        x = 50 + (len(self.nodes) % 4) * 300
        y = 50 + (len(self.nodes) // 4) * 200
        
        node.set_position(x, y)
        node.set_parent_widget(self)
        self.nodes.append(node)
        node.show()
        self.repaint()
        
    def remove_node(self, node):
        """Remove a node and disconnect all its ports"""
        if node not in self.nodes:
            return
        
        # Disconnect all ports
        if hasattr(node, 'input_ports'):
            for port in node.input_ports:
                port.connected_port = None
        
        if hasattr(node, 'output_ports'):
            for port in node.output_ports:
                # Find and disconnect all nodes connected to this output
                for other_node in self.nodes:
                    if hasattr(other_node, 'input_ports'):
                        for input_port in other_node.input_ports:
                            if input_port.connected_port and input_port.connected_port.node == node:
                                input_port.connected_port = None
        
        # Remove from list
        self.nodes.remove(node)
        node.hide()
        node.deleteLater()
        self.repaint()
        
    def clear(self):
        """Clear all nodes"""
        for node in self.nodes[:]:
            self.remove_node(node)
        self.repaint()
        
    def connect_ports(self, output_port: Port, input_port: Port):
        """Connect an output port to an input port"""
        if not output_port or not input_port:
            return False
        
        # Check if input already has connection (only one input per port)
        if input_port.connected_port:
            print(f"[NodeGraph] Input port already connected, replacing...")
        
        # Make connection
        input_port.connected_port = output_port
        
        print(f"[NodeGraph] ✅ Connected: {output_port.node.title}.{output_port.definition.name} "
              f"→ {input_port.node.title}.{input_port.definition.name}")
        
        self.repaint()
        return True
        
    def disconnect_port(self, input_port: Port):
        """Disconnect an input port"""
        if input_port and input_port.connected_port:
            old_connection = input_port.connected_port
            input_port.connected_port = None
            print(f"[NodeGraph] Disconnected: {old_connection.node.title}.{old_connection.definition.name}")
            self.repaint()

    def get_fps(self) -> float:
        """Return the current FPS reported by output nodes (compatibility).

        Scans nodes for an 'actual_fps' attribute and returns the maximum value found.
        """
        fps_values = []
        for node in self.nodes:
            try:
                fps = getattr(node, 'actual_fps', 0.0)
                if isinstance(fps, (int, float)) and fps > 0:
                    fps_values.append(float(fps))
            except Exception:
                continue

        return max(fps_values) if fps_values else 0.0
            
    def get_port_at_position(self, pos: QPointF):
        """Find port at given position"""
        for node in self.nodes:
            # Convert to local coordinates
            local_pos = QPointF(pos.x() - node.x, pos.y() - node.y)
            
            # Check if inside node bounds
            if 0 <= local_pos.x() <= node.width and 0 <= local_pos.y() <= node.height:
                # Use node's port detection
                if hasattr(node, 'get_port_at_local_pos'):
                    port = node.get_port_at_local_pos(local_pos)
                    if port:
                        return port, node
        
        return None, None
        
    def get_node_at_position(self, pos: QPointF):
        """Find node at given position"""
        # Check in reverse order (top nodes first)
        for node in reversed(self.nodes):
            if (node.x <= pos.x() <= node.x + node.width and
                node.y <= pos.y() <= node.y + node.height):
                return node
        return None
        
    def mousePressEvent(self, event):
        """Handle mouse press - start dragging connection or node"""
        pos = QPointF(event.pos().x(), event.pos().y())
        
        # Priority 1: Try to grab a port for connection
        port, port_node = self.get_port_at_position(pos)
        
        if port:
            # Start dragging from output port
            if hasattr(port_node, 'output_ports') and port in port_node.output_ports:
                self.dragging_port = port
                self.drag_preview_pos = pos
                print(f"[NodeGraph] ✅ Started connection from: {port_node.title}.{port.definition.name}")
                return
            
            # Click on input port - disconnect if connected
            elif hasattr(port_node, 'input_ports') and port in port_node.input_ports:
                if port.connected_port:
                    self.disconnect_port(port)
                return
        
        # Priority 2: Try to grab a node for dragging
        node = self.get_node_at_position(pos)
        if node:
            self.dragging_node = node
            self.drag_offset = QPointF(pos.x() - node.x, pos.y() - node.y)
            self.selected_node = node
            
            # Update visual selection
            for n in self.nodes:
                if hasattr(n, 'is_selected'):
                    n.is_selected = (n == node)
                if hasattr(n, 'update_style'):
                    n.update_style()
            
            self.repaint()
            
    def mouseMoveEvent(self, event):
        """Handle mouse move - drag connection preview or node"""
        pos = QPointF(event.pos().x(), event.pos().y())
        
        # Update connection preview
        if self.dragging_port:
            self.drag_preview_pos = pos
            self.repaint()
            return
        
        # Drag node
        if self.dragging_node:
            new_x = pos.x() - self.drag_offset.x()
            new_y = pos.y() - self.drag_offset.y()
            
            # Snap to grid (unless Shift is held)
            if event.modifiers() != Qt.ShiftModifier:
                new_x = round(new_x / self.grid_size) * self.grid_size
                new_y = round(new_y / self.grid_size) * self.grid_size
            
            self.dragging_node.set_position(new_x, new_y)
            self.repaint()
            
    def mouseReleaseEvent(self, event):
        """Handle mouse release - complete connection or node drag"""
        pos = QPointF(event.pos().x(), event.pos().y())
        
        # Complete connection
        if self.dragging_port:
            target_port, target_node = self.get_port_at_position(pos)
            
            if target_port and target_node:
                # Check if it's an input port
                if hasattr(target_node, 'input_ports') and target_port in target_node.input_ports:
                    # Check not connecting to self
                    if target_node != self.dragging_port.node:
                        self.connect_ports(self.dragging_port, target_port)
                    else:
                        print("[NodeGraph] ⚠️ Cannot connect node to itself")
                else:
                    print("[NodeGraph] ⚠️ Can only connect to input ports")
            
            self.dragging_port = None
            self.drag_preview_pos = None
            self.repaint()
            return
        
        # Complete node drag
        if self.dragging_node:
            self.dragging_node = None
            
    def keyPressEvent(self, event):
        """Handle keyboard shortcuts"""
        # Delete selected node
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            if self.selected_node:
                print(f"[NodeGraph] Deleting node: {self.selected_node.title}")
                self.remove_node(self.selected_node)
                self.selected_node = None
        
        # Deselect all
        elif event.key() == Qt.Key_Escape:
            for node in self.nodes:
                if hasattr(node, 'is_selected'):
                    node.is_selected = False
                if hasattr(node, 'update_style'):
                    node.update_style()
            self.selected_node = None
            self.repaint()
            
    def paintEvent(self, event):
        """Draw grid, connections, and preview"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw grid
        if self.show_grid:
            self._draw_grid(painter)
        
        # Draw established connections
        self._draw_connections(painter)
        
        # Draw connection preview
        if self.dragging_port and self.drag_preview_pos:
            self._draw_connection_preview(painter)
            
    def _draw_grid(self, painter):
        """Draw background grid"""
        grid_color = QColor(40, 40, 40)
        pen = QPen(grid_color, 1)
        painter.setPen(pen)
        
        width = self.width()
        height = self.height()
        
        # Vertical lines
        for x in range(0, width, self.grid_size):
            painter.drawLine(x, 0, x, height)
        
        # Horizontal lines
        for y in range(0, height, self.grid_size):
            painter.drawLine(0, y, width, y)
            
    def _draw_connections(self, painter):
        """Draw all established port connections"""
        pen = QPen(QColor(0, 122, 204), 3)  # VS Code blue
        painter.setPen(pen)
        
        for node in self.nodes:
            if not hasattr(node, 'input_ports'):
                continue
            
            for input_port in node.input_ports:
                if not input_port.connected_port:
                    continue
                
                # Get positions
                output_node = input_port.connected_port.node
                from_pos = output_node.get_output_port_global_pos(
                    output_node.output_ports.index(input_port.connected_port)
                )
                to_pos = node.get_input_port_global_pos(
                    node.input_ports.index(input_port)
                )
                
                # Draw bezier curve
                self._draw_bezier_connection(painter, from_pos, to_pos)
                
    def _draw_connection_preview(self, painter):
        """Draw connection drag preview"""
        pen = QPen(QColor(100, 150, 255, 180), 2)
        painter.setPen(pen)
        
        if self.dragging_port:
            output_node = self.dragging_port.node
            from_pos = output_node.get_output_port_global_pos(
                output_node.output_ports.index(self.dragging_port)
            )
            
            self._draw_bezier_connection(painter, from_pos, self.drag_preview_pos)
            
    def _draw_bezier_connection(self, painter, from_pos, to_pos):
        """Draw a smooth bezier curve connection"""
        path = QPainterPath()
        path.moveTo(from_pos)
        
        # Calculate control points
        dx = abs(to_pos.x() - from_pos.x()) * 0.5
        ctrl1 = QPointF(from_pos.x() + dx, from_pos.y())
        ctrl2 = QPointF(to_pos.x() - dx, to_pos.y())
        
        path.cubicTo(ctrl1, ctrl2, to_pos)
        painter.drawPath(path)
        
        # Draw arrow at end
        self._draw_arrow(painter, ctrl2, to_pos)
        
    def _draw_arrow(self, painter, from_pos, to_pos):
        """Draw small arrow at connection end"""
        # Calculate arrow direction
        dx = to_pos.x() - from_pos.x()
        dy = to_pos.y() - from_pos.y()
        length = (dx**2 + dy**2)**0.5
        
        if length < 0.1:
            return
        
        # Normalize
        dx /= length
        dy /= length
        
        # Arrow size
        arrow_size = 8
        
        # Arrow points
        p1 = to_pos
        p2 = QPointF(to_pos.x() - arrow_size * dx - arrow_size * 0.5 * dy,
                     to_pos.y() - arrow_size * dy + arrow_size * 0.5 * dx)
        p3 = QPointF(to_pos.x() - arrow_size * dx + arrow_size * 0.5 * dy,
                     to_pos.y() - arrow_size * dy - arrow_size * 0.5 * dx)
        
        path = QPainterPath()
        path.moveTo(p1)
        path.lineTo(p2)
        path.lineTo(p3)
        path.closeSubpath()
        
        painter.fillPath(path, QBrush(painter.pen().color()))
