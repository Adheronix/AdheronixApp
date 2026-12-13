#!/usr/bin/env python3
"""Build the verified PCA9685/TB6612 controller, never the legacy V1 driver."""
from pathlib import Path
import subprocess
import sys
root = Path(__file__).resolve().parent
subprocess.run([sys.executable, str(root / 'i2c-wheel-bench/build.py'),
    '--sketch', str(root / 'motor_controller_i2c/motor_controller_i2c.ino'),
    '--output', str(root / 'build'), *sys.argv[1:]], check=True)
