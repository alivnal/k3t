"""
Video Processor - Cables.gl Architecture
Main application with GUI and real-time preview
"""
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                              QHBoxLayout, QPushButton, QLabel, QFileDialog,
                              QComboBox, QSlider)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QImage, QPixmap
import cv2
import numpy as np

from core import Patch
from ops import VideoSourceOp, ShaderEffectOp, OutputOp
from video.plugin_manager import PluginManager


class CablesGLWindow(QMainWindow):
    """Main window with Cables.gl-style architecture"""
    
    def __init__(self, patch, plugin_manager):
        super().__init__()
        self.patch = patch
        self.plugin_manager = plugin_manager
        
        # Create ops
        self.video_source_op = patch.add_op(VideoSourceOp, "video_source")
        self.shader_effect_op = patch.add_op(ShaderEffectOp, "shader_effect")
        self.output_op = patch.add_op(OutputOp, "output")
        
        # Configure shader effect
        self.shader_effect_op.set_plugin_manager(plugin_manager)
        
        # Link ops
        patch.link("video_source", "texture", "shader_effect", "texture_in")
        patch.link("shader_effect", "texture_out", "output", "texture_in")
        
        # Setup frame callback
        self.output_op.set_frame_callback(self.on_frame_ready)
        
        # UI state
        self.current_video_path = None
        
        self.init_ui()
        self.setup_timer()
        
    def init_ui(self):
        """Initialize UI"""
        self.setWindowTitle("Video Processor - Cables.gl Architecture")
        self.setGeometry(100, 100, 900, 700)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        
        # Top controls
        controls_layout = QHBoxLayout()
        
        # Load video button
        self.load_btn = QPushButton("Load Video")
        self.load_btn.clicked.connect(self.load_video)
        controls_layout.addWidget(self.load_btn)
        
        # Effect selector
        effect_label = QLabel("Effect:")
        controls_layout.addWidget(effect_label)
        
        self.effect_combo = QComboBox()
        effects = self.plugin_manager.list_effects()
        self.effect_combo.addItems(effects)
        self.effect_combo.currentTextChanged.connect(self.change_effect)
        controls_layout.addWidget(self.effect_combo)
        
        # Intensity slider
        intensity_label = QLabel("Intensity:")
        controls_layout.addWidget(intensity_label)
        
        self.intensity_slider = QSlider(Qt.Horizontal)
        self.intensity_slider.setMinimum(0)
        self.intensity_slider.setMaximum(100)
        self.intensity_slider.setValue(100)
        self.intensity_slider.valueChanged.connect(self.change_intensity)
        controls_layout.addWidget(self.intensity_slider)
        
        self.intensity_value = QLabel("1.00")
        controls_layout.addWidget(self.intensity_value)
        
        controls_layout.addStretch()
        
        main_layout.addLayout(controls_layout)
        
        # Video info
        self.info_label = QLabel("Load a video to get started")
        self.info_label.setStyleSheet("color: #888; padding: 5px;")
        main_layout.addWidget(self.info_label)
        
        # Preview area
        self.preview_label = QLabel()
        self.preview_label.setMinimumSize(800, 600)
        self.preview_label.setStyleSheet("""
            QLabel {
                background-color: #1e1e1e;
                border: 2px solid #4a9eff;
                border-radius: 5px;
            }
        """)
        self.preview_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.preview_label)
        
        # Status bar
        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet("color: #4a9eff; padding: 5px;")
        main_layout.addWidget(self.status_label)
        
        # FPS counter
        self.fps_label = QLabel("FPS: 0")
        self.fps_label.setStyleSheet("color: #0f0; font-family: 'Consolas';")
        
        # Set default effect
        if effects:
            self.shader_effect_op.ports_in["effect_name"].set(effects[0])
            
    def setup_timer(self):
        """Setup 60 FPS timer"""
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(16)  # ~60 FPS
        
        # FPS tracking
        self.frame_times = []
        self.last_frame_time = cv2.getTickCount()
        
    def load_video(self):
        """Load video file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Video", "", "Video Files (*.mp4 *.avi *.mov *.mkv)"
        )
        
        if file_path:
            self.current_video_path = file_path
            self.video_source_op.ports_in["file_path"].set(file_path)
            self.status_label.setText(f"Loaded: {file_path}")
            
            # Update info
            width = self.video_source_op.get_output_value("width", 0)
            height = self.video_source_op.get_output_value("height", 0)
            fps = self.video_source_op.get_output_value("fps", 0)
            self.info_label.setText(f"Resolution: {width}x{height} @ {fps} FPS")
            
    def change_effect(self, effect_name: str):
        """Change effect"""
        if effect_name:
            self.shader_effect_op.ports_in["effect_name"].set(effect_name)
            self.status_label.setText(f"Effect: {effect_name}")
            
    def change_intensity(self, value: int):
        """Change intensity"""
        intensity = value / 100.0
        self.intensity_value.setText(f"{intensity:.2f}")
        self.shader_effect_op.ports_in["intensity"].set(intensity)
        
    def update_frame(self):
        """Update frame (60 FPS)"""
        # Trigger patch execution
        self.patch.execute()
        
    def on_frame_ready(self, frame):
        """Callback when frame is ready"""
        if frame is None:
            return
            
        # Calculate FPS
        current_time = cv2.getTickCount()
        time_diff = (current_time - self.last_frame_time) / cv2.getTickFrequency()
        self.last_frame_time = current_time
        
        if time_diff > 0:
            fps = 1.0 / time_diff
            self.frame_times.append(fps)
            if len(self.frame_times) > 30:
                self.frame_times.pop(0)
            avg_fps = np.mean(self.frame_times)
            self.fps_label.setText(f"FPS: {avg_fps:.1f}")
            
        # Display frame
        self.display_frame(frame)
        
    def display_frame(self, frame):
        """Display frame in preview"""
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Create QImage
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        
        # Scale to fit preview
        pixmap = QPixmap.fromImage(qt_image)
        scaled_pixmap = pixmap.scaled(
            self.preview_label.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        
        self.preview_label.setPixmap(scaled_pixmap)
        
        # Update FPS overlay
        status_text = f"{self.status_label.text()} | {self.fps_label.text()}"
        self.status_label.setText(status_text.split(' | ')[0] + f" | {self.fps_label.text()}")


def main():
    print("\n" + "="*60)
    print("Video Processor - Cables.gl Architecture")
    print("="*60 + "\n")
    
    # Load plugins
    print("[Main] Loading plugins...")
    plugin_manager = PluginManager()
    plugin_manager.discover_plugins()
    print(f"[Main] Loaded {len(plugin_manager.list_effects())} effects\n")
    
    # Create application
    app = QApplication(sys.argv)
    
    # Create patch
    print("[Main] Creating patch...")
    patch = Patch()
    
    # Create main window
    print("[Main] Creating main window...")
    window = CablesGLWindow(patch, plugin_manager)
    window.show()
    
    print("[Main] Ready!\n")
    print("="*60 + "\n")
    
    # Run
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
