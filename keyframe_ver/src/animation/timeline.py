"""
Timeline widget for animation editing
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGraphicsView, QGraphicsScene,
    QGraphicsRectItem, QGraphicsLineItem, QPushButton, QLabel, QSlider
)
from PyQt5.QtCore import Qt, QRectF, QPointF, pyqtSignal, QTimer
from PyQt5.QtGui import QPen, QBrush, QColor, QPainter, QFont

from animation.keyframe import AnimationController


class TimelineWidget(QWidget):
    """Widget for timeline and keyframe editing"""

    keyframe_added = pyqtSignal(str, float, object)  # track_name, time, value

    def __init__(self, animation_controller):
        super().__init__()
        self.animation_controller = animation_controller
        self.current_time = 0.0
        self.pixels_per_second = 50.0

        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        """Initialize the user interface"""
        layout = QVBoxLayout(self)

        # Control bar
        control_layout = QHBoxLayout()

        self.play_button = QPushButton("▶")
        self.play_button.clicked.connect(self.toggle_playback)
        control_layout.addWidget(self.play_button)

        self.stop_button = QPushButton("⏹")
        self.stop_button.clicked.connect(self.stop_playback)
        control_layout.addWidget(self.stop_button)

        self.time_label = QLabel("00:00:00.000")
        control_layout.addWidget(self.time_label)

        control_layout.addStretch()
        layout.addLayout(control_layout)

        # Timeline view
        self.timeline_view = TimelineGraphicsView(self)
        layout.addWidget(self.timeline_view)

    def connect_signals(self):
        """Connect signals"""
        self.animation_controller.time_changed.connect(self.on_time_changed)
        self.animation_controller.playback_started.connect(self.on_playback_started)
        self.animation_controller.playback_stopped.connect(self.on_playback_stopped)

    def toggle_playback(self):
        """Toggle animation playback"""
        if self.animation_controller.is_playing:
            self.animation_controller.pause()
        else:
            self.animation_controller.play()

    def stop_playback(self):
        """Stop animation playback"""
        self.animation_controller.stop()

    def on_time_changed(self, time):
        """Handle time changes"""
        self.current_time = time
        self.update_time_display()
        self.timeline_view.update()

    def on_playback_started(self):
        """Handle playback start"""
        self.play_button.setText("⏸")

    def on_playback_stopped(self):
        """Handle playback stop"""
        self.play_button.setText("▶")

    def update_time_display(self):
        """Update the time display label"""
        minutes = int(self.current_time // 60)
        seconds = int(self.current_time % 60)
        milliseconds = int((self.current_time % 1) * 1000)
        self.time_label.setText("08d")

    def add_keyframe_at_current_time(self, track_name: str, value: object = None):
        """Add keyframe at current time"""
        if track_name not in self.animation_controller.tracks:
            return

        track = self.animation_controller.tracks[track_name]
        if value is None:
            value = track.get_value_at_time(self.current_time)

        track.add_keyframe(self.current_time, value)
        self.keyframe_added.emit(track_name, self.current_time, value)
        self.timeline_view.update()


class TimelineGraphicsView(QGraphicsView):
    """Graphics view for timeline visualization"""

    def __init__(self, timeline_widget):
        super().__init__()
        self.timeline_widget = timeline_widget
        self.scene = QGraphicsScene()
        self.setScene(self.scene)

        self.setRenderHint(QPainter.Antialiasing)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        # Enable context menus
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.setMouseTracking(True)

        self.init_scene()

    def init_scene(self):
        """Initialize the scene"""
        self.scene.setBackgroundBrush(QColor(40, 40, 40))

        # Set scene rect
        self.scene.setSceneRect(0, 0, 2000, 400)

    def drawBackground(self, painter, rect):
        """Draw timeline background"""
        super().drawBackground(painter, rect)

        # Draw time markers
        painter.setPen(QPen(QColor(100, 100, 100), 1))
        pixels_per_second = self.timeline_widget.pixels_per_second

        for second in range(0, int(rect.right() / pixels_per_second) + 1):
            x = second * pixels_per_second
            if x >= rect.left() and x <= rect.right():
                painter.drawLine(int(x), 0, int(x), 30)

                # Draw time label
                painter.setPen(QPen(Qt.white))
                painter.drawText(int(x + 5), 20, f"{second}s")
                painter.setPen(QPen(QColor(100, 100, 100), 1))

        # Draw track lanes
        painter.setPen(QPen(QColor(60, 60, 60), 1))
        tracks = list(self.timeline_widget.animation_controller.tracks.keys())
        for i, track_name in enumerate(tracks):
            y = 30 + i * 45
            painter.fillRect(rect.left(), y, rect.width(), 40, QColor(50, 50, 50))

            # Draw track name
            painter.setPen(QPen(Qt.white))
            painter.drawText(10, y + 25, track_name)
            painter.setPen(QPen(QColor(60, 60, 60), 1))

    def drawForeground(self, painter, rect):
        """Draw keyframes and playhead"""
        # Draw playhead
        current_time = self.timeline_widget.current_time
        x = current_time * self.timeline_widget.pixels_per_second

        painter.setPen(QPen(QColor(255, 100, 100), 3))
        painter.drawLine(int(x), 0, int(x), int(self.scene.height()))

        # Draw keyframes
        tracks = list(self.timeline_widget.animation_controller.tracks.keys())
        for i, track_name in enumerate(tracks):
            track = self.timeline_widget.animation_controller.tracks[track_name]
            y = 30 + i * 45 + 20

            painter.setPen(QPen(QColor(100, 200, 255), 2))
            painter.setBrush(QBrush(QColor(100, 200, 255)))

            for keyframe in track.keyframes:
                kx = keyframe.time * self.timeline_widget.pixels_per_second
                painter.drawEllipse(int(kx - 5), int(y - 5), 10, 10)

    def mousePressEvent(self, event):
        """Handle mouse press events"""
        if event.button() == Qt.LeftButton:
            # Seek to clicked time
            scene_pos = self.mapToScene(event.pos())
            time = scene_pos.x() / self.timeline_widget.pixels_per_second
            self.timeline_widget.animation_controller.seek(time)
        else:
            super().mousePressEvent(event)

    def contextMenuEvent(self, event):
        """Show context menu"""
        scene_pos = self.mapToScene(event.pos())
        time = scene_pos.x() / self.timeline_widget.pixels_per_second
        track_y = scene_pos.y() - 30

        # Find which track was clicked
        track_index = int(track_y // 45)
        track_names = list(self.timeline_widget.animation_controller.tracks.keys())

        if 0 <= track_index < len(track_names):
            track_name = track_names[track_index]

            menu = QMenu(self)

            # Add keyframe action
            add_action = QAction(f"Add Keyframe to {track_name}", self)
            add_action.triggered.connect(
                lambda: self.timeline_widget.add_keyframe_at_current_time(track_name)
            )
            menu.addAction(add_action)

            menu.exec_(self.mapToGlobal(event.pos()))