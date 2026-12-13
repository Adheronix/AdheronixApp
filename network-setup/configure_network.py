#!/usr/bin/env python3
"""Connect a Raspberry Pi, or add Wi-Fi to its mounted SD card. Python 3 only."""
import argparse
import getpass
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid


class SetupError(Exception):
    pass


def run(args, capture=False):
    result = subprocess.run(args, text=True, capture_output=capture, check=False)
    if result.returncode:
        # Do not include command arguments or secret-agent output in exceptions.
        raise SetupError("The network command failed. Check the message above and try again.")
    return result.stdout.strip() if capture else ""


def on_pi():
    model = Path('/proc/device-tree/model')
    return model.exists() and b'Raspberry Pi' in model.read_bytes()


def validate_ssid(ssid):
    if not 1 <= len(ssid.encode('utf-8')) <= 32 or any(ord(c) < 32 for c in ssid):
        raise SetupError('Wi-Fi names must contain 1–32 bytes and no control characters.')
    return ssid


def key_value(value):
    # GLib key-file string escapes, including leading/trailing spaces.
    return value.replace('\\', '\\\\').replace(' ', '\\s').replace('\t', '\\t').replace('\n', '\\n').replace('\r', '\\r')


def make_profile(ssid, password, hidden, profile_uuid):
    validate_ssid(ssid)
    # Offline setup supports WPA2-Personal and WPA2/WPA3 mixed networks.
    is_hex = bool(re.fullmatch(r'[0-9a-fA-F]{64}', password))
    if not is_hex and not (8 <= len(password) <= 63 and all(32 <= ord(c) <= 126 for c in password)):
        raise SetupError('Use a WPA2 password of 8–63 printable ASCII characters, or a 64-digit hex key.')
    return (
        '[connection]\n'
        f'id=MediBox Wi-Fi {profile_uuid[:8]}\nuuid={profile_uuid}\n'
        'type=wifi\nautoconnect=true\nautoconnect-priority=100\n\n'
        '[wifi]\nmode=infrastructure\n'
        f'ssid={key_value(ssid)}\nhidden={str(hidden).lower()}\n\n'
        '[wifi-security]\nkey-mgmt=wpa-psk\n'
        f'psk={key_value(password)}\npsk-flags=0\n\n'
        '[ipv4]\nmethod=auto\n\n[ipv6]\nmethod=auto\n'
    )


def validate_sd_root(root):
    root = Path(root).expanduser().resolve(strict=True)
    # Refuse the running laptop's disk, even if a subdirectory was supplied.
    if root == Path('/') or root.stat().st_dev == Path('/').stat().st_dev:
        raise SetupError('Select the Pi SD card rootfs partition, not a folder on the laptop disk.')
    if not os.path.ismount(root):
        raise SetupError('This must be the mount point of the Pi rootfs partition.')
    if not (root / 'etc/rpi-issue').is_file():
        raise SetupError('This does not look like Raspberry Pi OS rootfs. The bootfs partition is not enough.')
    nm_dir = root / 'etc/NetworkManager'
    target = nm_dir / 'system-connections'
    if not nm_dir.is_dir():
        raise SetupError('NetworkManager was not found on this card. This script requires a recent Raspberry Pi OS.')
    for path in (root / 'etc', nm_dir, target):
        if path.is_symlink():
            raise SetupError('Refusing a symbolic link in the configuration directory.')
    if not target.resolve().is_relative_to(root):
        raise SetupError('The configuration directory must stay on the SD card.')
    return target


def save_profile(directory, contents, profile_uuid):
    directory.mkdir(mode=0o700, parents=False, exist_ok=True)
    destination = directory / f'medibox-{profile_uuid}.nmconnection'
    # The file is private from creation. A fresh UUID avoids replacing saved networks.
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return destination


