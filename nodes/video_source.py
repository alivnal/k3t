"""Video source node - loads video files (Port-based)"""

from PyQt5.QtWidgets import QPushButton, QLabel, QFileDialog
from PyQt5.QtCore import Qt
from nodes.ported_node import PortedNode
from nodes.port_types import PortType
import cv2
import os


class VideoSourceNode(PortedNode):
    """Node for loading video files with port-based output"""
    
    def __init__(self):
        self.video_path = None
        self.video_capture = None
        self.current_frame = None
        
        # Performance optimization: downscale factor
        self.downscale_factor = 0.5  # 50% size = 4x faster processing
        
        super().__init__("Video Source")
        
        # Compatibility attributes
        self.has_output = True
        self.has_input = False
        
        self.width = 280
        self.height = 160
        self.setFixedSize(self.width, self.height)
    
    def setup_ports(self):
        """Setup output port"""
        self.add_output("out", PortType.VIDEO, "Output")
        
    def setup_ui(self):
        """Setup UI controls"""
        super().setup_ui()

        layout = self.get_content_layout()
        if layout is None:
            return

        self.load_btn = QPushButton("Load Video")
        self.load_btn.setCursor(Qt.PointingHandCursor)
        self.load_btn.setStyleSheet("""
            QPushButton {
                background-color: #1e90ff;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 10px;
                font-weight: bold;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #46a9ff;
            }
            QPushButton:pressed {
                background-color: #1673c9;
            }
        """)
        self.load_btn.clicked.connect(self.load_video)
        layout.insertWidget(0, self.load_btn)

        self.status_label = QLabel("No video loaded")
        self.status_label.setStyleSheet("color: #b0b0b0; font-size: 10px; border: none;")
        layout.insertWidget(1, self.status_label)

    def get_parameters(self):
        """Return serializable parameters for project save"""
        return {
            'filename': self.video_path or "",
            'downscale_factor': self.downscale_factor,
        }

    def set_parameters(self, parameters):
        """Restore parameters from project load"""
        if not parameters:
            return

        # Restore downscale factor first so future loads use persisted value.
        if 'downscale_factor' in parameters:
            try:
                self.downscale_factor = float(parameters['downscale_factor'])
            except (TypeError, ValueError):
                pass

        filename = parameters.get('filename') or parameters.get('path')
        if filename:
            self._open_video(filename)
        else:
            # Update UI to reflect missing path when loading a project
            if hasattr(self, 'status_label'):
                self.status_label.setText("No video loaded")
                self.status_label.setStyleSheet("color: #888; font-size: 10px; border: none;")

    def load_video(self):
        """Open file dialog to load video"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Video File",
            "",
            "Video Files (*.mp4 *.avi *.mov *.mkv);;All Files (*.*)"
        )

        if file_path:
            success = self._open_video(file_path)
            if not success and hasattr(self, 'status_label'):
                self.status_label.setText("Failed to load")
                self.status_label.setStyleSheet("color: #a44; font-size: 10px; border: none;")

    def _open_video(self, file_path):
        """Load a video from disk and update node state"""
        resolved_path = os.path.abspath(file_path)
        if not os.path.exists(resolved_path):
            print(f"[VideoSource] File not found: {file_path}")
            return False

        # Release previous capture to avoid leaking handles
        if self.video_capture:
            self.video_capture.release()
            self.video_capture = None

        self.video_capture = cv2.VideoCapture(resolved_path)

        if self.video_capture.isOpened():
            self.video_path = resolved_path
            width = int(self.video_capture.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(self.video_capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = float(self.video_capture.get(cv2.CAP_PROP_FPS)) or 0.0

            fps_text = f"{fps:.0f}" if fps >= 1.0 else "--"
            if hasattr(self, 'status_label'):
                self.status_label.setText(f"{width}x{height} @ {fps_text} FPS")
                self.status_label.setStyleSheet("color: #4a4; font-size: 10px; border: none;")
            print(f"[VideoSource] Loaded: {resolved_path}")
            return True
        else:
            if hasattr(self, 'status_label'):
                self.status_label.setText("Failed to load")
                self.status_label.setStyleSheet("color: #a44; font-size: 10px; border: none;")
            print(f"[VideoSource] Failed to load: {resolved_path}")
            self.video_capture = None
            self.video_path = None
            return False

    def read_frame(self):
        """Read next frame from video with downscaling"""
        if self.video_capture and self.video_capture.isOpened():
            ret, frame = self.video_capture.read()
            if ret:
                # Downscale for performance (INTER_NEAREST = fastest)
                if self.downscale_factor < 1.0:
                    h, w = frame.shape[:2]
                    new_w = int(w * self.downscale_factor)
                    new_h = int(h * self.downscale_factor)
                    frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_NEAREST)
                
                self.current_frame = frame
                return frame
            else:
                # Loop video
                self.video_capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = self.video_capture.read()
                if ret:
                    # Downscale for performance (INTER_NEAREST = fastest)
                    if self.downscale_factor < 1.0:
                        h, w = frame.shape[:2]
                        new_w = int(w * self.downscale_factor)
                        new_h = int(h * self.downscale_factor)
                        frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_NEAREST)
                    
                    self.current_frame = frame
                    return frame
        return None
        
    def process(self, input_data=None):
        """Process and return current frame"""
        frame = self.read_frame()
        if frame is not None:
            return frame
        return None


