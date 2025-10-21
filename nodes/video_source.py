"""Video source node - loads video files (Port-based)"""

from PyQt5.QtWidgets import QPushButton, QLabel, QFileDialog, QVBoxLayout
from nodes.ported_node import PortedNode
from nodes.port_types import PortType
import cv2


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
        
        layout = self.findChild(QVBoxLayout)
        if not layout:
            return
        
        # Load button
        self.load_btn = QPushButton("📁 Load Video")
        self.load_btn.clicked.connect(self.load_video)
        layout.insertWidget(1, self.load_btn)
        
        # Status label
        self.status_label = QLabel("No video loaded")
        self.status_label.setStyleSheet("color: #888; font-size: 10px; border: none;")
        layout.insertWidget(2, self.status_label)
        
    def load_video(self):
        """Open file dialog to load video"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Video File",
            "",
            "Video Files (*.mp4 *.avi *.mov *.mkv);;All Files (*.*)"
        )
        
        if file_path:
            self.video_path = file_path
            self.video_capture = cv2.VideoCapture(file_path)
            
            if self.video_capture.isOpened():
                # Get video info
                width = int(self.video_capture.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(self.video_capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = int(self.video_capture.get(cv2.CAP_PROP_FPS))
                
                self.status_label.setText(f"{width}x{height} @ {fps} FPS")
                self.status_label.setStyleSheet("color: #4a4; font-size: 10px; border: none;")
                print(f"[VideoSource] Loaded: {file_path}")
            else:
                self.status_label.setText("Failed to load")
                self.status_label.setStyleSheet("color: #a44; font-size: 10px; border: none;")
                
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
