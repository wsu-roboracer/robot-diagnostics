#!/usr/bin/env python3
"""Show the car's Wi-Fi address (e.g. 192.168.1.206) on the diagnostics HAT's OLED, large.

Display: 0.91" 128x32 SSD1306 OLED module on the HAT's J2 header, I2C7 = header pins
3 (SDA) / 5 (SCL) = /dev/i2c-7, address 0x3C. The address is drawn in the largest font
that fits the 128 px width (17 px for a 13-character address).

Setup on the Orin (once):
    sudo apt install python3-pil
    pip3 install luma.oled
    sudo usermod -aG i2c,gpio $USER           # then log out/in
    i2cdetect -y -r 7                          # the module should show up at 3c

    python3 hat_display.py --self-test         # no hardware needed
    python3 hat_display.py --show-ip           # show the address once (10 s)
    python3 hat_display.py --show-ip --seconds 0   # keep it on until Ctrl-C
    python3 hat_display.py --watch             # press SW2 to show it (Ctrl-C to stop)

The screen blanks again after SHOW_SECONDS so the OLED doesn't burn in. If the text comes out
upside down (it depends on which way the module's pins face), add --rotate 2.
"""

import argparse
import signal
import subprocess
import sys
import time

from hat_leds import BUTTON_PINS

I2C_PORT, I2C_ADDRESS = 7, 0x3C
WIDTH, HEIGHT = 128, 32
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"   # ships with Ubuntu
TRACKING = -1                             # px between characters: -1 gets 19 px text instead of 17
SHOW_SECONDS = 10
IP_BUTTON = 2                             # SW2, header pin 15


def parse_ip_addr(text):
    """`ip -4 -o addr show` output -> [(interface, address)], loopback and docker bridges skipped."""
    out = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 4 or parts[2] != "inet":
            continue
        name, addr = parts[1], parts[3].split("/")[0]
        if name == "lo" or name.startswith(("docker", "br-", "veth")):
            continue
        out.append((name, addr))
    return out


def ip_addresses():
    try:
        text = subprocess.run(["ip", "-4", "-o", "addr", "show"], capture_output=True, text=True,
                              timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return parse_ip_addr(text)


def wifi_address(addrs):
    """The address people type into a browser: the Wi-Fi (wl*) one, else the first one."""
    for name, addr in addrs:
        if name.startswith("wl"):
            return addr
    return addrs[0][1] if addrs else "no address"


def text_width(font, text):
    return sum(font.getlength(c) for c in text) + TRACKING * (len(text) - 1)


def fit_font(text, width=WIDTH, height=HEIGHT):
    """Largest FONT size whose `text` fits the screen; luma's small default if FONT is missing."""
    from PIL import ImageFont
    try:
        best = None
        for size in range(8, height + 1):
            font = ImageFont.truetype(FONT, size)
            top, bottom = font.getbbox(text)[1::2]
            if text_width(font, text) > width or bottom - top > height:
                break
            best = font
        return best or ImageFont.load_default()
    except OSError:
        return ImageFont.load_default()


class HatDisplay:
    def __init__(self, port=I2C_PORT, address=I2C_ADDRESS, rotate=0):
        from luma.core.interface.serial import i2c   # only needed on the Orin
        from luma.oled.device import ssd1306
        self.device = ssd1306(i2c(port=port, address=address), width=WIDTH, height=HEIGHT, rotate=rotate)
        self.device.clear()

    def show_big(self, text):
        """One line, as large as fits, centred."""
        from luma.core.render import canvas
        font = fit_font(text)
        top, bottom = font.getbbox(text)[1::2]
        x = (WIDTH - text_width(font, text)) / 2
        y = (HEIGHT - (bottom - top)) // 2 - top
        with canvas(self.device) as draw:
            for c in text:                # one at a time so TRACKING applies
                draw.text((x, y), c, font=font, fill="white")
                x += font.getlength(c) + TRACKING

    def clear(self):
        self.device.clear()


def show_ip(display, seconds=SHOW_SECONDS):
    """Show the address for `seconds`; 0 = until stopped (re-read every 10 s in case it changes)."""
    end = time.time() + seconds
    try:
        while seconds == 0 or time.time() < end:
            display.show_big(wifi_address(ip_addresses()))
            time.sleep(10 if seconds == 0 else min(10, max(0, end - time.time())))
    finally:
        display.clear()


def watch(display, button=IP_BUTTON):
    """Show the IP addresses each time `button` is pressed. Buttons are active low."""
    import Jetson.GPIO as GPIO
    pin = BUTTON_PINS[button]
    GPIO.setmode(GPIO.BOARD)
    GPIO.setup(pin, GPIO.IN)
    print("press SW%d (header pin %d) to show the IP addresses; Ctrl-C to stop" % (button, pin))
    try:
        while True:
            if GPIO.input(pin) == GPIO.LOW:
                show_ip(display)
                while GPIO.input(pin) == GPIO.LOW:        # wait for release
                    time.sleep(0.02)
            time.sleep(0.05)
    finally:
        display.clear()
        GPIO.cleanup(pin)


def self_test():
    """`python3 hat_display.py --self-test` - no Orin, no display, no luma."""
    sample = ("1: lo    inet 127.0.0.1/8 scope host lo\\       valid_lft forever\n"
              "3: wlan0    inet 192.168.1.42/24 brd 192.168.1.255 scope global dynamic wlan0\n"
              "4: docker0    inet 172.17.0.1/16 brd 172.17.255.255 scope global docker0\n"
              "5: eth0    inet 10.0.0.5/24 brd 10.0.0.255 scope global eth0\n")
    addrs = parse_ip_addr(sample)
    assert addrs == [("wlan0", "192.168.1.42"), ("eth0", "10.0.0.5")], addrs
    assert wifi_address(addrs) == "192.168.1.42"
    assert wifi_address([("enP8p1s0", "192.168.0.15"), ("wlP1p1s0", "192.168.1.206")]) == "192.168.1.206"
    assert wifi_address([("eth0", "10.0.0.5")]) == "10.0.0.5"
    assert wifi_address([]) == "no address"
    assert BUTTON_PINS[IP_BUTTON] == 15
    print("display self-test passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-test", action="store_true")
    mode.add_argument("--show-ip", action="store_true", help="show the address once")
    mode.add_argument("--watch", action="store_true", help="show the IP addresses when the button is pressed")
    ap.add_argument("--seconds", type=float, default=SHOW_SECONDS, help="--show-ip time, 0 = until stopped")
    ap.add_argument("--button", type=int, default=IP_BUTTON, choices=sorted(BUTTON_PINS))
    ap.add_argument("--port", type=int, default=I2C_PORT, help="I2C bus (default 7 = header pins 3/5)")
    ap.add_argument("--address", type=lambda v: int(v, 0), default=I2C_ADDRESS)
    ap.add_argument("--rotate", type=int, default=0, choices=(0, 2), help="2 = upside down")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return 0
    # kill / closed terminal / dropped ssh: exit through the finally blocks so the screen blanks
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, lambda *_: sys.exit(0))
    display = HatDisplay(args.port, args.address, args.rotate)
    if args.show_ip:
        show_ip(display, args.seconds)
    else:
        watch(display, args.button)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
