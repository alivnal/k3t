"""
Dark Theme Stylesheet - Blender-Inspired Professional Dark UI
"""

DARK_THEME = """
/* ============================================
   MAIN WINDOW & GLOBAL STYLES
   ============================================ */
QMainWindow, QWidget {
    background-color: #1e1e1e;
    color: #d4d4d4;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 11px;
}

/* ============================================
   MENU BAR
   ============================================ */
QMenuBar {
    background-color: #252526;
    color: #cccccc;
    border-bottom: 1px solid #3e3e42;
    padding: 2px;
}

QMenuBar::item {
    background-color: transparent;
    padding: 4px 12px;
    border-radius: 3px;
}

QMenuBar::item:selected {
    background-color: #37373d;
}

QMenuBar::item:pressed {
    background-color: #094771;
}

QMenu {
    background-color: #252526;
    color: #cccccc;
    border: 1px solid #454545;
    padding: 4px;
}

QMenu::item {
    padding: 6px 30px 6px 20px;
    border-radius: 3px;
}

QMenu::item:selected {
    background-color: #094771;
}

QMenu::separator {
    height: 1px;
    background-color: #454545;
    margin: 4px 8px;
}

/* ============================================
   TOOLBAR & BUTTONS
   ============================================ */
QPushButton {
    background-color: #3c3c3c;
    color: #d4d4d4;
    border: 1px solid #555555;
    border-radius: 4px;
    padding: 6px 16px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #505050;
    border-color: #6c6c6c;
}

QPushButton:pressed {
    background-color: #2a2a2a;
    border-color: #0e639c;
}

QPushButton:disabled {
    background-color: #2d2d2d;
    color: #6c6c6c;
    border-color: #3e3e42;
}

/* ============================================
   STATUS BAR
   ============================================ */
QStatusBar {
    background-color: #007acc;
    color: white;
    font-weight: 500;
    border-top: 1px solid #0e639c;
    padding: 4px;
}

QStatusBar::item {
    border: none;
}

/* ============================================
   LABELS
   ============================================ */
QLabel {
    color: #d4d4d4;
    background-color: transparent;
    border: none;
}

/* ============================================
   SLIDERS
   ============================================ */
QSlider::groove:horizontal {
    background-color: #3e3e42;
    height: 6px;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background-color: #007acc;
    width: 14px;
    height: 14px;
    margin: -4px 0;
    border-radius: 7px;
}

QSlider::handle:horizontal:hover {
    background-color: #1c97ea;
}

QSlider::add-page:horizontal {
    background-color: #3e3e42;
}

QSlider::sub-page:horizontal {
    background-color: #007acc;
}

/* ============================================
   COMBOBOX (DROPDOWN)
   ============================================ */
QComboBox {
    background-color: #3c3c3c;
    color: #d4d4d4;
    border: 1px solid #555555;
    border-radius: 4px;
    padding: 4px 8px;
    min-width: 120px;
}

QComboBox:hover {
    border-color: #6c6c6c;
}

QComboBox:on {
    border-color: #007acc;
}

QComboBox::drop-down {
    border: none;
    width: 20px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #d4d4d4;
    margin-right: 5px;
}

QComboBox QAbstractItemView {
    background-color: #252526;
    color: #d4d4d4;
    border: 1px solid #454545;
    selection-background-color: #094771;
    outline: none;
}

/* ============================================
   CHECKBOXES
   ============================================ */
QCheckBox {
    color: #d4d4d4;
    spacing: 8px;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    background-color: #3c3c3c;
    border: 1px solid #555555;
    border-radius: 3px;
}

QCheckBox::indicator:hover {
    border-color: #6c6c6c;
}

QCheckBox::indicator:checked {
    background-color: #007acc;
    border-color: #007acc;
    image: none;
}

/* ============================================
   SCROLLBARS
   ============================================ */
QScrollBar:vertical {
    background-color: #1e1e1e;
    width: 14px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background-color: #555555;
    min-height: 30px;
    border-radius: 7px;
    margin: 2px;
}

QScrollBar::handle:vertical:hover {
    background-color: #6c6c6c;
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    background-color: #1e1e1e;
    height: 14px;
    margin: 0;
}

QScrollBar::handle:horizontal {
    background-color: #555555;
    min-width: 30px;
    border-radius: 7px;
    margin: 2px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #6c6c6c;
}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* ============================================
   SPLITTER
   ============================================ */
QSplitter::handle {
    background-color: #3e3e42;
}

QSplitter::handle:hover {
    background-color: #007acc;
}

QSplitter::handle:horizontal {
    width: 2px;
}

QSplitter::handle:vertical {
    height: 2px;
}

/* ============================================
   LINE EDIT (TEXT INPUT)
   ============================================ */
QLineEdit {
    background-color: #3c3c3c;
    color: #d4d4d4;
    border: 1px solid #555555;
    border-radius: 4px;
    padding: 4px 8px;
}

QLineEdit:focus {
    border-color: #007acc;
}

QLineEdit:disabled {
    background-color: #2d2d2d;
    color: #6c6c6c;
}

/* ============================================
   TOOLTIPS
   ============================================ */
QToolTip {
    background-color: #252526;
    color: #d4d4d4;
    border: 1px solid #454545;
    padding: 6px;
    border-radius: 4px;
}
"""

# Node-specific styles
NODE_STYLE = """
/* Default node box */
background-color: #2d2d30;
border: 2px solid #3e3e42;
border-radius: 6px;
"""

NODE_STYLE_SELECTED = """
background-color: #2d2d30;
border: 2px solid #007acc;
border-radius: 6px;
"""

NODE_STYLE_ERROR = """
background-color: #2d2d30;
border: 2px solid #f48771;
border-radius: 6px;
"""

NODE_HEADER_STYLE = """
background-color: #37373d;
color: #d4d4d4;
font-weight: bold;
font-size: 12px;
padding: 6px 10px;
border: none;
border-top-left-radius: 4px;
border-top-right-radius: 4px;
"""

NODE_PARAMETER_LABEL = """
color: #cccccc;
font-size: 10px;
background-color: transparent;
border: none;
padding: 2px 4px;
"""

NODE_PARAMETER_VALUE = """
color: #4fc3f7;
font-size: 10px;
font-weight: bold;
background-color: transparent;
border: none;
padding: 2px 4px;
"""
