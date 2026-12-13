#!/usr/bin/env python3
"""Interactive lifted-wheel mapping for the confirmed I2C shield. Run on the Pi."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parent
FACING_POSITIONS = {'1': 'FR', '2': 'RR', '3': 'FL', '4': 'RL'}


def choose(prompt, answers, repeat):
    while True:
        value = input(prompt).strip().upper()
        if value == 'Q':
            raise RuntimeError('Cancelled; incomplete mapping was not saved')
        if value in answers:
            return value
        if value in ('', 'R'):
            repeat()
        else:
            print('Choose one of: ' + ' / '.join(answers) + '. Enter repeats the pulse; Q cancels.')


def main():
    import serial
    print('Stand in front: the ultrasonic sensor must face YOU throughout this test.')
    print('Use YOUR left/right, not the robot’s left/right:')
    print('  1 = wheel nearest you, on YOUR LEFT')
    print('  2 = wheel farther from you, on YOUR LEFT')
    print('  3 = wheel nearest you, on YOUR RIGHT')
    print('  4 = wheel farther from you, on YOUR RIGHT')
    print('Support the robot securely with ALL wheels clear. Keep the VIN jumper removed.')
    if input('With motor battery connected and wheels clear, type LIFTED to continue: ').strip() != 'LIFTED':
        return
    config_path = ROOT / 'config.json'
    config = json.loads(config_path.read_text())
    subprocess.run(['systemctl', '--user', 'stop', 'medibox'], check=True)
    positions = {}
    signs = {}
    link = None
    try:
        link = serial.Serial(config['serial_port'], 115200, timeout=0.15, write_timeout=0.2)
        time.sleep(2)
        link.reset_input_buffer()
        link.write(b'STOP\nPING\nSTATUS\n')
        until = time.monotonic() + 3
        replies = []
        while time.monotonic() < until:
            replies.append(link.readline().decode(errors='replace').strip())
        if 'MEDIBOX_MOTOR_I2C_V1' not in replies or not any(line.startswith('SHIELD READY') for line in replies):
            raise RuntimeError('Production I2C firmware or shield not ready; no pulse sent')
        for port in range(1, 5):
            def pulse():
                print(f'Watch M{port}: short 180 ms pulse. Hands clear.')
                link.reset_input_buffer()
                link.write(f'PULSE {port} 140 180\n'.encode())
                until = time.monotonic() + 0.8
                acknowledged = False
                while time.monotonic() < until:
                    reply = link.readline().decode(errors='replace').strip()
                    acknowledged = acknowledged or reply == f'OK pulse M{port}'
                link.write(b'STOP\n')
                if not acknowledged:
                    raise RuntimeError('No pulse acknowledgement; mapping was not saved')
            if input(f'Press Enter to test M{port}, or Q to cancel: ').strip().upper() == 'Q':
                raise RuntimeError('Cancelled; incomplete mapping was not saved')
            pulse()
            available = {key: value for key, value in FACING_POSITIONS.items() if value not in positions}
            number = choose('Which wheel moved? 1 / 2 / 3 / 4 (Enter = repeat): ', available, pulse)
            position = FACING_POSITIONS[number]
            print('Now watch the RUBBER AT THE VERY TOP of that tyre, not the axle.')
            print('Does that top rubber start moving TOWARD YOU (T), or AWAY FROM YOU (A)?')
            forward = choose('T / A (Enter = repeat the short pulse): ', ('T', 'A'), pulse)
            positions[position] = port
            signs[position] = 1 if forward == 'T' else -1
        order = ('FL', 'RL', 'FR', 'RR')
        config['motor_order'] = [positions[p] for p in order]
        config['motor_signs'] = [signs[p] for p in order]
        config['wheel_map_verified'] = True
        backup = ROOT / ('config.pre-wheel-map-' + time.strftime('%Y%m%d-%H%M%S') + '.json')
        shutil.copyfile(config_path, backup)
        backup.chmod(0o600)
        temporary = config_path.with_suffix('.mapping.tmp')
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as stream:
            json.dump(config, stream, indent=2)
        temporary.replace(config_path)
        print('Saved wheel map:', config['motor_order'], 'polarity:', config['motor_signs'])
        print('Keep wheels lifted for the app arrow/STOP check before any floor test.')
    finally:
        if link:
            try:
                link.write(b'STOP\n')
            finally:
                link.close()
        subprocess.run(['systemctl', '--user', 'start', 'medibox'], check=True)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, KeyboardInterrupt) as exc:
        print(str(exc) or 'Cancelled; no incomplete mapping saved')
