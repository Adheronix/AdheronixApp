"""Build the stopped-on-startup Uno wheel bench using the installed AVR toolchain."""
from pathlib import Path
import argparse
import subprocess

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--sketch', type=Path, default=root / 'wheel_bench.ino')
parser.add_argument('--output', type=Path, default=root / 'build')
parser.add_argument('--deps', type=Path, default=root / '.deps')
args = parser.parse_args()
packages = Path.home() / '.arduino15/packages/arduino'
tools = packages / 'tools/avr-gcc/7.3.0-atmel3.6.1-arduino7/bin'
platform = packages / 'hardware/avr/1.8.8'
core = platform / 'cores/arduino'
wire = platform / 'libraries/Wire/src'
motor = args.deps / 'Adafruit_Motor_Shield_V2_Library'
bus = args.deps / 'Adafruit_BusIO'
build = args.output
for path in (tools / 'avr-g++', core, wire, motor / 'Adafruit_MotorShield.cpp', bus / 'Adafruit_I2CDevice.cpp'):
    if not path.exists():
        raise SystemExit(f'Required tool or dependency is missing: {path}')
build.mkdir(exist_ok=True)
flags = ['-mmcu=atmega328p', '-DF_CPU=16000000L', '-DARDUINO=10819',
         '-DARDUINO_AVR_UNO', '-DARDUINO_ARCH_AVR', '-Os', '-ffunction-sections', '-fdata-sections']
for include in (core, platform / 'variants/standard', wire, motor, motor / 'utility', bus):
    flags.append('-I' + str(include))
sources = list(core.glob('*.c')) + list(core.glob('*.cpp')) + list(core.glob('*.S'))
sources += [wire / 'Wire.cpp', wire / 'utility/twi.c', motor / 'Adafruit_MotorShield.cpp',
            motor / 'utility/Adafruit_MS_PWMServoDriver.cpp', bus / 'Adafruit_I2CDevice.cpp', args.sketch]
objects = []
for index, source in enumerate(sources):
    obj = build / f'{index}-{source.name}.o'
    cpp = source.suffix in ('.cpp', '.ino')
    command = [str(tools / ('avr-g++' if cpp else 'avr-gcc')), *flags]
    if cpp:
        command += ['-std=gnu++11', '-fpermissive', '-fno-exceptions', '-fno-threadsafe-statics']
    if source.suffix == '.ino':
        command += ['-x', 'c++']
    subprocess.run([*command, '-c', str(source), '-o', str(obj)], check=True)
    objects.append(str(obj))
elf = build / (args.sketch.stem + '.elf')
subprocess.run([str(tools / 'avr-gcc'), '-mmcu=atmega328p', '-Wl,--gc-sections', '-o', str(elf), *objects, '-lm'], check=True)
subprocess.run([str(tools / 'avr-objcopy'), '-O', 'ihex', '-R', '.eeprom', str(elf), str(build / (args.sketch.stem + '.hex'))], check=True)
subprocess.run([str(tools / 'avr-size'), '--format=avr', '--mcu=atmega328p', str(elf)], check=True)
