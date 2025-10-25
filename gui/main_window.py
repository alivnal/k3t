"""Main application window"""

import os
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QLabel, QStatusBar, QMenuBar, QMenu,
                             QAction, QFileDialog, QSplitter, QScrollArea,
                             QMessageBox)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QKeySequence
from gui.node_graph import NodeGraphWidget
from gui.dark_theme import DARK_THEME
from animation.timeline import TimelineWidget
from animation.keyframe import AnimationController
from animation.binding import AnimationBindingManager
from serialization.project import ProjectSerializer
from nodes.video_source import VideoSourceNode
from nodes.output_node import OutputNode
from nodes.shadertoy_node import ShadertoyNode
from nodes.effect_nodes import EffectNodeFactory
from video.gpu_plugin_manager import get_gpu_plugin_manager


class MainWindow(QMainWindow):
    """Main application window with node graph and controls"""
    
    def __init__(self, plugin_manager=None):
        super().__init__()
        self.plugin_manager = plugin_manager
        self.effect_node_classes = {}
        
        # Apply dark theme
        self.setStyleSheet(DARK_THEME)
        
        self.setWindowTitle("Video Processor - Real-time Node Editor")
        self.setGeometry(100, 100, 1600, 1000)
        
        # Initialize animation system first
        self.animation_controller = AnimationController()
        self.timeline_widget = None
        self.binding_manager = AnimationBindingManager(self.animation_controller)
        
        # Create effect node classes from CPU plugin manager
        self.effect_node_classes = {}
        if plugin_manager:
            self.effect_node_classes = EffectNodeFactory.create_all_effect_nodes(plugin_manager, self.binding_manager)

        # Also register GPU effect node classes (merged into palette)
        try:
            gpu_pm = get_gpu_plugin_manager()
            gpu_nodes = EffectNodeFactory.create_all_effect_nodes(gpu_pm, self.binding_manager)
            # Prefix GPU effects to avoid name clash and improve discoverability
            for name, ctor in gpu_nodes.items():
                merged_name = name if name.startswith('gpu_') else f"gpu_{name}"
                self.effect_node_classes[merged_name] = ctor
        except Exception as e:
            # Non-fatal: UI can still work without GPU registration
            print(f"[MainWindow] GPU effects registration skipped: {e}")
        
        # Initialize node graph
        self.node_graph = None
        self.fps_timer = QTimer()
        self.fps_timer.timeout.connect(self.update_status)
        self.fps_timer.start(500)  # Update twice per second

        # Initialize serialization system
        self.project_serializer = ProjectSerializer()
        self.current_project_file = None

        self.setup_ui()
        self.setup_menu()
        
    def setup_ui(self):
        """Setup main UI layout"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Toolbar
        toolbar = QWidget()
        toolbar.setStyleSheet("background-color: #252526; border-bottom: 1px solid #3e3e42;")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(10, 8, 10, 8)
        toolbar_layout.setSpacing(8)
        
        # Source nodes
        btn_add_video = QPushButton("Add Video")
        btn_add_video.setToolTip("Add video input node")
        btn_add_video.clicked.connect(self.add_video_node)
        toolbar_layout.addWidget(btn_add_video)
        
        btn_add_shadertoy = QPushButton("Add Shadertoy")
        btn_add_shadertoy.setToolTip("Add Shadertoy GLSL generator node")
        btn_add_shadertoy.clicked.connect(self.add_shadertoy_node)
        toolbar_layout.addWidget(btn_add_shadertoy)

        # Effects dropdown menu
        btn_add_effect = QPushButton("Add Effect")
        btn_add_effect.setToolTip("Add effect node from library")
        effect_menu = QMenu(self)
        
        # Categorize effects
        categories = {
            'OpenCV': [],
            'ImageMagick': [],
            'Procedural': [],
            'GPU Shaders': [],
            'Legacy': []
        }
        
        for effect_name in sorted(self.effect_node_classes.keys()):
            # Determine category by name patterns
            name_lower = effect_name.lower()
            
            if any(x in name_lower for x in ['canny', 'bilateral', 'morphology', 'optical flow', 'median blur']):
                categories['OpenCV'].append(effect_name)
            elif any(x in name_lower for x in ['charcoal', 'implode', 'polaroid', 'sketch', 'oil painting']):
                categories['ImageMagick'].append(effect_name)
            elif any(x in name_lower for x in ['checkerboard', 'julia', 'mandelbrot', 'perlin', 'voronoi', 'waveforms']):
                categories['Procedural'].append(effect_name)
            elif any(x in name_lower for x in ['chromatic', 'datamosh', 'kaleidoscope', 'mirror', 'pixelate', 'tunnel', 'glsl']):
                categories['GPU Shaders'].append(effect_name)
            else:
                categories['Legacy'].append(effect_name)
        
        # Create submenus for each category
        for category_name, effect_list in categories.items():
            if effect_list:
                submenu = effect_menu.addMenu(category_name)
                for effect_name in sorted(effect_list):
                    action = QAction(effect_name, self)
                    action.triggered.connect(lambda checked, name=effect_name: self.add_effect_node(name))
                    submenu.addAction(action)
        
        btn_add_effect.setMenu(effect_menu)
        toolbar_layout.addWidget(btn_add_effect)
        
        # Output node
        btn_add_output = QPushButton("�️ Output")
        btn_add_output.setToolTip("Add output/preview node")
        btn_add_output.clicked.connect(self.add_output_node)
        toolbar_layout.addWidget(btn_add_output)
        
        toolbar_layout.addStretch()
        
        # Clear button
        btn_clear = QPushButton("🗑️ Clear All")
        btn_clear.setToolTip("Remove all nodes")
        btn_clear.clicked.connect(self.clear_graph)
        toolbar_layout.addWidget(btn_clear)
        
        main_layout.addWidget(toolbar)
        
        # Create splitter for node graph and timeline
        splitter = QSplitter(Qt.Vertical)
        
        # Node graph area
        self.node_graph = NodeGraphWidget()
        splitter.addWidget(self.node_graph)
        
        # Timeline widget
        self.timeline_widget = TimelineWidget(self.animation_controller, self.binding_manager)
        splitter.addWidget(self.timeline_widget)
        
        # Set initial splitter proportions (70% node graph, 30% timeline)
        splitter.setSizes([700, 300])
        
        main_layout.addWidget(splitter)
        
        # Status bar
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("✓ Ready | Add Video Source → Effects → Output")
        
    def setup_menu(self):
        """Setup menu bar"""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        action_new = QAction("&New", self)
        action_new.setShortcut(QKeySequence.New)
        action_new.triggered.connect(self.clear_graph)
        file_menu.addAction(action_new)
        
        file_menu.addSeparator()
        
        action_save = QAction("&Save", self)
        action_save.setShortcut(QKeySequence.Save)
        action_save.triggered.connect(self.save_project)
        file_menu.addAction(action_save)
        
        action_save_as = QAction("Save &As...", self)
        action_save_as.setShortcut(QKeySequence.SaveAs)
        action_save_as.triggered.connect(self.save_project_as)
        file_menu.addAction(action_save_as)
        
        action_open = QAction("&Open", self)
        action_open.setShortcut(QKeySequence.Open)
        action_open.triggered.connect(self.open_project)
        file_menu.addAction(action_open)
        
        file_menu.addSeparator()
        
        action_exit = QAction("E&xit", self)
        action_exit.setShortcut(QKeySequence.Quit)
        action_exit.triggered.connect(self.close)
        file_menu.addAction(action_exit)
        
        # Help menu
        help_menu = menubar.addMenu("&Help")
        
        action_about = QAction("&About", self)
        action_about.triggered.connect(self.show_about)
        help_menu.addAction(action_about)
        
    def add_video_node(self):
        """Add a video source node"""
        node = VideoSourceNode()
        self.node_graph.add_node(node)
        self.statusBar.showMessage("✓ Added Video Source node", 2000)
        

    def add_shadertoy_node(self):
        """Add a Shadertoy renderer node"""
        node = ShadertoyNode()
        self.node_graph.add_node(node)
        self.statusBar.showMessage("? Added Shadertoy node", 2000)

    def add_effect_node(self, effect_name):
        """Add an effect node by name"""
        if effect_name in self.effect_node_classes:
            node = self.effect_node_classes[effect_name]()
            self.node_graph.add_node(node)
            self.statusBar.showMessage(f"✓ Added {effect_name} node", 2000)
        else:
            self.statusBar.showMessage(f"✗ Effect '{effect_name}' not found", 3000)
        
    def add_output_node(self):
        """Add an output node"""
        node = OutputNode()
        self.node_graph.add_node(node)
        self.statusBar.showMessage("✓ Added Output node", 2000)
        
    def clear_graph(self):
        """Clear all nodes from graph"""
        self.node_graph.clear()
        self.statusBar.showMessage("Graph cleared", 3000)
        
    def update_status(self):
        """Update status bar with FPS and node count"""
        node_count = len(self.node_graph.nodes)
        connection_count = len(self.node_graph.connections)
        fps = self.node_graph.get_fps()
        
        status = f"Nodes: {node_count} | Connections: {connection_count}"
        if fps > 0:
            status += f" | FPS: {fps:.1f}"
        
        self.statusBar.showMessage(status)
        
    def show_about(self):
        """Show about dialog"""
        QMessageBox.about(self, "About Video Processor",
                           "<h3>Video Processor v1.0</h3>"
                           "<p>Real-time node-based video effects with GPU acceleration</p>"
                           "<p>Built with PyQt5, OpenCV, and ModernGL</p>")

    def save_project(self):
        """Save current project"""
        if self.current_project_file:
            self._save_project_to_file(self.current_project_file)
        else:
            self.save_project_as()

    def save_project_as(self):
        """Save project with file dialog"""
        filename, _ = QFileDialog.getSaveFileName(
            self, "Save Project", "", "Video Processor Projects (*.vpp);;All Files (*)"
        )
        if filename:
            if not filename.endswith('.vpp'):
                filename += '.vpp'
            if self._save_project_to_file(filename):
                self.current_project_file = filename
                self.setWindowTitle(f"Video Processor - {os.path.basename(filename)}")

    def open_project(self):
        """Open project file"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "Open Project", "", "Video Processor Projects (*.vpp);;All Files (*)"
        )
        if filename:
            self._load_project_from_file(filename)

    def _save_project_to_file(self, filename: str) -> bool:
        """Save project data to file"""
        try:
            # Get node graph data
            node_graph_data = self.node_graph.save_state() if hasattr(self.node_graph, 'save_state') else {}

            # Get settings
            settings = {
                'window_geometry': self.saveGeometry().data().hex(),
                'window_state': self.saveState().data().hex(),
                'theme': 'dark'
            }

            # Save project
            success = self.project_serializer.save_project(
                filename, node_graph_data, self.animation_controller,
                self.binding_manager, settings
            )

            if success:
                self.statusBar.showMessage(f"✓ Project saved to {os.path.basename(filename)}", 3000)
            else:
                self.statusBar.showMessage("❌ Failed to save project", 3000)

            return success

        except (OSError, IOError) as e:
            QMessageBox.critical(self, "Save Error", f"Failed to save project:\n{str(e)}")
            return False

    def _load_project_from_file(self, filename: str):
        """Load project data from file"""
        try:
            project_data = self.project_serializer.load_project(filename)
            if not project_data:
                return

            # Clear current project
            self.clear_graph()

            # Load node graph
            node_graph_data = project_data.get('node_graph', {})
            if hasattr(self.node_graph, 'load_state'):
                self.node_graph.load_state(node_graph_data)

            # Load animation
            animation_data = project_data.get('animation', {})
            self.animation_controller.load_from_dict(animation_data)

            # Load bindings
            bindings_data = project_data.get('bindings', {})
            # Create node getter function for binding restoration
            def get_node_by_id(node_id: str):
                # Find node by its object id (stored during save)
                for node in self.node_graph.nodes:
                    if str(id(node)) == node_id:
                        return node
                return None

            # Load bindings with node references
            self.binding_manager.load_bindings(bindings_data, get_node_by_id)

            # Load settings
            settings = project_data.get('settings', {})
            if 'window_geometry' in settings:
                self.restoreGeometry(bytes.fromhex(settings['window_geometry']))
            if 'window_state' in settings:
                self.restoreState(bytes.fromhex(settings['window_state']))

            self.current_project_file = filename
            self.setWindowTitle(f"Video Processor - {os.path.basename(filename)}")
            self.statusBar.showMessage(f"✓ Project loaded from {os.path.basename(filename)}", 3000)

        except (OSError, IOError, ValueError) as e:
            QMessageBox.critical(self, "Load Error", f"Failed to load project:\n{str(e)}")









