#!/usr/bin/env python3
"""
Test zoom coordinate transformations
"""
import sys
sys.path.insert(0, '.')

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QPointF
from gui.node_graph import NodeGraphWidget

def test_zoom():
    app = QApplication([])

    ng = NodeGraphWidget()
    print('Zoom level:', ng.zoom_level)
    print('Pan offset:', ng.pan_offset)

    # Test coordinate conversion
    screen_pos = QPointF(100, 100)
    world_pos = ng.screen_to_world(screen_pos)
    print(f'Screen {screen_pos} -> World: {world_pos}')

    back = ng.world_to_screen(world_pos)
    print(f'World {world_pos} -> Screen: {back}')

    # Test with zoom
    ng.zoom_level = 2.0
    world_pos_zoomed = ng.screen_to_world(screen_pos)
    print(f'With 2x zoom, Screen {screen_pos} -> World: {world_pos_zoomed}')

    back_zoomed = ng.world_to_screen(world_pos_zoomed)
    print(f'Back to screen: {back_zoomed}')

if __name__ == "__main__":
    test_zoom()