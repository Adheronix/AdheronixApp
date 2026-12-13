"""Probe the I2C wheel bench; --motor explicitly requests one bounded wheel pulse."""
import argparse
import time
import serial
from serial.tools import list_ports

IDENTITY = 'MEDIBOX_I2C_WHEEL_BENCH_V1'


def collect(port, duration=1.2):
    lines = []
    deadline = time.monotonic() + duration
    while time.monotonic() < deadline:
        line = port.readline().decode('ascii', errors='replace').strip()
        if line:
            lines.append(line)
            print(line, flush=True)
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', help='Serial device; auto-detect one Arduino Uno R3 if omitted')
    parser.add_argument('--motor', type=int, choices=(1, 2, 3, 4))
    parser.add_argument('--speed', type=int, default=140)
    parser.add_argument('--milliseconds', type=int, default=400)
    parser.add_argument('--wheels-raised', action='store_true')
    args = parser.parse_args()
    if args.motor and not args.wheels_raised:
        parser.error('A movement test requires raised wheels and --wheels-raised.')
    if not 1 <= abs(args.speed) <= 160 or not 50 <= args.milliseconds <= 500:
        parser.error('Speed must be -160..-1 or 1..160; duration must be 50..500 ms.')
    if not args.port:
        matches = [port.device for port in list_ports.comports()
                   if port.vid in (0x2341, 0x2A03) and port.pid == 0x0043]
        if len(matches) != 1:
            parser.error('Connect one Uno R3, or select its device with --port.')
        args.port = matches[0]
    with serial.Serial(args.port, 115200, timeout=0.1, write_timeout=0.2, exclusive=True) as port:
        time.sleep(2.2)
        port.reset_input_buffer()
        try:
            port.write(b'STOP\nPING\nSTATUS\n')
            port.flush()
            replies = collect(port)
            if IDENTITY not in replies:
                raise SystemExit('Unexpected firmware. No wheel pulse requested.')
            if 'SHIELD READY ADDRESS 0x60 MOTOR 0 SPEED 0' not in replies:
                port.write(b'SCAN\n')
                collect(port, 2)
                raise SystemExit('Shield not ready at 0x60. No wheel pulse requested.')
            if not args.motor:
                port.write(b'SCAN\n')
                collect(port, 2)
                print('Probe complete. No wheel pulse requested.')
                return
            print(f'Testing M{args.motor}, speed {args.speed}, {args.milliseconds} ms.', flush=True)
            port.write(f'PULSE {args.motor} {args.speed} {args.milliseconds}\n'.encode('ascii'))
            port.flush()
            time.sleep(args.milliseconds / 1000 + 0.15)
            port.write(b'STATUS\n')
            replies = collect(port)
            if f'OK pulse M{args.motor}' not in replies or 'OK auto-stop' not in replies:
                raise SystemExit('Pulse acknowledgement/automatic stop was not confirmed.')
            if 'SHIELD READY ADDRESS 0x60 MOTOR 0 SPEED 0' not in replies:
                raise SystemExit('Stopped command state was not confirmed.')
            print('Automatic stop confirmed. Check the physical wheel result.')
        finally:
            port.write(b'STOP\n')
            port.flush()


if __name__ == '__main__':
    main()
