"""
Properties panel for displaying and editing node parameters
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea,
    QFrame, QGroupBox
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont


class PropertiesPanel(QWidget):
    """Panel for displaying node properties and parameters"""

    def __init__(self):
        super().__init__()
        self.current_node = None

        self.init_ui()

    def init_ui(self):
        """Initialize the user interface"""
        layout = QVBoxLayout(self)

        # Title
        title_label = QLabel("Properties")
        title_label.setFont(QFont("Arial", 12, QFont.Bold))
        title_label.setStyleSheet("color: #cccccc; padding: 5px;")
        layout.addWidget(title_label)

        # Scroll area for properties
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        layout.addWidget(scroll_area)

        # Container for properties
        self.properties_container = QWidget()
        self.properties_layout = QVBoxLayout(self.properties_container)
        self.properties_layout.setAlignment(Qt.AlignTop)
        scroll_area.setWidget(self.properties_container)

        # Set background
        self.setStyleSheet("background-color: #2a2a2a; color: #cccccc;")
        self.properties_container.setStyleSheet("background-color: #2a2a2a; color: #cccccc;")

        # Initial message
        self.show_no_selection()

    def show_no_selection(self):
        """Show message when no node is selected"""
        self.clear_properties()

        message = QLabel("Select a node to view its properties")
        message.setStyleSheet("color: #888888; font-style: italic; padding: 20px;")
        message.setAlignment(Qt.AlignCenter)
        self.properties_layout.addWidget(message)

    def show_node_properties(self, node):
        """Show properties for the selected node"""
        self.current_node = node
        self.clear_properties()

        if not hasattr(node, 'parameter_controls') or not node.parameter_controls:
            no_params = QLabel("No parameters available")
            no_params.setStyleSheet("color: #888888; font-style: italic; padding: 10px;")
            self.properties_layout.addWidget(no_params)
            return

        # Node title
        title = QLabel(f"Node: {node.title}")
        title.setFont(QFont("Arial", 10, QFont.Bold))
        title.setStyleSheet("color: #ffffff; padding: 5px; border-bottom: 1px solid #555;")
        self.properties_layout.addWidget(title)

        # Add parameter controls
        for param_name, control_info in node.parameter_controls.items():
            self.add_parameter_control(param_name, control_info)

        # Add stretch to push controls to top
        self.properties_layout.addStretch()

    def add_parameter_control(self, param_name, control_info):
        """Add a parameter control to the properties panel"""
        # Parameter group
        param_frame = QFrame()
        param_frame.setFrameStyle(QFrame.Box)
        param_frame.setStyleSheet("border: 1px solid #555; border-radius: 3px; margin: 2px;")
        param_layout = QVBoxLayout(param_frame)
        param_layout.setContentsMargins(5, 5, 5, 5)

        # Parameter name
        name_label = QLabel(param_name.replace('_', ' ').title())
        name_label.setFont(QFont("Arial", 9, QFont.Bold))
        name_label.setStyleSheet("color: #cccccc;")
        param_layout.addWidget(name_label)

        # Control widget
        control_type = control_info['type']
        if control_type in ['float', 'int']:
            param_layout.addWidget(control_info['spinbox'])
        elif control_type == 'bool':
            param_layout.addWidget(control_info['checkbox'])

        self.properties_layout.addWidget(param_frame)

    def clear_properties(self):
        """Clear all properties from the panel"""
        while self.properties_layout.count():
            item = self.properties_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()