#!/usr/bin/env python3
"""First power-up checks for the diagnostics HAT, one piece at a time. No ROS needed.

Nothing on the HAT lights by itself: the WS2812B LEDs stay dark until the Orin sends
them colours over SPI (pin 19), and the OLED stays blank until software draws on it.
So "nothing turns on" is expected until these steps pass. Run them in order:

    python3 hat_bringup.py env        # is the Orin set up? (SPI, I2C, groups, Python modules)
    python3 hat_bringup.py buttons    # idle levels of SW1-SW6, then press each one
    python3 hat_bringup.py first      # light ONLY the first LED (D1, LiDAR) dim white
    python3 hat_bringup.py walk       # one LED at a time down all 74: finds a broken link
    python3 hat_bringup.py colours    # status row red, then green, then blue: checks GRB order
    python3 hat_bringup.py oled       # look for the OLED on I2C bus 7 at 0x3c
    python3 hat_bringup.py off        # all LEDs off

Pin map and LED order: diagnostic-hardware/pcb/orin_hat_diag/README.md.
"""

import os
import subprocess
import sys
import time

import hat_leds
from hat_leds import BUTTON_PINS, N_LEDS, N_STATUS, OFF

DIM_WHITE = (40, 40, 40)                # before brightness scaling; safe on the header's 5 V
I2C_BUS, OLED_ADDR = 7, 0x3C


def ok(msg):
    print(f"  [ OK ] {msg}")


def bad(msg, fix=None):
    print(f"  [FAIL] {msg}")
    if fix:
        print(f"         fix: {fix}")


def read(path):
    try:
        with open(path) as f:
            return f.read().strip("\x00\n ")
    except OSError:
        return None


def check_env():
    """Everything the other steps need. Each FAIL line says how to fix it."""
    print("Board")
    model = read("/proc/device-tree/model")
    print(f"  model: {model or 'unknown (not a Jetson?)'}")
    print(f"  L4T:   {read('/etc/nv_tegra_release') or 'unknown'}".splitlines()[0])

    print("SPI (LED data, header pin 19)")
    if os.path.isdir("/sys/module/spidev"):
        ok("spidev kernel module loaded")
    else:
        bad("spidev kernel module not loaded",
            "sudo modprobe spidev; echo spidev | sudo tee /etc/modules-load.d/spidev.conf")
    if os.path.exists("/dev/spidev0.0"):
        ok("/dev/spidev0.0 exists")
        if os.access("/dev/spidev0.0", os.R_OK | os.W_OK):
            ok("you can open /dev/spidev0.0")
        else:
            bad("no permission on /dev/spidev0.0", "run with sudo, or add a udev rule / gpio group")
    else:
        bad("/dev/spidev0.0 missing",
            "sudo /opt/nvidia/jetson-io/jetson-io.py -> Configure 40-pin header -> enable spi1, reboot")

    print("I2C (OLED, header pins 3/5)")
    if os.path.exists(f"/dev/i2c-{I2C_BUS}"):
        ok(f"/dev/i2c-{I2C_BUS} exists")
    else:
        bad(f"/dev/i2c-{I2C_BUS} missing", "sudo modprobe i2c-dev")

    print("Groups (log out and back in after usermod)")
    groups = subprocess.run(["id", "-nG"], capture_output=True, text=True).stdout.split()
    for g in ("gpio", "i2c"):
        (ok if g in groups else bad)(f"in group '{g}'" if g in groups else f"not in group '{g}'")
        if g not in groups:
            print(f"         fix: sudo usermod -aG {g} $USER")

    print("Python modules")
    for mod, fix in (("spidev", "sudo apt install python3-spidev"),
                     ("Jetson.GPIO", "sudo pip3 install Jetson.GPIO"),
                     ("luma.oled", "pip3 install luma.oled  (only needed for the OLED)")):
        try:
            __import__(mod)
            ok(mod)
        except Exception as e:      # Jetson.GPIO raises RuntimeError off-Jetson
            bad(f"{mod}: {e}", fix)


