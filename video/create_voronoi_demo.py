"""
Create visual output of GPU Voronoi
"""

import cv2
from gpu_voronoi import get_gpu_voronoi


def create_voronoi_demo():
    """Create demo images of GPU Voronoi"""
    voronoi = get_gpu_voronoi()
    
    # Create images with different phases
    width, height = 1280, 720
    phases = [0.0, 1.0, 2.0, 3.0]
    
    for i, phase in enumerate(phases):
        img = voronoi.process(width, height, scale=10.0, phase=phase)
        filename = f"gpu_voronoi_demo_{i+1}.png"
        cv2.imwrite(filename, img)
        print(f"✅ Created: {filename}")
    
    print("\n🎯 Demo images created successfully!")


if __name__ == "__main__":
    create_voronoi_demo()
