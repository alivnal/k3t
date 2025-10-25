"""Timeline widget with interactive keyframe editing."""

from __future__ import annotations

from typing import Dict, List, Optional

from PyQt5.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QSlider,
    QPushButton,
    QLabel,
    QGraphicsView,
    QGraphicsScene,
    QGraphicsLineItem,
    QGraphicsEllipseItem,
    QMenu,
    QAction,
)
from PyQt5.QtCore import Qt, QRectF, QPointF, pyqtSignal, QTimer
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor
import math

from .keyframe import AnimationController, InterpolationMode, Keyframe


PLAY_SYMBOL = "\u25B6"  # ▶
PAUSE_SYMBOL = "\u23F8"  # ❚❚
STOP_SYMBOL = "\u25A0"  # ■

KEYFRAME_COLORS = {
    InterpolationMode.LINEAR: QColor(100, 180, 255),
    InterpolationMode.EASE_IN: QColor(130, 210, 140),
    InterpolationMode.EASE_OUT: QColor(255, 190, 120),
    InterpolationMode.EASE_IN_OUT: QColor(210, 140, 240),
    InterpolationMode.STEP: QColor(240, 220, 120),
    InterpolationMode.BEZIER: QColor(255, 150, 200),
}


class TimelineWidget(QWidget):
    """Interactive timeline widget bound to an AnimationController."""

    time_changed = pyqtSignal(float)
    keyframe_added = pyqtSignal(str, float, object)
    keyframe_removed = pyqtSignal(str, float)
    play_state_changed = pyqtSignal(bool)

    def __init__(self, animation_controller: AnimationController, binding_manager=None):
        super().__init__()
        self.animation_controller = animation_controller
        self.binding_manager = binding_manager

        self.current_time = 0.0
        self.zoom_level = 1.0
        self.pixels_per_second = 100.0
        self.default_duration = 10.0

        self._setup_ui()
        self._setup_timer()

        if self.binding_manager:
            self.binding_manager.register_change_listener(self.on_bindings_changed)

        self.on_bindings_changed()

    # ------------------------------------------------------------------ UI
    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        control_layout = QHBoxLayout()

        self.play_button = QPushButton(PLAY_SYMBOL)
        self.play_button.clicked.connect(self.toggle_play)
        control_layout.addWidget(self.play_button)

        self.stop_button = QPushButton(STOP_SYMBOL)
        self.stop_button.clicked.connect(self.stop_animation)
        control_layout.addWidget(self.stop_button)

        self.time_label = QLabel("00:00.000")
        control_layout.addWidget(self.time_label)

        control_layout.addStretch()

        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(10, 500)
        self.zoom_slider.setValue(100)
        self.zoom_slider.valueChanged.connect(self.set_zoom)
        control_layout.addWidget(QLabel("Zoom:"))
        control_layout.addWidget(self.zoom_slider)

        layout.addLayout(control_layout)

        self.timeline_view = TimelineGraphicsView(self)
        layout.addWidget(self.timeline_view)

    def _setup_timer(self) -> None:
        self.timer = QTimer()
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(16)

    # ---------------------------------------------------------------- Playback
    def toggle_play(self) -> None:
        if self.animation_controller.is_playing:
            self.animation_controller.pause()
            self.play_button.setText(PLAY_SYMBOL)
        else:
            self.animation_controller.play()
            self.play_button.setText(PAUSE_SYMBOL)

        self.play_state_changed.emit(self.animation_controller.is_playing)

    def stop_animation(self) -> None:
        self.animation_controller.stop()
        self.play_button.setText(PLAY_SYMBOL)
        self.update_time_display()
        self.timeline_view.refresh_time_cursor()
        self.time_changed.emit(self.current_time)

    def update_animation(self) -> None:
        previous_time = self.current_time
        self.animation_controller.update()
        self.current_time = self.animation_controller.current_time
        time_changed = abs(self.current_time - previous_time) > 1e-6

        if self.binding_manager and (self.animation_controller.is_playing or time_changed):
            self.binding_manager.update_all_bindings()

        if time_changed or self.animation_controller.is_playing:
            self.update_time_display()
            self.timeline_view.refresh_time_cursor()
            self.timeline_view.viewport().update()
            self.time_changed.emit(self.current_time)

    def update_time_display(self) -> None:
        minutes = int(self.current_time // 60)
        seconds = int(self.current_time % 60)
        milliseconds = int((self.current_time % 1) * 1000)
        self.time_label.setText(f"{minutes:02d}:{seconds:02d}.{milliseconds:03d}")
        self.timeline_view.refresh_time_cursor()

    def set_zoom(self, value: int) -> None:
        self.zoom_level = value / 100.0
        self.pixels_per_second = 100.0 * self.zoom_level
        self.timeline_view.reposition_handles()

    def seek_to_time(self, time: float) -> None:
        self.animation_controller.seek(time)
        self.current_time = self.animation_controller.current_time
        if self.binding_manager:
            self.binding_manager.update_all_bindings()
        self.update_time_display()
        self.timeline_view.refresh_time_cursor()

    # ---------------------------------------------------------------- Keyframes
    def add_keyframe_at_current_time(self, track_name: str, value: Optional[object] = None) -> None:
        track = self.animation_controller.tracks.get(track_name)
        if not track:
            return

        if value is None:
            value = track.get_value_at_time(self.current_time)

        track.add_keyframe(self.current_time, value)
        self.notify_keyframe_changed(refresh_handles=True)
        self.keyframe_added.emit(track_name, self.current_time, value)

    def add_keyframe_at_position(self, track_name: str, time: float, value: object) -> None:
        track = self.animation_controller.tracks.get(track_name)
        if not track:
            return

        track.add_keyframe(time, value)
        self.notify_keyframe_changed(refresh_handles=True)
        self.keyframe_added.emit(track_name, time, value)

    def update_keyframe(
        self,
        track_name: str,
        keyframe: Keyframe,
        time: float,
        value: float,
        *,
        handle: "KeyframeHandle" | None = None,
        commit: bool,
    ) -> None:
        track = self.animation_controller.tracks.get(track_name)
        if not track:
            return

        track.move_keyframe(keyframe, time)
        track.set_keyframe_value(keyframe, value)

        if commit:
            self.notify_keyframe_changed(refresh_handles=False)
        else:
            if self.binding_manager:
                self.binding_manager.update_all_bindings()
            self.timeline_view.reposition_handles(skip_handle=handle)

    # ---------------------------------------------------------------- Change notifications
    def notify_keyframe_changed(self, *, refresh_handles: bool) -> None:
        self.animation_controller._update_duration()
        if self.binding_manager:
            self.binding_manager.update_all_bindings()

        if refresh_handles:
            self.timeline_view.rebuild_handles()
        else:
            self.timeline_view.reposition_handles()

        self.timeline_view.refresh_time_cursor()

    def on_bindings_changed(self) -> None:
        self.notify_keyframe_changed(refresh_handles=True)


class TimelineGraphicsView(QGraphicsView):
    """Custom QGraphicsView for displaying and editing keyframes."""

    lane_top_margin = 50.0
    lane_height = 60.0
    lane_gap = 12.0
    keyframe_radius = 6.0

    def __init__(self, timeline_widget: TimelineWidget):
        super().__init__()
        self.timeline_widget = timeline_widget

        self.scene = QGraphicsScene()
        self.setScene(self.scene)

        self.setRenderHint(QPainter.Antialiasing)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.ClickFocus)
        self.setMouseTracking(True)

        self.track_order: List[str] = []
        self.track_ranges: Dict[str, tuple[float, float]] = {}
        self.keyframe_items: List[KeyframeHandle] = []

        self.time_cursor = QGraphicsLineItem()
        self.time_cursor.setPen(QPen(QColor(255, 100, 100), 2))
        self.time_cursor.setZValue(100)
        self.scene.addItem(self.time_cursor)

        self.rebuild_handles()

    # ---------------------------------------------------------------- Geometry helpers
    def time_to_x(self, time: float) -> float:
        return max(0.0, time * self.timeline_widget.pixels_per_second)

    def x_to_time(self, x: float) -> float:
        return max(0.0, x / self.timeline_widget.pixels_per_second)

    def get_lane_bounds(self, track_name: str) -> tuple[float, float]:
        if track_name not in self.track_order:
            self.track_order = list(self.timeline_widget.animation_controller.tracks.keys())
        try:
            index = self.track_order.index(track_name)
        except ValueError:
            index = len(self.track_order)
        top = self.lane_top_margin + index * (self.lane_height + self.lane_gap)
        bottom = top + self.lane_height
        return top, bottom

    def value_to_y(self, track_name: str, value: float) -> float:
        min_val, max_val = self.track_ranges.get(track_name, (0.0, 1.0))
        span = max_val - min_val if max_val != min_val else 1.0
        normalized = (value - min_val) / span
        normalized = max(0.0, min(1.0, normalized))
        top, bottom = self.get_lane_bounds(track_name)
        return bottom - normalized * self.lane_height

    def y_to_value(self, track_name: str, y: float) -> float:
        min_val, max_val = self.track_ranges.get(track_name, (0.0, 1.0))
        span = max_val - min_val if max_val != min_val else 1.0
        top, bottom = self.get_lane_bounds(track_name)
        normalized = 1.0 - (y - top) / self.lane_height
        normalized = max(0.0, min(1.0, normalized))
        return min_val + normalized * span

    def track_at_y(self, scene_y: float) -> Optional[str]:
        for name in self.track_order:
            top, bottom = self.get_lane_bounds(name)
            if top <= scene_y <= bottom:
                return name
        return None

    # ---------------------------------------------------------------- Scene management
    def clear_handles(self) -> None:
        for handle in self.keyframe_items:
            self.scene.removeItem(handle)
        self.keyframe_items.clear()

    def rebuild_handles(self) -> None:
        controller = self.timeline_widget.animation_controller
        self.track_order = list(controller.tracks.keys())
        self.track_ranges = {
            name: controller.tracks[name].get_value_range()
            for name in self.track_order
        }

        self.clear_handles()

        for track_name in self.track_order:
            track = controller.tracks[track_name]
            for keyframe in track.keyframes:
                if not isinstance(keyframe.value, (int, float)):
                    continue
                handle = KeyframeHandle(self, track_name, keyframe)
                handle.sync_to_keyframe()
                self.scene.addItem(handle)
                self.keyframe_items.append(handle)

        self.update_scene_rect()
        self.refresh_time_cursor()
        self.viewport().update()

    def reposition_handles(self, skip_handle: "KeyframeHandle" | None = None) -> None:
        controller = self.timeline_widget.animation_controller
        self.track_order = list(controller.tracks.keys())
        self.track_ranges = {
            name: controller.tracks[name].get_value_range()
            for name in self.track_order
        }

        survivors: List[KeyframeHandle] = []

        for handle in self.keyframe_items:
            track = controller.tracks.get(handle.track_name)
            if not track or handle.keyframe not in track.keyframes:
                self.scene.removeItem(handle)
                continue
            if handle is not skip_handle:
                handle.sync_to_keyframe()
            survivors.append(handle)

        self.keyframe_items = survivors
        self.update_scene_rect()
        self.refresh_time_cursor()
        self.viewport().update()

    def update_scene_rect(self) -> None:
        controller = self.timeline_widget.animation_controller
        max_key_time = 0.0
        for track in controller.tracks.values():
            if track.keyframes:
                max_key_time = max(max_key_time, max(kf.time for kf in track.keyframes))

        duration = max(
            controller.duration,
            self.timeline_widget.default_duration,
            self.timeline_widget.current_time + 1.0,
            max_key_time + 1.0,
        )

        width = max(800.0, duration * self.timeline_widget.pixels_per_second + 200.0)
        lane_count = max(len(self.track_order), 1)
        height = (
            self.lane_top_margin
            + lane_count * self.lane_height
            + max(0, lane_count - 1) * self.lane_gap
            + self.lane_gap
        )

        self.scene.setSceneRect(0.0, 0.0, width, height)

    def refresh_time_cursor(self) -> None:
        rect = self.scene.sceneRect()
        x = self.time_to_x(self.timeline_widget.current_time)
        self.time_cursor.setLine(x, rect.top(), x, rect.bottom())

    # ---------------------------------------------------------------- Drawing
    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:
        super().drawBackground(painter, rect)

        pixels_per_second = self.timeline_widget.pixels_per_second
        controller = self.timeline_widget.animation_controller
        duration = max(
            controller.duration,
            self.timeline_widget.default_duration,
            self.timeline_widget.current_time + 1.0,
        )

        start_second = max(0, int(math.floor(rect.left() / pixels_per_second)))
        end_second = int(math.ceil(rect.right() / pixels_per_second))

        painter.setPen(QPen(QColor(80, 80, 80), 1))
        for second in range(start_second, end_second + 1):
            x = second * pixels_per_second
            if x < rect.left() - pixels_per_second or x > rect.right() + pixels_per_second:
                continue
            painter.drawLine(int(x), int(rect.top()), int(x), int(rect.top()) + 20)
            painter.drawText(int(x) + 4, int(rect.top()) + 15, f"{second:02d}s")

        painter.setBrush(QBrush(QColor(50, 50, 50)))
        painter.setPen(QPen(QColor(65, 65, 65), 1))

        if not self.track_order:
            painter.setPen(QPen(QColor(160, 160, 160)))
            painter.drawText(
                int(rect.left()) + 12,
                int(rect.top()) + 60,
                "Bind a parameter (right-click) to start animating.",
            )
            return

        for name in self.track_order:
            top, bottom = self.get_lane_bounds(name)
            painter.setBrush(QBrush(QColor(50, 50, 50)))
            painter.drawRect(0, int(top), int(rect.right() - rect.left()), int(self.lane_height))
            painter.setPen(QPen(QColor(200, 200, 200)))
            painter.drawText(10, int(top + 20), name)
            painter.setPen(QPen(QColor(65, 65, 65), 1))

    # ---------------------------------------------------------------- Events
    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.setFocus()
        super().mousePressEvent(event)

        if event.button() == Qt.LeftButton and not self.itemAt(event.pos()):
            scene_pos = self.mapToScene(event.pos())
            time = self.x_to_time(scene_pos.x())
            self.timeline_widget.seek_to_time(time)

    def mouseDoubleClickEvent(self, event) -> None:
        scene_pos = self.mapToScene(event.pos())
        track_name = self.track_at_y(scene_pos.y())
        if track_name is not None:
            time = self.x_to_time(scene_pos.x())
            value = self.y_to_value(track_name, scene_pos.y())
            self.timeline_widget.add_keyframe_at_position(track_name, time, value)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def contextMenuEvent(self, event) -> None:
        if self.itemAt(event.pos()):
            super().contextMenuEvent(event)
            return

        scene_pos = self.mapToScene(event.pos())
        track_name = self.track_at_y(scene_pos.y())
        if track_name is None:
            return super().contextMenuEvent(event)

        time = self.x_to_time(scene_pos.x())
        value = self.y_to_value(track_name, scene_pos.y())

        menu = QMenu(self)

        def handle_add(track=track_name, t=time, v=value):
            self.timeline_widget.add_keyframe_at_position(track, t, v)

        add_action = QAction(f"Add Keyframe to {track_name}", self)
        add_action.triggered.connect(handle_add)
        menu.addAction(add_action)

        menu.exec_(event.globalPos())

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            self.delete_selected_keyframes()
            event.accept()
            return
        super().keyPressEvent(event)

    # ---------------------------------------------------------------- Operations
    def delete_selected_keyframes(self) -> None:
        removed = False
        controller = self.timeline_widget.animation_controller

        for handle in list(self.keyframe_items):
            if handle.isSelected():
                track = controller.tracks.get(handle.track_name)
                if not track:
                    continue
                time = handle.keyframe.time
                track.remove_keyframe(handle.keyframe)
                self.scene.removeItem(handle)
                self.keyframe_items.remove(handle)
                self.timeline_widget.keyframe_removed.emit(handle.track_name, time)
                removed = True

        if removed:
            self.timeline_widget.notify_keyframe_changed(refresh_handles=True)

    def handle_move_preview(self, handle: "KeyframeHandle", time: float, value: float) -> None:
        self.timeline_widget.update_keyframe(
            handle.track_name,
            handle.keyframe,
            time,
            value,
            handle=handle,
            commit=False,
        )

    def handle_move_commit(self, handle: "KeyframeHandle", time: float, value: float) -> None:
        self.timeline_widget.update_keyframe(
            handle.track_name,
            handle.keyframe,
            time,
            value,
            handle=None,
            commit=True,
        )

    def set_keyframe_interpolation(self, handle: "KeyframeHandle", mode: InterpolationMode) -> None:
        if handle.keyframe.interpolation == mode:
            return
        handle.keyframe.interpolation = mode
        if mode != InterpolationMode.BEZIER:
            handle.keyframe.ease_in = 0.0
            handle.keyframe.ease_out = 1.0
        handle.update_style()
        self.timeline_widget.notify_keyframe_changed(refresh_handles=False)


