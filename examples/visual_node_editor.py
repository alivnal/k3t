"""
Visual Node Editor for ShaderGraph system
Drag-drop interface for building shader effect chains
Inspired by Material Maker and Tixl node editors
"""

import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QPushButton, QLabel, QTextEdit, 
                            QSplitter, QTreeWidget, QTreeWidgetItem, QMenu,
                            QScrollArea, QMessageBox, QInputDialog)
from PyQt5.QtCore import Qt, QPoint, QRect, QPointF
from PyQt5.QtGui import QPainter, QPen, QColor, QFont, QBrush, QPainterPath

from nodes.shader_graph import ShaderGraphCompiler
from nodes.shader_graph_effects import ShaderGraphBuilder
from nodes.custom_shader_node import CustomShaderNode, CustomShaderLibrary


class VisualShaderNode(QWidget):
    """Visual representation of a shader graph node"""
    
    def __init__(self, node_id: str, node_type: str, parent=None):
        super().__init__(parent)
        self.node_id = node_id
        self.node_type = node_type
        self.selected = False
        self.dragging = False
        self.drag_offset = QPoint(0, 0)
        
        # Node appearance
        self.width = 180
        self.height = 100
        self.setFixedSize(self.width, self.height)
        
        # Shader graph node reference
        self.shader_node = None
        
        # Setup UI
        self.setup_ui()
    
    def setup_ui(self):
        """Setup node UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        
        # Title
        title = QLabel(self.node_type)
        title.setStyleSheet("""
            QLabel {
                color: white;
                font-weight: bold;
                font-size: 11px;
                background-color: rgba(50, 50, 50, 150);
                padding: 4px;
                border-radius: 3px;
            }
        """)
        layout.addWidget(title)
        
        # Node ID (small)
        id_label = QLabel(f"ID: {self.node_id[:8]}")
        id_label.setStyleSheet("color: #888; font-size: 9px;")
        layout.addWidget(id_label)
        
        layout.addStretch()
    
    def paintEvent(self, event):
        """Custom paint for node background"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Background
        if self.selected:
            color = QColor(80, 120, 200, 200)
        else:
            color = QColor(40, 40, 40, 220)
        
        painter.setBrush(QBrush(color))
        painter.setPen(QPen(QColor(100, 100, 100), 2))
        painter.drawRoundedRect(0, 0, self.width, self.height, 8, 8)
    
    def mousePressEvent(self, event):
        """Handle mouse press for dragging"""
        if event.button() == Qt.LeftButton:
            self.dragging = True
            self.drag_offset = event.pos()
            self.selected = True
            self.update()
    
    def mouseMoveEvent(self, event):
        """Handle dragging"""
        if self.dragging:
            new_pos = self.mapToParent(event.pos() - self.drag_offset)
            self.move(new_pos)
    
    def mouseReleaseEvent(self, event):
        """Handle mouse release"""
        if event.button() == Qt.LeftButton:
            self.dragging = False
    
    def contextMenuEvent(self, event):
        """Show context menu"""
        menu = QMenu(self)
        
        delete_action = menu.addAction("🗑️ Delete Node")
        properties_action = menu.addAction("⚙️ Properties")
        
        action = menu.exec_(self.mapToGlobal(event.pos()))
        
        if action == delete_action:
            self.deleteLater()
        elif action == properties_action:
            self.show_properties()
    
    def show_properties(self):
        """Show node properties dialog"""
        if self.shader_node:
            params = self.shader_node.parameters
            msg = f"Node: {self.node_type}\n"
            msg += f"ID: {self.node_id}\n"
            msg += f"\nParameters ({len(params)}):\n"
            for param in params:
                msg += f"  • {param.name}: {param.value}\n"
            
            QMessageBox.information(self, "Node Properties", msg)


