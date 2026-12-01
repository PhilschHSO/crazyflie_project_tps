# Setup: Crazyflie 2.1 Brushless on Ubuntu 24.04

How to go from a fresh Ubuntu 24.04 install to the first flight with the
**Crazyflie 2.1 Brushless**.

Tested with: Ubuntu 24.04.5 LTS, Python 3.12.3, `cflib` 0.1.34, `cfclient` 2026.8.1.

---

## 1. Required hardware

| Item | Purpose |
|------|---------|
| Crazyflie 2.1 Brushless | the drone |
| Crazyradio 2.0 (or Crazyradio PA) | radio link PC ↔ drone |
| 1S LiPo batteries + charger | power |
| Micro-USB cable (with data lines) | firmware update / USB connection |
| optional: Flow Deck v2 / Lighthouse / Loco | positioning for autonomous flight |
| optional: gamepad (e.g. Xbox/PS controller) | manual flight in cfclient |

---

## 2. System packages

```bash
sudo apt update
sudo apt install -y git python3-venv python3-pip libxcb-cursor0
```

`libxcb-cursor0` is required by the cfclient Qt6 GUI; without it the window won't open.

---

## 3. USB permissions (udev rules)

Without these rules `cflib` can find neither the Crazyradio nor a Crazyflie
connected via USB. Typical error:
`The device has no langid (permission issue ...)`.

```bash
sudo groupadd -f plugdev
sudo usermod -a -G plugdev $USER
```

```bash
cat <<EOF | sudo tee /etc/udev/rules.d/99-bitcraze.rules > /dev/null
# Crazyradio (normal operation)
SUBSYSTEM=="usb", ATTRS{idVendor}=="1915", ATTRS{idProduct}=="7777", MODE="0664", GROUP="plugdev"
# Crazyradio bootloader
SUBSYSTEM=="usb", ATTRS{idVendor}=="1915", ATTRS{idProduct}=="0101", MODE="0664", GROUP="plugdev"
# Crazyflie over USB
SUBSYSTEM=="usb", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="5740", MODE="0664", GROUP="plugdev"
EOF
```

```bash
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Then **unplug and replug** the Crazyradio and the Crazyflie once. If you were
just added to the `plugdev` group, also log out and back in.

Check:

```bash
lsusb | grep -E '1915|0483'
```

- `1915:7777` → Crazyradio
- `0483:5740` → Crazyflie via USB

---

## 4. Python environment (cflib + cfclient)

Ubuntu 24.04 does not allow `pip install` into the system Python (PEP 668),
so use a virtual environment inside the repo:

```bash
cd ~/Crazyflie/crazyflie_project_tps
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install cflib cfclient
```

Tools installed in the venv:

| Command | Purpose |
|---------|---------|
| `cfclient` | GUI: connect, fly, parameters, logging, firmware update |
| `cfloader` | flash firmware from the command line |
| `cfheadless` | gamepad control without GUI |
| `cflib` (Python package) | custom scripts / analysis |

Check that everything is found (drone on, Crazyradio plugged in):

```bash
python -c "import cflib.crtp as c; c.init_drivers(); print(c.scan_interfaces())"
```

Expected output roughly: `[['radio://0/80/2M/E7E7E7E7E7', ''], ['usb://0', '']]`

---

## 5. Firmware update (important for Brushless)

The Brushless variant needs recent firmware; older releases don't support it
or only partially. Before the first flight:

1. Plug in the Crazyradio, power on the Crazyflie.
2. Start `cfclient`.
3. Menu **Connect → Bootloader**.
4. Connect to the Crazyflie via radio (or "cold boot": drone off, hold the
   power button ~3 s until the blue LEDs blink, then connect).
5. Under **Firmware source** pick the latest release and select the platform
   **Crazyflie 2.1 Brushless** (`cf21bl`).
6. Click **Program** and wait until it finishes (both STM32 *and* nRF51 get
   flashed). The drone reboots afterwards.

The Crazyradio 2.0 can be updated too: hold its button while plugging it in,
it then shows up as a USB drive. Copy the `.uf2` file from the Bitcraze
release page onto it.

---

## 6. First flight with cfclient

1. Insert the battery. The drone must sit **flat** on the ground until the
   self-test is done (propellers spin briefly, LEDs blink).
2. Start `cfclient`, **Scan** → choose `radio://0/80/2M/...` → **Connect**.
3. Select your gamepad under **Input device** and remap it under
   *Input device → Configure* if needed.
4. **Arming:** the Brushless version must be **armed** before takeoff
   (**Arm** button in the Flight tab, or via a gamepad mapping). The motors
   won't spin unless armed.
5. Apply thrust slowly. In assisted mode (with Flow Deck) you can use
   *Height hold* or *Hover*.

> **Safety:** The brushless motors are much stronger than on the regular 2.1.
> Keep your distance during first tests, use a net/cage and safety glasses if
> possible. Mount propellers only in the correct rotation direction (see the
> markings on the arms). Emergency stop in cfclient: disconnect, or map a
> kill switch on the gamepad.

---

## 7. First custom script (cflib)

Minimal example: connect, arm, take off, hover, land.
**Only run this with a Flow Deck or another positioning system.**

```python
import time
import cflib.crtp
from cflib.crazyflie import Crazyflie
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie
from cflib.positioning.motion_commander import MotionCommander
from cflib.utils import uri_helper

URI = uri_helper.uri_from_env(default="radio://0/80/2M/E7E7E7E7E7")

cflib.crtp.init_drivers()
with SyncCrazyflie(URI, cf=Crazyflie(rw_cache="./cache")) as scf:
    scf.cf.platform.send_arming_request(True)
    time.sleep(1.0)
    with MotionCommander(scf, default_height=0.5) as mc:
        time.sleep(3)
    # MotionCommander lands automatically when leaving the with block
```

More examples: <https://github.com/bitcraze/crazyflie-lib-python/tree/master/examples>

---

## 8. Optional: building the firmware yourself

Only needed if you work on the firmware itself:

```bash
sudo apt install -y make gcc-arm-none-eabi
git clone --recursive https://github.com/bitcraze/crazyflie-firmware.git
cd crazyflie-firmware
make cf21bl_defconfig
make -j$(nproc)
# put the Crazyflie into bootloader mode, then:
make cload
```

---

## 9. Troubleshooting

| Problem | Fix |
|---------|-----|
| `permission issue` / `no langid` | udev rules (section 3), replug devices, log out and back in |
| `Cannot find a Crazyradio Dongle` | Crazyradio not plugged in, or udev rules missing |
| Scan finds nothing | Drone on? Battery charged? Correct channel/address? Firmware up to date? |
| cfclient won't start (Qt/xcb error) | `sudo apt install libxcb-cursor0` |
| Motors don't spin | Drone not **armed**, or self-test failed (wasn't lying flat) |
| Unsure what the LEDs mean | see [leds.md](leds.md) |
| Sensors not calibrated (M1 blinks every 2 s) | see [calibration.md](calibration.md) |
| `externally-managed-environment` from pip | activate the venv (`source .venv/bin/activate`) |

---

## Links

- Bitcraze Getting Started (Brushless): <https://www.bitcraze.io/documentation/tutorials/getting-started-with-crazyflie-brushless/>
- USB permissions on Linux: <https://www.bitcraze.io/documentation/repository/crazyflie-lib-python/master/installation/usb_permissions/>
- cflib: <https://github.com/bitcraze/crazyflie-lib-python>
- cfclient: <https://github.com/bitcraze/crazyflie-clients-python>
- Firmware: <https://github.com/bitcraze/crazyflie-firmware>
