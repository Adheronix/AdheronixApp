# Reconnect the Adelonix MediBox to Wi-Fi

`configure_network.py` uses Python 3's standard library. Run it in an interactive terminal. Enter Wi-Fi credentials locally when prompted; do not send them in chat. It does not operate the motors, change GPIO wiring, replace the MediBox application, or enable SSH.

## If you can open a terminal on the Pi

Copy `configure_network.py` to the Pi, open its containing folder, and run:

```bash
sudo python3 configure_network.py
```

Choose the country where the Pi is physically used (`RW` for Rwanda), select the Wi-Fi interface (normally `wlan0`), and enter the exact network name. NetworkManager prompts privately for the password and saves the connection. If you are connected over SSH, changing Wi-Fi may end that session.

On success, the script displays the Pi's address. Local network connectivity does not establish internet connectivity. This mode requires Raspberry Pi OS with NetworkManager and `nmcli` (Bookworm or newer).

## If you only have your Linux laptop

Shut down the Pi and disconnect its power before removing its SD card. Insert the card into your Linux laptop. In Files, open the **rootfs** partition, containing folders such as `etc`, `home`, and `usr`. The smaller **bootfs** partition is insufficient. Do not format or reinstall the card.

Run from this folder on the laptop:

```bash
sudo python3 configure_network.py
```

The script detects that it is not on a Pi and asks for the rootfs mount path, for example `/media/YOUR_USER/rootfs` or `/run/media/YOUR_USER/rootfs`. You can also supply that path explicitly:

```bash
sudo python3 configure_network.py --sd-root /media/YOUR_USER/rootfs
```

Enter the Wi-Fi name, password, and whether the network is hidden. This mode supports **WPA2-Personal and WPA2/WPA3 mixed** networks, with automatic addresses (DHCP). Enterprise networks, captive portals and WPA3-only networks require setup through the Pi's own network tools. Use a regular router or phone hotspot for initial reconnection.

The script adds one private, root-owned connection profile to the card, with automatic connection enabled and priority 100. It preserves existing profiles; its filename contains a fresh UUID so it never overwrites another saved connection. NetworkManager stores the password in that protected file. The card must already have Raspberry Pi OS with NetworkManager, and its Wi-Fi country must already be configured. This mode retains that setting; if missing, configure it on the Pi using `sudo raspi-config` with a display/keyboard or Ethernet access.

Safely eject the card through Files, return it to the powered-off Pi, then power up. Allow about a minute for boot and Wi-Fi. Saving a profile does not test connection success. The script does not mount/unmount drives or reformat the card.

## Open the existing robot controller

Connect your phone/laptop to the same network as the Pi. Try:

- SSH: `ssh adelonix@adelonix.local` (existing username/hostname from the project notes).
- Phone control: `http://adelonix.local:8080`.
- If `.local` does not resolve, get the Pi's address from your router's connected-device list, then use `http://PI_ADDRESS:8080`.

The controller requires the previously configured private pairing code and the existing MediBox service to be running. A guest network or hotspot may prevent devices from reaching one another. Network setup alone does not resolve motor faults. The saved 21 November bench record shows serial commands were acknowledged but the owner reported no wheel movement; commanded motor output is not proof of rotation.

Once SSH is working, these read-only checks inspect the controller without moving the robot:

```bash
systemctl --user status medibox --no-pager
journalctl --user -u medibox -n 40 --no-pager
ls -l /dev/serial/by-id/
```

Do not share private pairing codes, API keys or full configuration files. Motor power and wheel movement need separate physical verification.

## Validation

```bash
python3 -m unittest discover -s network-setup -v
```

Run this from the project root. Tests use temporary files and mocked live commands. When `nmcli` is available, they also use its real **offline** keyfile parser without changing any network. A live Pi reconnection has not been tested by these checks.

References: [Raspberry Pi network configuration](https://www.raspberrypi.com/documentation/computers/configuration.html), [NetworkManager commands](https://networkmanager.pages.freedesktop.org/NetworkManager/NetworkManager/nmcli.html), [NetworkManager keyfile format and permissions](https://networkmanager.pages.freedesktop.org/NetworkManager/NetworkManager/nm-settings-keyfile.html).