class NodeCanvas(QWidget):
    """Canvas for visual node editing"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(1200, 800)
        self.setStyleSheet("background-color: #2b2b2b;")
        
        # Nodes
        self.nodes = []
        self.node_counter = 0
        
        # Grid
        self.grid_size = 20
        self.show_grid = True
    
    def paintEvent(self, event):
        """Draw grid and connections"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw grid
        if self.show_grid:
            painter.setPen(QPen(QColor(50, 50, 50), 1))
            
            for x in range(0, self.width(), self.grid_size):
                painter.drawLine(x, 0, x, self.height())
            
            for y in range(0, self.height(), self.grid_size):
                painter.drawLine(0, y, self.width(), y)
    
    def add_node(self, node_type: str, position: QPoint = None) -> VisualShaderNode:
        """Add new node to canvas"""
        self.node_counter += 1
        node_id = f"node_{self.node_counter:04d}"
        
        node = VisualShaderNode(node_id, node_type, self)
        
        if position:
            node.move(position)
        else:
            # Default position (centered)
            x = (self.width() - node.width) // 2
            y = (self.height() - node.height) // 2 + len(self.nodes) * 30
            node.move(x, y)
        
        node.show()
        self.nodes.append(node)
        
        return node
    
    def clear_nodes(self):
        """Clear all nodes"""
        for node in self.nodes:
            node.deleteLater()
        self.nodes.clear()
        self.node_counter = 0
        self.update()
    
    def get_nodes(self):
        """Get all nodes"""
        return self.nodes


