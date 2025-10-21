#!/usr/bin/env python3
"""
Video Processor - Real-Time Node-Based Video Effects
Entry point for the application
"""

import sys
from PyQt5.QtWidgets import QApplication
from gui.main_window import MainWindow
from video.plugin_manager import PluginManager


def main():
    """Initialize and run the application"""
    print("[Main] Creating QApplication...")
    app = QApplication(sys.argv)
    app.setApplicationName("Video Processor")
    app.setOrganizationName("VideoProcessor")
    
    # Initialize plugin system
    print("[Main] Loading plugins...")
    plugin_manager = PluginManager("plugins")
    plugin_manager.discover_plugins()
    
    print("[Main] Creating MainWindow...")
    # Create and show main window
    window = MainWindow(plugin_manager=plugin_manager)
    
    print("[Main] Showing window...")
    window.show()
    
    print("[Main] Starting event loop...")
    # Start event loop
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