def check_buttons(seconds=20):
    """Idle must read HIGH (pulled up on the HAT). Then each press should show up once."""
    import Jetson.GPIO as GPIO
    GPIO.setwarnings(False)
    GPIO.setmode(GPIO.BOARD)
    for pin in BUTTON_PINS.values():
        GPIO.setup(pin, GPIO.IN)
    try:
        print("Idle levels (nothing pressed - all should be HIGH):")
        stuck = []
        for n, pin in BUTTON_PINS.items():
            high = GPIO.input(pin) == GPIO.HIGH
            print(f"  SW{n} pin {pin:2d}: {'HIGH' if high else 'LOW  <- stuck low'}")
            if not high:
                stuck.append(n)
        if stuck:
            print("  A LOW at idle: check that switch's 10k pull-up and 3.3 V, a solder bridge to GND,")
            print("  or (pins 12/13) that I2S / the second SPI bus are OFF in jetson-io.")

        print(f"\nPress each button SW1-SW6 once ({seconds} s)...")
        seen, last = set(), {n: True for n in BUTTON_PINS}
        end = time.time() + seconds
        while time.time() < end and len(seen) < len(BUTTON_PINS):
            for n, pin in BUTTON_PINS.items():
                high = GPIO.input(pin) == GPIO.HIGH
                if last[n] and not high and n not in stuck:
                    seen.add(n)
                    print(f"  SW{n} pressed (pin {BUTTON_PINS[n]})")
                last[n] = high
            time.sleep(0.01)
        missing = sorted(set(BUTTON_PINS) - seen - set(stuck))
        print("\nAll buttons work." if not missing and not stuck
              else f"\nNever saw: {', '.join(f'SW{n}' for n in missing) or '-'}"
                   f"   stuck low: {', '.join(f'SW{n}' for n in stuck) or '-'}")
    finally:
        GPIO.cleanup()


def light_first():
    leds = hat_leds.HatLeds(brightness=1.0)
    leds.pixels[0] = DIM_WHITE
    leds.show()
    print("D1 (LiDAR, top-left status LED) should now be dim white; everything else off.")
    print("If it stays dark: 5 V on C2? U1's output (pin 4) toggling on a scope? D1's DIN joint?")
    print("Run 'hat_bringup.py off' to clear it.")


def walk(delay=0.4):
    """Light each LED alone in chain order. The first one that stays dark marks the break:
    that LED, its DIN joint, or the DOUT of the one before it."""
    leds = hat_leds.HatLeds(brightness=1.0)
    try:
        for i in range(N_LEDS):
            leds.pixels = [OFF] * N_LEDS
            leds.pixels[i] = DIM_WHITE
            leds.show()
            where = (f"status {i} (D{i + 1})" if i < N_STATUS else
                     f"matrix row {(i - N_STATUS) // 8} col {(i - N_STATUS) % 8} (D{101 + i - N_STATUS})")
            print(f"  index {i:2d}: {where}")
            time.sleep(delay)
    finally:
        leds.close()
    print("Note the first index that did NOT light (or lit the wrong LED).")


def colours(hold=1.5):
    """Red, green, blue on the status row. Wrong colours mean the byte order is off."""
    leds = hat_leds.HatLeds(brightness=0.25)
    try:
        for name, rgb in (("RED", (255, 0, 0)), ("GREEN", (0, 255, 0)), ("BLUE", (0, 0, 255))):
            leds.pixels = [rgb] * N_STATUS + [OFF] * (N_LEDS - N_STATUS)
            leds.show()
            print(f"  status row should be {name}")
            time.sleep(hold)
    finally:
        leds.close()


def check_oled():
    try:
        out = subprocess.run(["i2cdetect", "-y", "-r", str(I2C_BUS)],
                             capture_output=True, text=True, timeout=10).stdout
    except FileNotFoundError:
        return bad("i2cdetect not installed", "sudo apt install i2c-tools")
    print(out)
    if f" {OLED_ADDR:02x}" in out:
        ok(f"device at 0x{OLED_ADDR:02x} - try: python3 hat_display.py --show-ip")
    else:
        bad(f"nothing at 0x{OLED_ADDR:02x}",
            "is the OLED module soldered to J2? its pin order GND, VCC, SCL, SDA?")


def main():
    steps = {"env": check_env, "buttons": check_buttons, "first": light_first, "walk": walk,
             "colours": colours, "colors": colours, "oled": check_oled,
             "off": lambda: hat_leds.HatLeds().close()}
    if len(sys.argv) != 2 or sys.argv[1] not in steps:
        print(__doc__)
        return 1
    steps[sys.argv[1]]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
