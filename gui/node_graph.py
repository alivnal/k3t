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
        
        # Zoom and pan settings
        self.zoom_level = 1.0
        self.pan_offset = QPointF(0, 0)
        self.min_zoom = 0.1
        self.max_zoom = 5.0
        
        # Connection cache for performance
        self.connection_cache = []  # List of (from_pos, to_pos) tuples
        self.cache_dirty = True
        
        # UI settings
        self.setMinimumSize(800, 600)
        self.setStyleSheet("background-color: #1e1e1e;")
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        
    def add_node(self, node, auto_position=True):
        """Add a node to the graph with optional automatic positioning"""
        node.set_parent_widget(self)

        if auto_position:
            # Grid-based positioning (4 columns)
            x = 50 + (len(self.nodes) % 4) * 300
            y = 50 + (len(self.nodes) // 4) * 200
            node.set_position(x, y)
        else:
            # Keep existing coordinates captured during deserialization
            node.set_position(getattr(node, 'x', 0), getattr(node, 'y', 0))

        self.nodes.append(node)
        node.show()
        # Ensure widget respects its intended geometry after reparenting
        if hasattr(node, 'width') and hasattr(node, 'height'):
            node.resize(int(node.width), int(node.height))
        self.cache_dirty = True
        self.repaint()
        
    def remove_node(self, node):
        """Remove a node and disconnect all its ports"""
        if node not in self.nodes:
            return
        
        # Disconnect all ports
        if hasattr(node, 'input_ports'):
            for port in node.input_ports:
                port.disconnect()
        
        if hasattr(node, 'output_ports'):
            for port in node.output_ports:
                port.disconnect()
        
        # Remove from list
        self.nodes.remove(node)
        node.hide()
        node.deleteLater()
        self.cache_dirty = True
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
        if input_port.connected_port and input_port.connected_port is not output_port:
            print("[NodeGraph] Input port already connected, replacing...")
        
        if not output_port.connect(input_port):
            print("[NodeGraph] WARNING: Ports are not compatible, connection rejected")
            return False
        
        print(
            f"[NodeGraph] Connected: {output_port.node.title}.{output_port.name} "
            f"-> {input_port.node.title}.{input_port.name}"
        )
        
        # Mark cache as dirty
        self.cache_dirty = True
        self.repaint()
        return True
        
    def disconnect_port(self, input_port: Port):
        """Disconnect an input port"""
        if input_port and input_port.connected_port:
            old_connection = input_port.connected_port
            input_port.disconnect()
            print(f"[NodeGraph] Disconnected: {old_connection.node.title}.{old_connection.name}")
            
            # Mark cache as dirty
            self.cache_dirty = True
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
        """Find port at given position - optimized version"""
        for node in self.nodes:
            # Quick bounding box check first (cheaper than coordinate conversion)
            if not (node.x <= pos.x() <= node.x + node.width and 
                    node.y <= pos.y() <= node.y + node.height):
                continue
                
            # Convert to local coordinates only if within bounds
            local_pos = QPointF(pos.x() - node.x, pos.y() - node.y)
            
            # Use node's port detection
            if hasattr(node, 'get_port_at_local_pos'):
                port = node.get_port_at_local_pos(local_pos)
                if port:
                    return port, node
        
        return None, None
        
    def get_node_at_position(self, pos: QPointF):
        """Find node at given position"""
        for node in self.nodes:
            # Check if position is within node bounds
            if (node.x <= pos.x() <= node.x + node.width and 
                node.y <= pos.y() <= node.y + node.height):
                return node
        return None
        
    def _update_connection_cache(self):
        """Update the connection cache for performance"""
        if not self.cache_dirty:
            return
            
        self.connection_cache.clear()
        
        for node in self.nodes:
            if not hasattr(node, 'input_ports'):
                continue
            
            for input_port in node.input_ports:
                if not input_port.connected_port:
                    continue
                
                # Get positions
                output_node = input_port.connected_port.node
                try:
                    from_pos = output_node.get_output_port_global_pos(
                        output_node.output_ports.index(input_port.connected_port)
                    )
                    to_pos = node.get_input_port_global_pos(
                        node.input_ports.index(input_port)
                    )
                    self.connection_cache.append((from_pos, to_pos))
                except (ValueError, AttributeError):
                    # Skip invalid connections
                    continue
        
        self.cache_dirty = False
        
    def screen_to_world(self, screen_pos: QPointF) -> QPointF:
        """Convert screen coordinates to world coordinates"""
        return (screen_pos - self.pan_offset) / self.zoom_level
        
    def world_to_screen(self, world_pos: QPointF) -> QPointF:
        """Convert world coordinates to screen coordinates"""
        return world_pos * self.zoom_level + self.pan_offset
        
    def mousePressEvent(self, event):
        """Handle mouse press - start dragging connection or node"""
        screen_pos = QPointF(event.pos().x(), event.pos().y())
        world_pos = self.screen_to_world(screen_pos)
        
        # Priority 1: Try to grab a port for connection
        port, port_node = self.get_port_at_position(world_pos)
        
        if port:
            # Start dragging from output port
            if hasattr(port_node, 'output_ports') and port in port_node.output_ports:
                self.dragging_port = port
                self.drag_preview_pos = world_pos
                print(f"[NodeGraph] Started connection from: {port_node.title}.{port.definition.name}")
                return
            
            # Click on input port - disconnect if connected
            elif hasattr(port_node, 'input_ports') and port in port_node.input_ports:
                if port.connected_port:
                    self.disconnect_port(port)
                return
        
        # Priority 2: Try to grab a node for dragging
        node = self.get_node_at_position(world_pos)
        if node:
            self.dragging_node = node
            self.drag_offset = QPointF(world_pos.x() - node.x, world_pos.y() - node.y)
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
        screen_pos = QPointF(event.pos().x(), event.pos().y())
        world_pos = self.screen_to_world(screen_pos)
        
        # Update connection preview
        if self.dragging_port:
            self.drag_preview_pos = world_pos
            self.repaint()
            return
        
        # Drag node
        if self.dragging_node:
            new_x = world_pos.x() - self.drag_offset.x()
            new_y = world_pos.y() - self.drag_offset.y()
            
            # Snap to grid (unless Shift is held)
            if event.modifiers() != Qt.ShiftModifier:
                new_x = round(new_x / self.grid_size) * self.grid_size
                new_y = round(new_y / self.grid_size) * self.grid_size
            
            self.dragging_node.set_position(new_x, new_y)
            
            # Invalidate connection cache since node moved
            self.cache_dirty = True
            
            self.repaint()
            
    def mouseReleaseEvent(self, event):
        """Handle mouse release - complete connection or node drag"""
        screen_pos = QPointF(event.pos().x(), event.pos().y())
        world_pos = self.screen_to_world(screen_pos)
        
        # Complete connection
        if self.dragging_port:
            target_port, target_node = self.get_port_at_position(world_pos)
            
            if target_port and target_node:
                # Check if it's an input port
                if hasattr(target_node, 'input_ports') and target_port in target_node.input_ports:
                    # Check not connecting to self
                    if target_node != self.dragging_port.node:
                        self.connect_ports(self.dragging_port, target_port)
                    else:
                        print("[NodeGraph] WARNING: Cannot connect node to itself")
                else:
                    print("[NodeGraph] WARNING: Can only connect to input ports")
            
            self.dragging_port = None
            self.drag_preview_pos = None
            self.repaint()
            return
        
        # Complete node drag
        if self.dragging_node:
            self.dragging_node = None
            
    def wheelEvent(self, event):
        """Handle mouse wheel for zooming"""
        # Get zoom factor from wheel delta
        zoom_factor = 1.0 + (event.angleDelta().y() / 1200.0)  # 1200 for smoother zoom
        
        # Calculate new zoom level
        new_zoom = self.zoom_level * zoom_factor
        new_zoom = max(self.min_zoom, min(self.max_zoom, new_zoom))
        
        if new_zoom != self.zoom_level:
            # Zoom towards mouse position
            mouse_pos = QPointF(event.pos().x(), event.pos().y())
            
            # Calculate zoom center in world coordinates
            world_pos = (mouse_pos - self.pan_offset) / self.zoom_level
            
            # Update zoom
            self.zoom_level = new_zoom
            
            # Adjust pan to keep zoom center at mouse position
            self.pan_offset = mouse_pos - world_pos * self.zoom_level
            
            # Update all nodes to reflect new zoom level
            for node in self.nodes:
                node.update()
            
            self.repaint()
            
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
        
        # Apply zoom and pan transformation
        painter.translate(self.pan_offset)
        painter.scale(self.zoom_level, self.zoom_level)
        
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
        """Draw all established port connections using cache"""
        # Update cache if needed
        self._update_connection_cache()
        
        pen = QPen(QColor(0, 122, 204), 3)  # VS Code blue
        painter.setPen(pen)
        
        # Draw all cached connections
        for from_pos, to_pos in self.connection_cache:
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

    def save_state(self):
        """Save current node graph state"""
        state = {
            'nodes': [],
            'connections': []
        }
        
        # Save nodes
        for node in self.nodes:
            node_data = {
                'type': node.__class__.__name__,
                'id': id(node),  # Use object id for connections
                'position': [node.x, node.y],
                'parameters': {}
            }
            
            # Save node parameters if available
            if hasattr(node, 'get_parameters'):
                node_data['parameters'] = node.get_parameters()
            elif hasattr(node, 'parameters'):
                node_data['parameters'] = node.parameters.copy()
            
            state['nodes'].append(node_data)
        
        # Save connections
        for node in self.nodes:
            if hasattr(node, 'output_ports'):
                for output_port in node.output_ports:
                    connected = output_port.connected_port
                    if not connected:
                        continue

                    connection_data = {
                        'from_node_id': id(node),
                        'from_port_name': output_port.name,
                        'to_node_id': id(connected.node),
                        'to_port_name': connected.name
                    }
                    state['connections'].append(connection_data)
            elif hasattr(node, 'outputs'):
                # Legacy support for older node classes
                for output_port in node.outputs:
                    for connection in getattr(output_port, 'connections', []):
                        to_node = getattr(connection, 'to_node', None)
                        to_port = getattr(connection, 'to_port', None)
                        if not to_node or not to_port:
                            continue
                        connection_data = {
                            'from_node_id': id(node),
                            'from_port_name': getattr(output_port, 'name', ''),
                            'to_node_id': id(to_node),
                            'to_port_name': getattr(to_port, 'name', '')
                        }
                        state['connections'].append(connection_data)
        
        return state

    def load_state(self, state):
        """Load node graph state"""
        # Clear current state
        self.clear_graph()
        
        # Node ID mapping for connections
        node_id_map = {}
        
        # Create nodes
        for node_data in state.get('nodes', []):
            node_type = node_data['type']
            position = node_data.get('position', [0, 0])
            parameters = node_data.get('parameters', {})
            
            if isinstance(position, dict):
                saved_x = position.get('x', 0)
                saved_y = position.get('y', 0)
            else:
                saved_x = position[0] if len(position) > 0 else 0
                saved_y = position[1] if len(position) > 1 else 0
            
            # Create node based on type
            if node_type == 'VideoSourceNode':
                from nodes.video_source import VideoSourceNode
                node = VideoSourceNode()
            elif node_type == 'OutputNode':
                from nodes.output_node import OutputNode
                node = OutputNode()
            elif node_type.endswith('EffectNode'):
                # For now, skip effect nodes - they need plugin manager context
                continue
            else:
                continue  # Skip unknown node types
            
            if node:
                node.x = saved_x
                node.y = saved_y

                # Add to graph without auto placement to preserve saved coordinates
                self.add_node(node, auto_position=False)

                # Apply serialized parameters after the node has been attached to the graph
                if parameters:
                    if hasattr(node, 'set_parameters'):
                        node.set_parameters(parameters)
                    elif hasattr(node, 'parameters'):
                        node.parameters.update(parameters)
                
                node_id_map[node_data['id']] = node
        
        # Restore connections
        for connection_data in state.get('connections', []):
            from_node_id = connection_data['from_node_id']
            from_port_name = connection_data['from_port_name']
            to_node_id = connection_data['to_node_id']
            to_port_name = connection_data['to_port_name']
            
            from_node = node_id_map.get(from_node_id)
            to_node = node_id_map.get(to_node_id)
            
            if from_node and to_node:
                # Find ports and connect
                from_port = None
                to_port = None
                
                if hasattr(from_node, 'output_ports'):
                    for port in from_node.output_ports:
                        if port.name == from_port_name:
                            from_port = port
                            break
                elif hasattr(from_node, 'outputs'):
                    for port in from_node.outputs:
                        if port.name == from_port_name:
                            from_port = port
                            break
                
                if hasattr(to_node, 'input_ports'):
                    for port in to_node.input_ports:
                        if port.name == to_port_name:
                            to_port = port
                            break
                elif hasattr(to_node, 'inputs'):
                    for port in to_node.inputs:
                        if port.name == to_port_name:
                            to_port = port
                            break
                
                if from_port and to_port:
                    self.connect_ports(from_port, to_port)

    def clear_graph(self):
        """Clear all nodes and connections"""
        self.clear()
        self.connections.clear()
        self.selected_node = None
        self.dragging_node = None
        self.cache_dirty = True
        self.update()
