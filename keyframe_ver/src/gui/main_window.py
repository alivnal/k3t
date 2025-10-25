"""
Main application window for the Video Processor
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QMenuBar, QStatusBar, QAction, QGraphicsView, QGraphicsScene, QLabel,
    QToolBar, QComboBox, QTreeWidget, QTreeWidgetItem, QTabWidget,
    QProgressBar, QSlider, QPushButton
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QKeySequence

from nodes.node_graph import NodeGraphWidget
from animation.timeline import TimelineWidget
from animation.keyframe import AnimationController, AnimationBindingManager
from gui.properties_panel import PropertiesPanel
from plugins.plugin_manager import PluginManager
from nodes.effect_nodes import EffectNodeBase, EffectNodeFactory


class MainWindow(QMainWindow):
    """Main application window"""

    def __init__(self):
        super().__init__()
        self.animation_controller = AnimationController()
        self.binding_manager = AnimationBindingManager(self.animation_controller)

        # Create plugin manager
        self.plugin_manager = PluginManager()

        self.init_ui()
        self.init_menu()
        self.init_status_bar()

        # Connect animation updates
        self.animation_controller.time_changed.connect(self.on_time_changed)

        # Add some test nodes
        self.add_test_nodes()

    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("Video Processor - Node Editor")
        self.setGeometry(100, 100, 1600, 1000)

        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Create main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Create toolbar
        self.create_toolbar()
        main_layout.addWidget(self.toolbar)

        # Create main work area with dockable panels
        self.create_main_work_area()
        main_layout.addWidget(self.main_splitter, 1)  # Give it stretch factor 1

        # Create status bar with timeline controls
        self.create_status_with_timeline()
        main_layout.addWidget(self.status_timeline_widget)

    def init_menu(self):
        """Initialize the menu bar"""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu('File')

        new_action = QAction('New', self)
        new_action.setShortcut(QKeySequence.New)
        file_menu.addAction(new_action)

        open_action = QAction('Open', self)
        open_action.setShortcut(QKeySequence.Open)
        file_menu.addAction(open_action)

        save_action = QAction('Save', self)
        save_action.setShortcut(QKeySequence.Save)
        file_menu.addAction(save_action)

        file_menu.addSeparator()

        exit_action = QAction('Exit', self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Edit menu
        edit_menu = menubar.addMenu('Edit')

        undo_action = QAction('Undo', self)
        undo_action.setShortcut(QKeySequence.Undo)
        edit_menu.addAction(undo_action)

        redo_action = QAction('Redo', self)
        redo_action.setShortcut(QKeySequence.Redo)
        edit_menu.addAction(redo_action)

        # Animation menu
        anim_menu = menubar.addMenu('Animation')

        play_action = QAction('Play/Pause', self)
        play_action.setShortcut(QKeySequence('Space'))
        play_action.triggered.connect(self.toggle_playback)
        anim_menu.addAction(play_action)

        stop_action = QAction('Stop', self)
        stop_action.triggered.connect(self.stop_playback)
        anim_menu.addAction(stop_action)

    def create_toolbar(self):
        """Create main toolbar"""
        from PyQt5.QtWidgets import QToolBar, QAction, QComboBox, QLabel

        self.toolbar = QToolBar()
        self.toolbar.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.toolbar.setMovable(False)

        # Node operations
        add_node_action = QAction("Add Node", self)
        self.toolbar.addAction(add_node_action)

        self.toolbar.addSeparator()

        # Playback controls
        play_action = QAction("▶", self)
        play_action.triggered.connect(self.toggle_playback)
        self.toolbar.addAction(play_action)

        pause_action = QAction("⏸", self)
        pause_action.triggered.connect(self.pause_playback)
        self.toolbar.addAction(pause_action)

        stop_action = QAction("⏹", self)
        stop_action.triggered.connect(self.stop_playback)
        self.toolbar.addAction(stop_action)

        self.toolbar.addSeparator()

        # Zoom controls
        zoom_in_action = QAction("🔍+", self)
        self.toolbar.addAction(zoom_in_action)

        zoom_out_action = QAction("🔍-", self)
        self.toolbar.addAction(zoom_out_action)

        zoom_fit_action = QAction("🔍□", self)
        self.toolbar.addAction(zoom_fit_action)

        self.toolbar.addSeparator()

        # View options
        self.view_combo = QComboBox()
        self.view_combo.addItems(["Node Graph", "Timeline", "Split View"])
        self.view_combo.currentTextChanged.connect(self.on_view_changed)
        self.toolbar.addWidget(QLabel("View:"))
        self.toolbar.addWidget(self.view_combo)

    def create_main_work_area(self):
        """Create the main work area with node graph and panels"""
        from PyQt5.QtWidgets import QTabWidget

        self.main_splitter = QSplitter(Qt.Horizontal)

        # Left panel - Node library/toolbox
        self.create_node_library()
        self.main_splitter.addWidget(self.node_library)

        # Center - Main canvas area
        self.create_main_canvas()
        self.main_splitter.addWidget(self.main_canvas)

        # Right panel - Properties and timeline
        self.create_right_panel()
        self.main_splitter.addWidget(self.right_panel)

        # Set splitter proportions
        self.main_splitter.setSizes([200, 1000, 300])

    def create_node_library(self):
        """Create node library panel"""
        from PyQt5.QtWidgets import QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget, QLabel

        library_widget = QWidget()
        library_layout = QVBoxLayout(library_widget)

        # Library title
        library_layout.addWidget(QLabel("Node Library"))

        # Node tree
        self.node_tree = QTreeWidget()
        self.node_tree.setHeaderLabel("Effects")

        # Add effect categories
        effects_root = QTreeWidgetItem(self.node_tree, ["Video Effects"])
        QTreeWidgetItem(effects_root, ["Brightness"])
        QTreeWidgetItem(effects_root, ["Blur"])
        QTreeWidgetItem(effects_root, ["Contrast"])
        QTreeWidgetItem(effects_root, ["Saturation"])

        generators_root = QTreeWidgetItem(self.node_tree, ["Generators"])
        QTreeWidgetItem(generators_root, ["Color"])
        QTreeWidgetItem(generators_root, ["Noise"])
        QTreeWidgetItem(generators_root, ["Gradient"])

        self.node_tree.expandAll()
        self.node_tree.itemDoubleClicked.connect(self.on_node_library_double_click)
        library_layout.addWidget(self.node_tree)

        self.node_library = library_widget

    def on_node_library_double_click(self, item, column):
        """Handle double-click on node library items"""
        effect_name = item.text(column)
        if effect_name in ["Brightness", "Blur", "Contrast", "Saturation"]:
            # Create the appropriate effect node
            effect_classes = self.plugin_manager.get_effect_classes()
            if effect_name in effect_classes:
                effect_class = effect_classes[effect_name]

                # Create wrapper class
                class EffectNodeWrapper(EffectNodeBase):
                    def __init__(self, binding_manager=None):
                        super().__init__(effect_class(), effect_name, binding_manager)

                # Add node to graph at a good position
                scene_rect = self.node_graph.view.sceneRect()
                center_x = scene_rect.center().x()
                center_y = scene_rect.center().y()
                self.node_graph.add_node(EffectNodeWrapper, (center_x, center_y))

    def create_main_canvas(self):
        """Create main canvas area"""
        from PyQt5.QtWidgets import QTabWidget, QWidget

        self.main_canvas = QTabWidget()

        # Node graph tab
        self.node_graph = NodeGraphWidget(self.binding_manager)
        self.main_canvas.addTab(self.node_graph, "Node Graph")

        # Connect node selection
        self.node_graph.node_selected.connect(self.on_node_selected)

    def create_right_panel(self):
        """Create right panel with properties and timeline"""
        from PyQt5.QtWidgets import QTabWidget

        self.right_panel = QTabWidget()

        # Properties tab
        self.properties_panel = PropertiesPanel()
        self.right_panel.addTab(self.properties_panel, "Properties")

        # Timeline tab
        self.timeline = TimelineWidget(self.animation_controller)
        self.right_panel.addTab(self.timeline, "Timeline")

        # Animation tab
        self.create_animation_panel()
        self.right_panel.addTab(self.animation_panel, "Animation")

    def create_animation_panel(self):
        """Create animation control panel"""
        from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QSlider, QHBoxLayout, QPushButton

        self.animation_panel = QWidget()
        layout = QVBoxLayout(self.animation_panel)

        # Animation controls
        layout.addWidget(QLabel("Animation Controls"))

        # Time controls
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("Current Time:"))
        self.time_display = QLabel("00:00:00.000")
        time_layout.addWidget(self.time_display)
        time_layout.addStretch()
        layout.addLayout(time_layout)

        # Playback speed
        speed_layout = QHBoxLayout()
        speed_layout.addWidget(QLabel("Speed:"))
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(1, 500)
        self.speed_slider.setValue(100)
        speed_layout.addWidget(self.speed_slider)
        layout.addLayout(speed_layout)

        # Keyframe operations
        keyframe_layout = QVBoxLayout()
        keyframe_layout.addWidget(QLabel("Keyframe Operations"))

        kf_buttons_layout = QHBoxLayout()
        add_kf_btn = QPushButton("Add Keyframe")
        kf_buttons_layout.addWidget(add_kf_btn)

        remove_kf_btn = QPushButton("Remove Keyframe")
        kf_buttons_layout.addWidget(remove_kf_btn)

        keyframe_layout.addLayout(kf_buttons_layout)
        layout.addLayout(keyframe_layout)

        layout.addStretch()

    def create_status_with_timeline(self):
        """Create status bar with integrated timeline controls"""
        from PyQt5.QtWidgets import QWidget, QHBoxLayout, QLabel, QProgressBar

        self.status_timeline_widget = QWidget()
        self.status_timeline_widget.setFixedHeight(40)
        layout = QHBoxLayout(self.status_timeline_widget)
        layout.setContentsMargins(5, 2, 5, 2)

        # Status info
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)

        layout.addStretch()

        # Timeline scrubber
        self.timeline_scrubber = QProgressBar()
        self.timeline_scrubber.setRange(0, 1000)
        self.timeline_scrubber.setFixedWidth(300)
        self.timeline_scrubber.setFixedHeight(20)
        layout.addWidget(self.timeline_scrubber)

        # Time display
        self.time_label = QLabel("00:00:00.000")
        layout.addWidget(self.time_label)

    def on_view_changed(self, view_type):
        """Handle view mode changes"""
        if view_type == "Node Graph":
            self.main_canvas.setCurrentIndex(0)
        elif view_type == "Timeline":
            self.right_panel.setCurrentIndex(1)
        elif view_type == "Split View":
            # Show both
            pass

    def pause_playback(self):
        """Pause animation playback"""
        self.animation_controller.pause()

    def on_time_changed(self, time):
        """Handle time changes from animation controller"""
        # Update time display
        minutes = int(time // 60)
        seconds = int(time % 60)
        milliseconds = int((time % 1) * 1000)
        time_str = f"{minutes:02d}:{seconds:02d}:{milliseconds:03d}"

        self.time_label.setText(time_str)
        self.time_display.setText(time_str)

        # Update timeline scrubber
        if self.animation_controller.duration > 0:
            progress = int((time / self.animation_controller.duration) * 1000)
            self.timeline_scrubber.setValue(progress)

        # Update status
        self.status_label.setText(f"Time: {time_str}")

        # Animation parameters are updated automatically through binding manager
        """Initialize the menu bar"""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu('File')

        new_action = QAction('New', self)
        new_action.setShortcut(QKeySequence.New)
        file_menu.addAction(new_action)

        open_action = QAction('Open', self)
        open_action.setShortcut(QKeySequence.Open)
        file_menu.addAction(open_action)

        save_action = QAction('Save', self)
        save_action.setShortcut(QKeySequence.Save)
        file_menu.addAction(save_action)

        file_menu.addSeparator()

        exit_action = QAction('Exit', self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Edit menu
        edit_menu = menubar.addMenu('Edit')

        undo_action = QAction('Undo', self)
        undo_action.setShortcut(QKeySequence.Undo)
        edit_menu.addAction(undo_action)

        redo_action = QAction('Redo', self)
        redo_action.setShortcut(QKeySequence.Redo)
        edit_menu.addAction(redo_action)

        # Animation menu
        anim_menu = menubar.addMenu('Animation')

        play_action = QAction('Play/Pause', self)
        play_action.setShortcut(QKeySequence('Space'))
        play_action.triggered.connect(self.toggle_playback)
        anim_menu.addAction(play_action)

        stop_action = QAction('Stop', self)
        stop_action.triggered.connect(self.stop_playback)
        anim_menu.addAction(stop_action)

    def init_status_bar(self):
        """Initialize the status bar - DEPRECATED: Now using integrated status/timeline"""
        pass

    def toggle_playback(self):
        """Toggle animation playback"""
        if self.animation_controller.is_playing:
            self.animation_controller.pause()
        else:
            self.animation_controller.play()

    def stop_playback(self):
        """Stop animation playback"""
        self.animation_controller.stop()

    def on_node_selected(self, node):
        """Handle node selection"""
        if node:
            self.properties_panel.show_node_properties(node)
        else:
            self.properties_panel.show_no_selection()

    def add_test_nodes(self):
        """Add some test nodes to the graph"""
        # Create effect node classes
        effect_classes = self.plugin_manager.get_effect_classes()

        y_pos = 50
        for effect_name, effect_class in effect_classes.items():
            # Create a wrapper class for this effect
            def create_wrapper_class(name, cls):
                class EffectNodeWrapper(EffectNodeBase):
                    def __init__(self, binding_manager=None):
                        super().__init__(cls(), name, binding_manager)
                return EffectNodeWrapper

            EffectNodeWrapper = create_wrapper_class(effect_name, effect_class)
            self.node_graph.add_node(EffectNodeWrapper, (50, y_pos))
            y_pos += 120