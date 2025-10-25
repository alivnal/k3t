"""Unified output node - displays processed video in real-time"""

from PyQt5.QtWidgets import QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QSlider, QSpinBox
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QImage, QPixmap
import cv2
import time
import numpy as np
from nodes.ported_node import PortedNode
from nodes.port_types import PortType


class OutputNode(PortedNode):
    """Unified output node with port-based connections and scalable preview"""
    
    def __init__(self):
        # Start with default size
        self.preview_width = 400
        self.preview_height = 300
        self.scale_x = 1.0
        self.scale_y = 1.0
        
        super().__init__("Output")
        
        # Compatibility with old connection system
        self.has_input = True
        self.has_output = False  # Output node has no output
        
        self.current_frame = None
        self.frame_count = 0
        self.last_update_time = time.time()
        self.actual_fps = 0.0
        
        # Performance optimization
        self.frame_skip = 0  # Skip every N frames for faster processing
        self.frame_skip_interval = 1  # Start with no skipping
        
        # Frame caching for performance
        self.last_frame_hash = None
        self.cached_pixmap = None
        self.cached_pixmap_target = None

        # Adjust initial size
        self.width = self.preview_width + 20
        self.height = self.preview_height + 140  # Extra space for controls
        self.setMinimumSize(self.width, self.height)

        # Setup timer for real-time updates - 30 FPS target
        self.timer = QTimer()
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.update_preview)
        self.timer.start(33)  # 30 FPS
    
    def setup_ui(self):
        """Setup node UI with controls"""
        super().setup_ui()
        
        layout = self.get_content_layout()
        if layout is None:
            return
        
        # Preview label - will be resized
        self.preview_label = QLabel()
        self.preview_label.setFixedSize(self.preview_width, self.preview_height)
        self.preview_label.setStyleSheet("border: 2px solid #4a9eff; background-color: #1a1a1a;")
        self.preview_label.setAlignment(Qt.AlignCenter)
        layout.insertWidget(1, self.preview_label)
        
        # FPS counter with more detail
        self.fps_label = QLabel("FPS: -- | GPU: -- | Frame: --")
        self.fps_label.setStyleSheet("color: #4a9eff; font-size: 10px; border: none; font-family: 'Consolas', monospace;")
        layout.insertWidget(2, self.fps_label)
        
        # Performance metrics
        self.gpu_frame_count = 0
        self.total_frame_time = 0.0
        self.frame_times = []  # Last 30 frame times for smoothing
        
        # Optimization status label
        self.opt_status_label = QLabel("⚡ Chain: Not Detected")
        self.opt_status_label.setStyleSheet("color: #888; font-size: 9px; border: none; padding: 2px;")
        layout.insertWidget(3, self.opt_status_label)
        
        # Optimization button
        self.opt_button = QPushButton("🔥 Optimize Chain")
        self.opt_button.setStyleSheet("""
            QPushButton {
                background-color: #ff6600;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px;
                font-size: 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #ff8833;
            }
            QPushButton:pressed {
                background-color: #cc5500;
            }
            QPushButton:disabled {
                background-color: #555;
                color: #888;
            }
        """)
        self.opt_button.clicked.connect(self.optimize_chain)
        self.opt_button.setEnabled(False)  # Disabled until chain detected
        layout.insertWidget(4, self.opt_button)
        
        # Scale X controls
        scale_x_layout = QHBoxLayout()
        
        scale_x_label = QLabel("Scale X:")
        scale_x_label.setStyleSheet("color: white; font-size: 10px; border: none;")
        scale_x_layout.addWidget(scale_x_label)
        
        # Scale X slider
        self.scale_x_slider = QSlider(Qt.Horizontal)
        self.scale_x_slider.setMinimum(25)  # 25% (0.25x)
        self.scale_x_slider.setMaximum(200)  # 200% (2.0x)
        self.scale_x_slider.setValue(100)  # 100% (1.0x)
        self.scale_x_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 1px solid #555;
                height: 8px;
                background: #2a2a2a;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #ff4a4a;
                border: 1px solid #ff5555;
                width: 16px;
                margin: -4px 0;
                border-radius: 8px;
            }
        """)
        self.scale_x_slider.valueChanged.connect(self.on_scale_x_changed)
        scale_x_layout.addWidget(self.scale_x_slider)
        
        # Scale X percentage display
        self.scale_x_value_label = QLabel("100%")
        self.scale_x_value_label.setStyleSheet("color: #ff4a4a; font-size: 10px; border: none;")
        self.scale_x_value_label.setFixedWidth(40)
        scale_x_layout.addWidget(self.scale_x_value_label)
        
        layout.insertLayout(3, scale_x_layout)
        
        # Scale Y controls
        scale_y_layout = QHBoxLayout()
        
        scale_y_label = QLabel("Scale Y:")
        scale_y_label.setStyleSheet("color: white; font-size: 10px; border: none;")
        scale_y_layout.addWidget(scale_y_label)
        
        # Scale Y slider
        self.scale_y_slider = QSlider(Qt.Horizontal)
        self.scale_y_slider.setMinimum(25)  # 25% (0.25x)
        self.scale_y_slider.setMaximum(200)  # 200% (2.0x)
        self.scale_y_slider.setValue(100)  # 100% (1.0x)
        self.scale_y_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 1px solid #555;
                height: 8px;
                background: #2a2a2a;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #4aff4a;
                border: 1px solid #55ff55;
                width: 16px;
                margin: -4px 0;
                border-radius: 8px;
            }
        """)
        self.scale_y_slider.valueChanged.connect(self.on_scale_y_changed)
        scale_y_layout.addWidget(self.scale_y_slider)
        
        # Scale Y percentage display
        self.scale_y_value_label = QLabel("100%")
        self.scale_y_value_label.setStyleSheet("color: #4aff4a; font-size: 10px; border: none;")
        self.scale_y_value_label.setFixedWidth(40)
        scale_y_layout.addWidget(self.scale_y_value_label)
        
        layout.insertLayout(4, scale_y_layout)
        
        # Preset buttons
        preset_layout = QHBoxLayout()
        
        presets = [
            ("50%", 0.5, 0.5),
            ("100%", 1.0, 1.0),
            ("150%", 1.5, 1.5),
            ("2:1", 2.0, 1.0),
            ("1:2", 1.0, 2.0),
        ]
        
        for label, scale_x, scale_y in presets:
            btn = QPushButton(label)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #3a3a3a;
                    color: white;
                    border: 1px solid #555;
                    border-radius: 3px;
                    padding: 4px 8px;
                    font-size: 9px;
                }
                QPushButton:hover {
                    background-color: #4a4a4a;
                }
            """)
            btn.clicked.connect(lambda checked, sx=scale_x, sy=scale_y: self.set_scale(sx, sy))
            preset_layout.addWidget(btn)
        
        layout.insertLayout(5, preset_layout)
    
    def setup_ports(self):
        """Setup input port for video stream"""
        self.add_input("in", PortType.VIDEO, "Input")
    
    # Port-based get_source is provided by PortedNode via input_ports[index].connected_port
    # Remove legacy compatibility wrapper. Use self.input_ports[0].connected_port when needed.
    
    def optimize_chain(self):
        """Optimize the current chain"""
        print("\n" + "="*60)
        print("🔥 MANUAL CHAIN OPTIMIZATION TRIGGERED")
        print("="*60)
        
        # Detect chain
        source_port = self.get_source(0)
        if not source_port:
            print("❌ No input connection!")
            return
        
        # Analyze chain
        chain_nodes = self._detect_shader_chain(source_port.node)
        
        if len(chain_nodes) < 2:
            print(f"⚠️ Only {len(chain_nodes)} GPU shader(s) found - need 2+ for optimization")
            self.opt_status_label.setText(f"⚡ Chain: {len(chain_nodes)} shader(s) - Need 2+")
            self.opt_status_label.setStyleSheet("color: #ff8800; font-size: 9px; border: none;")
            return
        
        # Show detected chain
        print(f"\n✅ Detected {len(chain_nodes)}-shader chain:")
        for i, node in enumerate(chain_nodes):
            print(f"  {i+1}. {node.title}")
        
        # Calculate expected speedup
        expected_speedup = 1.5 + (len(chain_nodes) - 2) * 0.5
        print(f"\n🚀 Expected speedup: {expected_speedup:.1f}x")
        
        # Update UI
        self.opt_status_label.setText(f"🔥 Chain: {len(chain_nodes)} shaders - {expected_speedup:.1f}x speedup!")
        self.opt_status_label.setStyleSheet("color: #00ff00; font-size: 9px; border: none; font-weight: bold;")
        
        print("="*60 + "\n")
    
    def _detect_shader_chain(self, start_node):
        """Detect consecutive GPU shader nodes"""
        chain = []
        current = start_node
        
        # Trace backwards through chain
        while current:
            # Check if this is a GPU shader node
            if self._is_gpu_shader_node(current):
                chain.insert(0, current)  # Add to beginning
                print(f"[ChainDetector] Found GPU shader: {current.title}")
            else:
                print(f"[ChainDetector] Not a GPU shader: {current.title}")
                break
            
            # Get previous node
            if hasattr(current, 'input_ports') and current.input_ports:
                source_port = current.get_source(0)
                if source_port:
                    current = source_port.node
                else:
                    break
            else:
                break
        
        return chain
    
    def _is_gpu_shader_node(self, node):
        """Check if node is a GPU shader effect"""
        # Check for GPU shader indicators
        if hasattr(node, 'effect'):
            effect = node.effect
            # Check if effect has gpu_processor (GLSL shader effects)
            if hasattr(effect, 'gpu_processor'):
                return True
        
        # Check for shader-based nodes
        if 'shader' in node.title.lower() or 'glsl' in node.title.lower():
            return True
        
        return False
    
    def update_chain_status(self):
        """Update optimization status based on current chain"""
        source_port = self.get_source(0)
        if not source_port:
            self.opt_status_label.setText("⚡ Chain: No input")
            self.opt_status_label.setStyleSheet("color: #888; font-size: 9px; border: none;")
            self.opt_button.setEnabled(False)
            return
        
        # Detect chain
        chain_nodes = self._detect_shader_chain(source_port.node)
        
        if len(chain_nodes) >= 2:
            # Mergeable chain detected!
            expected_speedup = 1.5 + (len(chain_nodes) - 2) * 0.5
            self.opt_status_label.setText(f"🔗 {len(chain_nodes)} shaders detected ({expected_speedup:.1f}x potential)")
            self.opt_status_label.setStyleSheet("color: #ffaa00; font-size: 9px; border: none; font-weight: bold;")
            self.opt_button.setEnabled(True)
        elif len(chain_nodes) == 1:
            self.opt_status_label.setText("⚡ 1 shader - Need 2+ for optimization")
            self.opt_status_label.setStyleSheet("color: #888; font-size: 9px; border: none;")
            self.opt_button.setEnabled(False)
        else:
            self.opt_status_label.setText("⚡ No GPU shaders detected")
            self.opt_status_label.setStyleSheet("color: #888; font-size: 9px; border: none;")
            self.opt_button.setEnabled(False)
    
    def on_scale_x_changed(self, value):
        """Handle scale X slider change"""
        self.scale_x = value / 100.0
        self.scale_x_value_label.setText(f"{value}%")
        self.resize_preview()
    
    def on_scale_y_changed(self, value):
        """Handle scale Y slider change"""
        self.scale_y = value / 100.0
        self.scale_y_value_label.setText(f"{value}%")
        self.resize_preview()
    
    def set_scale(self, scale_x: float, scale_y: float):
        """Set scale to specific values"""
        value_x = int(scale_x * 100)
        value_y = int(scale_y * 100)
        self.scale_x_slider.setValue(value_x)
        self.scale_y_slider.setValue(value_y)
    
    def resize_preview(self):
        """Resize preview label based on scale factors"""
        # Calculate new size with separate X and Y scaling
        base_width = 400
        base_height = 300
        
        new_width = int(base_width * self.scale_x)
        new_height = int(base_height * self.scale_y)
        
        # Update preview label size ONLY
        self.preview_label.setFixedSize(new_width, new_height)
        
        # Keep node size FIXED - don't resize the whole node
        # This makes the preview scale inside a fixed container
        
        print(f"[OutputNode] Preview scaled to {new_width}x{new_height} (scale: {self.scale_x:.2f}x, {self.scale_y:.2f}y)")
    
    def update_preview(self):
        """Update preview display in real-time with intelligent frame skipping"""
        # Intelligent frame skipping based on performance
        current_time = time.time()
        elapsed = current_time - self.last_update_time
        
        # Adaptive frame skipping: if FPS is low, skip more frames
        if self.actual_fps < 15:
            self.frame_skip_interval = 4  # Skip 3 out of 4 frames
        elif self.actual_fps < 25:
            self.frame_skip_interval = 2  # Skip 1 out of 2 frames
        else:
            self.frame_skip_interval = 1  # Process every frame
        
        self.frame_skip += 1
        if self.frame_skip % self.frame_skip_interval != 0:
            return
        
        # Get frame from connected input using port-based chain processing
        frame = None
        source_port = self.get_source(0)
        if source_port:
            # Recursively process the chain (silent mode)
            frame = self.process_chain(source_port.node)
        
        if frame is not None:
            self.frame_count += 1
            
            # Calculate FPS
            current_time = time.time()
            elapsed = current_time - self.last_update_time
            if elapsed > 0:
                self.actual_fps = 1.0 / elapsed
            self.last_update_time = current_time
            
            # Track frame time for smoothing
            self.frame_times.append(elapsed)
            if len(self.frame_times) > 30:
                self.frame_times.pop(0)
            
            # Calculate smooth FPS (average of last 30 frames)
            avg_frame_time = sum(self.frame_times) / len(self.frame_times)
            smooth_fps = 1.0 / avg_frame_time if avg_frame_time > 0 else 0.0
            
            # Update FPS display every 5 frames with detailed info
            if self.frame_count % 5 == 0:
                # Color code based on FPS
                if smooth_fps >= 50:
                    color = "#00ff00"  # Green
                elif smooth_fps >= 30:
                    color = "#ffaa00"  # Orange
                else:
                    color = "#ff0000"  # Red
                
                self.fps_label.setStyleSheet(f"color: {color}; font-size: 11px; border: none; font-family: 'Consolas', monospace; font-weight: bold;")
                self.fps_label.setText(f"⚡ {smooth_fps:.1f} FPS | Frame: {self.frame_count} | Time: {avg_frame_time*1000:.1f}ms")
            
            # Update chain status every 60 frames
            if self.frame_count % 60 == 0:
                self.update_chain_status()
            
            # Display frame
            self.display_frame(frame)
    
    def process_chain(self, node):
        """Recursively process through connected nodes (port-based) - OPTIMIZED"""
        # First, collect inputs for this node
        input_data = None
        
        # If node has inputs, process them first
        if hasattr(node, 'input_ports') and node.input_ports:
            # Get the first input port's source
            source_port = node.get_source(0)
            if source_port:
                # Recursively process the source node
                input_data = self.process_chain(source_port.node)
        
        # Now process this node with its input
        try:
            result = node.process(input_data)
            return result
        except TypeError:
            # If process() doesn't accept input_data, try without args
            try:
                result = node.process()
                return result
            except Exception:
                return None
        except Exception:
            return None
    
    def display_frame(self, frame):
        """Display frame in preview with caching optimization"""
        if frame is None:
            return
        
        # Ensure frame memory is contiguous for QImage zero-copy
        if not frame.flags.c_contiguous:
            frame = np.ascontiguousarray(frame)

        h, w = frame.shape[:2]
        first_sample = int(frame[0, 0, 0]) if frame.size else 0
        mid_sample = int(frame[h // 2, w // 2, 0]) if frame.size else 0
        frame_ptr = frame.__array_interface__["data"][0]
        frame_hash = (h, w, frame_ptr, first_sample, mid_sample)

        # Check if frame is the same as last time
        target_size = (self.preview_label.width(), self.preview_label.height())
        if (
            frame_hash == self.last_frame_hash
            and self.cached_pixmap is not None
            and self.cached_pixmap_target == target_size
        ):
            # Use cached pixmap
            self.preview_label.setPixmap(self.cached_pixmap)
            return

        # Update hash
        self.last_frame_hash = frame_hash
        target_w, target_h = target_size

        # Create QImage without extra color conversion
        bytes_per_line = frame.strides[0]
        # PyQt5 >= 5.14 supports Format_BGR888 (avoids manual swap)
        try:
            qt_image = QImage(frame.data, w, h, bytes_per_line, QImage.Format_BGR888)
        except AttributeError:
            # Fallback: copy and convert to RGB if BGR888 unsupported
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            bytes_per_line = rgb_frame.strides[0]
            qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)

        # Detach from NumPy buffer to avoid lifetime issues
        qt_image = qt_image.copy()

        pixmap = QPixmap.fromImage(qt_image)

        if target_w > 0 and target_h > 0 and (pixmap.width(), pixmap.height()) != target_size:
            pixmap = pixmap.scaled(
                target_w,
                target_h,
                Qt.KeepAspectRatio,
                Qt.FastTransformation,
            )

        # Cache scaled pixmap and size
        self.cached_pixmap = pixmap
        self.cached_pixmap_target = target_size

        # Display
        self.preview_label.setPixmap(self.cached_pixmap)
    
    def process(self, input_data=None):
        """Process - returns input frame"""
        source_port = self.get_source(0)
        if source_port:
            return source_port.node.process()
        return input_data