class NodeLibraryWidget(QTreeWidget):
    """Widget showing available node types"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHeaderLabel("Node Library")
        self.setStyleSheet("""
            QTreeWidget {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: 1px solid #3c3c3c;
                font-size: 11px;
            }
            QTreeWidget::item:hover {
                background-color: #2d2d30;
            }
            QTreeWidget::item:selected {
                background-color: #094771;
            }
        """)
        
        self.setup_library()
        self.itemDoubleClicked.connect(self.on_item_double_clicked)
    
    def setup_library(self):
        """Setup node library tree"""
        # Distortion Effects
        distortion = QTreeWidgetItem(self, ["🌊 Distortion"])
        QTreeWidgetItem(distortion, ["Wave Distortion"])
        QTreeWidgetItem(distortion, ["Swirl"])
        QTreeWidgetItem(distortion, ["Glitch Blocks"])
        
        # Color Effects
        color = QTreeWidgetItem(self, ["🎨 Color"])
        QTreeWidgetItem(color, ["Hue Saturation"])
        QTreeWidgetItem(color, ["RGB Split"])
        QTreeWidgetItem(color, ["Color Invert"])
        QTreeWidgetItem(color, ["Posterize"])
        
        # Style Effects
        style = QTreeWidgetItem(self, ["✨ Style"])
        QTreeWidgetItem(style, ["Edge Detect"])
        QTreeWidgetItem(style, ["Vignette"])
        
        # Procedural
        procedural = QTreeWidgetItem(self, ["🔮 Procedural"])
        QTreeWidgetItem(procedural, ["Noise Generator"])
        QTreeWidgetItem(procedural, ["Pattern Generator"])
        
        # Custom Shaders
        custom = QTreeWidgetItem(self, ["⚡ Custom Shaders"])
        QTreeWidgetItem(custom, ["Custom Shader"])
        QTreeWidgetItem(custom, ["Chromatic Aberration"])
        QTreeWidgetItem(custom, ["Pixelate"])
        QTreeWidgetItem(custom, ["Kaleidoscope"])
        QTreeWidgetItem(custom, ["Zoom Blur"])
        QTreeWidgetItem(custom, ["Color Grading"])
        QTreeWidgetItem(custom, ["Glitch Lines"])
        
        self.expandAll()
    
    def on_item_double_clicked(self, item, column):
        """Handle double-click on node type"""
        if item.parent():  # Only leaf items
            node_type = item.text(0)
            self.parent().parent().add_node_from_library(node_type)


class VisualNodeEditor(QMainWindow):
    """Main visual node editor window"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🎨 ShaderGraph Visual Node Editor")
        self.setGeometry(100, 100, 1400, 900)
        
        self.compiler = ShaderGraphCompiler()
        self.builder = ShaderGraphBuilder()
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup main UI"""
        central = QWidget()
        self.setCentralWidget(central)
        
        # Main layout
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Toolbar
        toolbar = self.create_toolbar()
        main_layout.addWidget(toolbar)
        
        # Splitter (library | canvas | code)
        splitter = QSplitter(Qt.Horizontal)
        
        # Left: Node Library
        self.library = NodeLibraryWidget(self)
        splitter.addWidget(self.library)
        
        # Center: Node Canvas
        canvas_scroll = QScrollArea()
        canvas_scroll.setWidgetResizable(True)
        self.canvas = NodeCanvas()
        canvas_scroll.setWidget(self.canvas)
        splitter.addWidget(canvas_scroll)
        
        # Right: Generated Code
        code_panel = QWidget()
        code_layout = QVBoxLayout(code_panel)
        
        code_label = QLabel("📄 Generated Shader Code")
        code_label.setStyleSheet("color: white; font-weight: bold; padding: 5px;")
        code_layout.addWidget(code_label)
        
        self.code_view = QTextEdit()
        self.code_view.setReadOnly(True)
        self.code_view.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10px;
                border: 1px solid #3c3c3c;
            }
        """)
        code_layout.addWidget(self.code_view)
        
        splitter.addWidget(code_panel)
        
        # Set splitter sizes
        splitter.setSizes([250, 700, 450])
        
        main_layout.addWidget(splitter)
        
        # Status bar
        self.statusBar().showMessage("Ready • Drag nodes from library")
    
    def create_toolbar(self) -> QWidget:
        """Create toolbar"""
        toolbar = QWidget()
        toolbar.setStyleSheet("""
            QWidget {
                background-color: #333;
                padding: 5px;
            }
            QPushButton {
                background-color: #555;
                color: white;
                border: none;
                padding: 8px 16px;
                margin: 2px;
                border-radius: 4px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #666;
            }
            QPushButton:pressed {
                background-color: #444;
            }
        """)
        
        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(10, 5, 10, 5)
        
        # Title
        title = QLabel("🎨 ShaderGraph Visual Editor")
        title.setStyleSheet("color: white; font-size: 14px; font-weight: bold;")
        layout.addWidget(title)
        
        layout.addStretch()
        
        # Buttons
        btn_compile = QPushButton("⚡ Compile")
        btn_compile.clicked.connect(self.compile_graph)
        layout.addWidget(btn_compile)
        
        btn_chain = QPushButton("⛓️ Auto Chain")
        btn_chain.clicked.connect(self.auto_chain_nodes)
        layout.addWidget(btn_chain)
        
        btn_clear = QPushButton("🗑️ Clear")
        btn_clear.clicked.connect(self.clear_canvas)
        layout.addWidget(btn_clear)
        
        btn_example = QPushButton("📚 Load Example")
        btn_example.clicked.connect(self.load_example)
        layout.addWidget(btn_example)
        
        return toolbar
    
    def add_node_from_library(self, node_type: str):
        """Add node from library double-click"""
        # Map node type to position
        node_count = len(self.canvas.nodes)
        x = 100 + (node_count % 5) * 200
        y = 100 + (node_count // 5) * 150
        
        node = self.canvas.add_node(node_type, QPoint(x, y))
        
        # Create corresponding shader node
        node.shader_node = self.create_shader_node(node_type, node.node_id)
        
        self.statusBar().showMessage(f"Added: {node_type}")
    
    def create_shader_node(self, node_type: str, node_id: str):
        """Create shader graph node from type"""
        # Import here to avoid circular dependency
        from nodes.shader_graph import NoiseGeneratorNode, PatternGeneratorNode
        from nodes.shader_graph_effects import (
            WaveDistortionGraphNode, SwirlGraphNode, RGBSplitGraphNode,
            HueSaturationGraphNode, EdgeDetectGraphNode, VignetteGraphNode,
            ColorInvertGraphNode, PosterizeGraphNode, GlitchBlocksGraphNode
        )
        
        # Map node types
        node_map = {
            "Wave Distortion": lambda: WaveDistortionGraphNode(node_id),
            "Swirl": lambda: SwirlGraphNode(node_id),
            "RGB Split": lambda: RGBSplitGraphNode(node_id),
            "Glitch Blocks": lambda: GlitchBlocksGraphNode(node_id),
            "Hue Saturation": lambda: HueSaturationGraphNode(node_id),
            "Color Invert": lambda: ColorInvertGraphNode(node_id),
            "Posterize": lambda: PosterizeGraphNode(node_id),
            "Edge Detect": lambda: EdgeDetectGraphNode(node_id),
            "Vignette": lambda: VignetteGraphNode(node_id),
            "Noise Generator": lambda: NoiseGeneratorNode(node_id),
            "Pattern Generator": lambda: PatternGeneratorNode(node_id),
            "Custom Shader": lambda: CustomShaderNode(node_id),
            "Chromatic Aberration": lambda: CustomShaderLibrary.create_chromatic_aberration(node_id),
            "Pixelate": lambda: CustomShaderLibrary.create_pixelate(node_id),
            "Kaleidoscope": lambda: CustomShaderLibrary.create_kaleidoscope(node_id),
            "Zoom Blur": lambda: CustomShaderLibrary.create_zoom_blur(node_id),
            "Color Grading": lambda: CustomShaderLibrary.create_color_grading(node_id),
            "Glitch Lines": lambda: CustomShaderLibrary.create_glitch_lines(node_id),
        }
        
        creator = node_map.get(node_type)
        if creator:
            return creator()
        return None
    
    def compile_graph(self):
        """Compile current node graph to shader"""
        nodes = self.canvas.get_nodes()
        
        if not nodes:
            QMessageBox.warning(self, "No Nodes", "Add some nodes first!")
            return
        
        # Get shader nodes
        shader_nodes = [n.shader_node for n in nodes if n.shader_node]
        
        if not shader_nodes:
            QMessageBox.warning(self, "No Valid Nodes", "No valid shader nodes found!")
            return
        
        # Use last node as root
        root = shader_nodes[-1]
        
        try:
            # Compile
            shader_code = self.compiler.compile_graph(root)
            
            # Display
            self.code_view.setText(shader_code)
            
            # Stats
            lines = len(shader_code.split('\n'))
            uniforms = shader_code.count('uniform')
            
            self.statusBar().showMessage(
                f"✅ Compiled! {len(shader_nodes)} nodes → {lines} lines, {uniforms} uniforms"
            )
            
        except Exception as e:
            QMessageBox.critical(self, "Compilation Error", str(e))
            self.statusBar().showMessage(f"❌ Error: {e}")
    
    def auto_chain_nodes(self):
        """Automatically chain nodes in order"""
        nodes = self.canvas.get_nodes()
        shader_nodes = [n.shader_node for n in nodes if n.shader_node]
        
        if len(shader_nodes) < 2:
            QMessageBox.warning(self, "Not Enough Nodes", "Need at least 2 nodes to chain!")
            return
        
        # Chain them
        for i in range(len(shader_nodes) - 1):
            shader_nodes[i+1].add_input(shader_nodes[i])
        
        QMessageBox.information(self, "Chained", f"Chained {len(shader_nodes)} nodes!")
        self.statusBar().showMessage(f"⛓️ Chained {len(shader_nodes)} nodes")
    
    def clear_canvas(self):
        """Clear canvas"""
        self.canvas.clear_nodes()
        self.code_view.clear()
        self.statusBar().showMessage("🗑️ Canvas cleared")
    
    def load_example(self):
        """Load example node graph"""
        self.clear_canvas()
        
        # Add example nodes
        wave = self.canvas.add_node("Wave Distortion", QPoint(100, 100))
        wave.shader_node = self.create_shader_node("Wave Distortion", wave.node_id)
        
        hue = self.canvas.add_node("Hue Saturation", QPoint(320, 100))
        hue.shader_node = self.create_shader_node("Hue Saturation", hue.node_id)
        
        rgb = self.canvas.add_node("RGB Split", QPoint(540, 100))
        rgb.shader_node = self.create_shader_node("RGB Split", rgb.node_id)
        
        # Chain them
        if hue.shader_node:
            hue.shader_node.add_input(wave.shader_node)
        if rgb.shader_node:
            rgb.shader_node.add_input(hue.shader_node)
        
        QMessageBox.information(self, "Example Loaded", 
                              "Loaded: Wave → Hue → RGB Split\n\nClick 'Compile' to generate shader!")
        
        self.statusBar().showMessage("📚 Example loaded • Click Compile")


def main():
    """Run visual node editor"""
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    editor = VisualNodeEditor()
    editor.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
