#!/usr/bin/env python3
"""
Video Processor - Node-based video effects editor with animation support
"""

import sys
import os
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from gui.main_window import MainWindow

def main():
    """Main application entry point"""
    # Enable high DPI scaling
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("Video Processor")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("VideoProcessor")

    # Create and show main window
    window = MainWindow()
    window.show()

    return app.exec_()

if __name__ == "__main__":
    sys.exit(main())