class KeyframeHandle(QGraphicsEllipseItem):
    """Draggable graphics item representing a keyframe."""

    def __init__(self, timeline_view: TimelineGraphicsView, track_name: str, keyframe: Keyframe):
        radius = timeline_view.keyframe_radius
        super().__init__(-radius, -radius, radius * 2, radius * 2)

        self.timeline_view = timeline_view
        self.track_name = track_name
        self.keyframe = keyframe
        self._block_changes = False

        self.setFlags(
            QGraphicsEllipseItem.ItemIsSelectable
            | QGraphicsEllipseItem.ItemIsMovable
            | QGraphicsEllipseItem.ItemSendsGeometryChanges
        )
        self.setCursor(Qt.OpenHandCursor)
        self.setZValue(50)

        self.update_style()

    # ---------------------------------------------------------------- Styling
    def update_style(self) -> None:
        color = KEYFRAME_COLORS.get(self.keyframe.interpolation, QColor(100, 200, 255))
        self.setBrush(QBrush(color))
        if self.isSelected():
            self.setPen(QPen(QColor(255, 255, 255), 2))
        else:
            self.setPen(QPen(QColor(30, 30, 30), 1))

    def sync_to_keyframe(self) -> None:
        self._block_changes = True
        x = self.timeline_view.time_to_x(self.keyframe.time)
        y = self.timeline_view.value_to_y(self.track_name, float(self.keyframe.value))
        self.setPos(QPointF(x, y))
        self._block_changes = False
        self.update_style()

    # ---------------------------------------------------------------- Events
    def itemChange(self, change, value):
        if self._block_changes:
            return super().itemChange(change, value)

        if change == QGraphicsEllipseItem.ItemPositionChange:
            new_pos: QPointF = value
            x = max(0.0, new_pos.x())
            top, bottom = self.timeline_view.get_lane_bounds(self.track_name)
            y = min(max(new_pos.y(), top), bottom)
            time = self.timeline_view.x_to_time(x)
            val = self.timeline_view.y_to_value(self.track_name, y)
            self.timeline_view.handle_move_preview(self, time, val)
            return QPointF(x, y)

        if change == QGraphicsEllipseItem.ItemPositionHasChanged:
            pos = self.pos()
            time = self.timeline_view.x_to_time(pos.x())
            val = self.timeline_view.y_to_value(self.track_name, pos.y())
            self.timeline_view.handle_move_commit(self, time, val)

        if change in (QGraphicsEllipseItem.ItemSelectedChange, QGraphicsEllipseItem.ItemSelectedHasChanged):
            self.update_style()

        return super().itemChange(change, value)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.setCursor(Qt.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        super().mouseReleaseEvent(event)
        self.setCursor(Qt.OpenHandCursor)

    def contextMenuEvent(self, event) -> None:
        menu = QMenu()

        interpolation_menu = menu.addMenu("Interpolation")
        for mode in InterpolationMode:
            label = mode.name.replace("_", " ").title()
            action = interpolation_menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(self.keyframe.interpolation == mode)
            action.triggered.connect(lambda checked, m=mode: self.timeline_view.set_keyframe_interpolation(self, m))

        menu.addSeparator()

        delete_action = menu.addAction("Delete Keyframe")
        delete_action.triggered.connect(lambda: self._delete_self())

        menu.exec_(event.screenPos().toPoint())

    def _delete_self(self) -> None:
        self.setSelected(True)
        self.timeline_view.delete_selected_keyframes()
