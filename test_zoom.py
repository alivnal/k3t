#!/usr/bin/env python3
"""
Test script to verify zoom functionality in NodeGraphWidget
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QPointF
from gui.node_graph import NodeGraphWidget

def test_zoom_functionality():
    """Test zoom and coordinate transformation functionality"""
    app = QApplication([])

    # Create widget
    widget = NodeGraphWidget()

    # Test initial zoom state
    assert widget.zoom_level == 1.0, f"Expected zoom_level=1.0, got {widget.zoom_level}"
    assert widget.pan_offset == QPointF(0, 0), f"Expected pan_offset=(0,0), got {widget.pan_offset}"

    # Test coordinate transformations
    screen_pos = QPointF(100, 100)
    world_pos = widget.screen_to_world(screen_pos)
    back_to_screen = widget.world_to_screen(world_pos)

    assert world_pos == screen_pos, f"Without zoom/pan, world_pos should equal screen_pos: {world_pos} != {screen_pos}"
    assert back_to_screen == screen_pos, f"Round trip should preserve coordinates: {back_to_screen} != {screen_pos}"

    # Test zoom
    widget.zoom_level = 2.0
    world_pos_zoomed = widget.screen_to_world(screen_pos)
    assert world_pos_zoomed == QPointF(50, 50), f"With 2x zoom, (100,100) should map to (50,50): {world_pos_zoomed}"

    back_to_screen_zoomed = widget.world_to_screen(world_pos_zoomed)
    assert back_to_screen_zoomed == screen_pos, f"Round trip with zoom should preserve: {back_to_screen_zoomed} != {screen_pos}"

    # Test pan
    widget.zoom_level = 1.0
    widget.pan_offset = QPointF(50, 50)
    world_pos_panned = widget.screen_to_world(screen_pos)
    assert world_pos_panned == QPointF(50, 50), f"With pan (50,50), (100,100) should map to (50,50): {world_pos_panned}"

    print("✅ All zoom and coordinate transformation tests passed!")
    return True

if __name__ == "__main__":
    test_zoom_functionality()