def configure_sd(root):
    directory = validate_sd_root(root)
    print('SD card identified. Existing saved networks will stay in place.')
    print('Use a WPA2-Personal or WPA2/WPA3 mixed network (ordinary router or phone hotspot).')
    ssid = validate_ssid(input('Wi-Fi name (exact spelling): '))
    password = getpass.getpass('Wi-Fi password (hidden): ')
    hidden = input('Is this a hidden network? [y/N]: ').strip().lower() == 'y'
    profile_uuid = str(uuid.uuid4())
    contents = make_profile(ssid, password, hidden, profile_uuid)
    destination = save_profile(directory, contents, profile_uuid)
    del password, contents
    print(f'Wi-Fi settings saved privately to {destination}')
    print('Safely eject the SD card, put it back in the powered-off Pi, then start the Pi.')
    print('This saves settings only; the connection has not been tested.')
    print('The existing Wi-Fi country setting is retained. If unset, configure it on the Pi with sudo raspi-config.')
    print('Once the Pi is online, try: ssh adelonix@adelonix.local')
    print('Robot controls: http://adelonix.local:8080 (if the existing MediBox service is running).')


def configure_pi():
    if not on_pi():
        raise SetupError('Run this mode on the Raspberry Pi, or use --sd-root on your Linux laptop.')
    if not shutil.which('nmcli'):
        raise SetupError('nmcli is missing. This script needs Raspberry Pi OS with NetworkManager.')
    if os.environ.get('SSH_CONNECTION') or os.environ.get('SSH_CLIENT'):
        print('Changing Wi-Fi may disconnect this SSH session. Reconnect using the Pi’s new address.')
        if input('Continue with the Wi-Fi change? [y/N]: ').strip().lower() != 'y':
            return
    country = input('Country code where the Pi is used (RW for Rwanda; Enter keeps current): ').strip().upper()
    if country:
        if not re.fullmatch('[A-Z]{2}', country):
            raise SetupError('Enter a two-letter country code, such as RW.')
        if not shutil.which('raspi-config'):
            raise SetupError('raspi-config is unavailable; set the Wi-Fi country through your OS settings.')
        run(['raspi-config', 'nonint', 'do_wifi_country', country])
    run(['nmcli', 'radio', 'wifi', 'on'])
    print('\nNearby networks:')
    run(['nmcli', '-f', 'DEVICE,TYPE,STATE', 'device', 'status'])
    interface = input('Wi-Fi interface [wlan0]: ').strip() or 'wlan0'
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', interface):
        raise SetupError('Invalid interface name.')
    run(['nmcli', '-f', 'IN-USE,SSID,SIGNAL,SECURITY', 'device', 'wifi', 'list', 'ifname', interface])
    ssid = validate_ssid(input('Wi-Fi name (exact spelling): '))
    hidden = input('Is this a hidden network? [y/N]: ').strip().lower() == 'y'
    command = ['nmcli', '--ask', '--wait', '45', 'device', 'wifi', 'connect', ssid, 'ifname', interface]
    if hidden:
        command.extend(['hidden', 'yes'])
    print('Enter the Wi-Fi password when prompted by NetworkManager.')
    # nmcli owns the secret prompt; no password appears in arguments or this script's logs.
    run(command)
    print('\nConnected. Network details:')
    run(['nmcli', '-f', 'GENERAL.STATE,IP4.ADDRESS,IP4.GATEWAY', 'device', 'show', interface])
    print('Local Wi-Fi connected; internet availability is a separate check.')
    print('On your phone on the same network, open http://adelonix.local:8080')
    print('If the hostname does not resolve, use http://<Pi-IP-address>:8080 instead.')
    print('The controller still requires the existing pairing code. No motor command was sent.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sd-root', type=Path, help='Mounted Pi rootfs partition on a Linux laptop, e.g. /media/USER/rootfs')
    args = parser.parse_args(argv)
    if not sys.stdin.isatty():
        raise SetupError('Run in an interactive terminal so passwords can be entered privately.')
    if os.geteuid() != 0:
        raise SetupError('Run with sudo: sudo python3 configure_network.py (add --sd-root PATH for an SD card).')
    if args.sd_root:
        configure_sd(args.sd_root)
    elif on_pi():
        configure_pi()
    else:
        print('Laptop mode: shut down the Pi, then insert its SD card into this Linux laptop.')
        print('Open the rootfs partition in Files. Do not format or reinstall the card.')
        root = input('Path to the mounted rootfs partition: ').strip()
        if not root:
            raise SetupError('No SD card path entered; nothing changed.')
        configure_sd(root)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (SetupError, OSError) as exc:
        print(f'Setup stopped: {exc}', file=sys.stderr)
        sys.exit(1)
    except (KeyboardInterrupt, EOFError):
        print('\nSetup cancelled.', file=sys.stderr)
        sys.exit(130)
