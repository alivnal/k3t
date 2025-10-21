"""
URGENT FIX: Make shader effects DRAMATICALLY visible by increasing default parameters
"""

import sys
from pathlib import Path
import re

# Files to fix
shader_file = Path("C:/Users/ialiu/Desktop/video-processor-python/plugins/advanced_glsl_shaders.py")

print("=" * 80)
print("🔧 FIXING SHADER DEFAULT PARAMETERS")
print("=" * 80)
print()

# Read file
with open(shader_file, 'r', encoding='utf-8') as f:
    content = f.read()

# Store original
backup_file = shader_file.with_suffix('.py.backup')
with open(backup_file, 'w', encoding='utf-8') as f:
    f.write(content)
print(f"✅ Backup created: {backup_file}")

# Fix WaveDistortion - increase amplitude
content = re.sub(
    r'"default":\s*0\.05,\s*# Wave amplitude',
    '"default": 0.25,  # Wave amplitude (INCREASED for visibility)',
    content
)
content = re.sub(
    r'"default":\s*0\.05,',
    '"default": 0.25,',
    content
)

# Fix Swirl - increase strength
content = re.sub(
    r'"default":\s*1\.0,\s*# Swirl strength',
    '"default": 3.0,  # Swirl strength (INCREASED for visibility)',
    content
)

# Fix RGB Split - increase offset  
content = re.sub(
    r'"default":\s*0\.02,\s*# Channel separation',
    '"default": 0.10,  # Channel separation (INCREASED for visibility)',
    content
)

# Fix Glitch - increase intensity
content = re.sub(
    r'"default":\s*0\.3,\s*# Glitch intensity',
    '"default": 0.7,  # Glitch intensity (INCREASED for visibility)',
    content
)

# Write fixed file
with open(shader_file, 'w', encoding='utf-8') as f:
    f.write(content)

print(f"✅ Fixed: {shader_file}")
print()
print("Changes made:")
print("  • WaveDistortion amplitude: 0.05 → 0.25 (5x increase)")
print("  • Swirl strength: 1.0 → 3.0 (3x increase)")
print("  • RGB Split offset: 0.02 → 0.10 (5x increase)")
print("  • Glitch intensity: 0.3 → 0.7 (2.3x increase)")
print()
print("=" * 80)
print("✅ RESTART THE PROGRAM TO SEE DRAMATIC EFFECTS!")
print("=" * 80)
