#!/usr/bin/env python3
"""Pi-side staged upgrade. Preserves private configuration and backs up Uno flash/EEPROM."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--motor-power-off', action='store_true', required=True)
    parser.parse_args()
    stage = Path(__file__).resolve().parent
    root = Path.home() / 'medibox'
    config_path = root / 'config.json'
    config = json.loads(config_path.read_text())
    sources = ('medibox.py', 'tag_follow.py', 'distance_filter.py', 'phone.html', 'wheel_map.py', 'test_medibox.py')
    for name in sources:
        if not (stage / name).is_file():
            raise SystemExit('Missing staged file: ' + name)
    firmware = stage / 'motor_controller_i2c.hex'
    if not firmware.is_file() or not firmware.read_text().startswith(':'):
        raise SystemExit('Staged I2C firmware missing')
    os.umask(0o077)
    backup = Path.home() / 'medibox-backups' / ('before-tag-follow-' + time.strftime('%Y%m%d-%H%M%S'))
    backup.mkdir(parents=True, mode=0o700)
    subprocess.run(['systemctl', '--user', 'stop', 'medibox'], check=True)
    def ignore_special(directory, names):
        return [name for name in names if not (stat.S_ISREG((Path(directory) / name).lstat().st_mode)
            or stat.S_ISDIR((Path(directory) / name).lstat().st_mode)
            or stat.S_ISLNK((Path(directory) / name).lstat().st_mode))]
    # lgpio creates a runtime notification FIFO in the working directory.
    shutil.copytree(root, backup / 'service', ignore=ignore_special, symlinks=True)
    avr = ['avrdude', '-A', '-p', 'atmega328p', '-c', 'arduino', '-b', '115200', '-P', config['serial_port']]
    # No erase, fuse, or EEPROM writes. Existing sketch is recoverable from the backup.
    subprocess.run([*avr, '-U', f'flash:r:{backup / "flash.bin"}:r',
                    '-U', f'eeprom:r:{backup / "eeprom.bin"}:r'], check=True)
    if (backup / 'flash.bin').stat().st_size != 32768 or (backup / 'eeprom.bin').stat().st_size != 1024:
        raise SystemExit('Incomplete Uno backup; service left stopped; no upload performed')
    checksums = {name: hashlib.sha256((backup / name).read_bytes()).hexdigest() for name in ('flash.bin', 'eeprom.bin')}
    (backup / 'sha256.json').write_text(json.dumps(checksums, indent=2))
    subprocess.run([*avr, '-D', '-U', f'flash:w:{firmware}:i'], check=True)
    for name in sources:
        shutil.copyfile(stage / name, root / name)
    config['max_speed'] = min(140, int(config.get('max_speed', 140)))
    config['speed'] = min(90, config['max_speed'])
    config.setdefault('motor_order', [1, 2, 3, 4])
    config.setdefault('motor_signs', [1, 1, 1, 1])
    config.setdefault('wheel_map_verified', False)
    config.setdefault('follow_tag_id', 23)
    temporary = config_path.with_suffix('.update.tmp')
    temporary.write_text(json.dumps(config, indent=2))
    temporary.chmod(0o600)
    temporary.replace(config_path)
    subprocess.run(['systemctl', '--user', 'start', 'medibox'], check=True)
    print('Installed local pairing and visual tag following. Private backup:', backup)
    print('Driving remains disabled until lifted-wheel mapping is completed.')


if __name__ == '__main__':
    main()
