# Testing the diagnostics HAT

How to turn the HAT off early, test one part at a time, and turn it back on.

The commands are for **robot 6** (`f1-wsu-6`), with the scripts in `~/diag`. Run them in a terminal on the car, for example over SSH. Wiring, pin numbers and the LED map are in the [board README](pcb/orin_hat_diag/README.md); how the `hat-run` service works is in the [prototype README](../prototype/README.md#diagnostics-hat).

## Before you test: stop the service

The `hat-run` service lights the HAT for 5 minutes after each bringup starts. **Stop it before running any test**, even if the board is dark: it takes over the LEDs again at the next bringup, and two scripts driving the board overwrite each other.

```bash
systemctl --user stop hat-run
cd ~/diag
```

This also turns the board off, so it is all you need if you only want it off before the 5 minutes are up.

When you are done, [turn it back on](#when-you-are-done).

## Quick reference

Run from `~/diag`, with the service stopped.

| To test | Run | Needs bringup |
|---|---|---|
| Orin setup (SPI, I2C, groups, Python modules) | `python3 hat_bringup.py env` | No |
| First LED only | `python3 hat_bringup.py first` | No |
| Every LED, one at a time | `python3 hat_bringup.py walk` | No |
| Status LED colours | `python3 hat_bringup.py colours` | No |
| Status LEDs and matrix together | `python3 hat_leds.py --demo` | No |
| Status LEDs with live data | `python3 hat_status_leds.py` | Yes |
| Matrix with live LiDAR | `python3 hat_obstacle_matrix.py` | Yes |
| Buttons | `python3 hat_bringup.py buttons` | No |
| OLED is detected | `python3 hat_bringup.py oled` | No |
| OLED shows the Wi-Fi address | `python3 hat_display.py --show-ip` | No |
| All LEDs off | `python3 hat_bringup.py off` | No |

If nothing works, start with `env`. Each `[FAIL]` line says how to fix it.

Nothing on the board lights until a script tells it to, so a dark board before a test is normal.

## LEDs without bringup

These check the hardware only. Run them in this order on a board that has not been tested.

```bash
python3 hat_bringup.py first
```

Only D1 (the LiDAR status LED, top left) should be dim white. It stays on until you run `python3 hat_bringup.py off`.

```bash
python3 hat_bringup.py walk
```

Lights each of the 74 LEDs in turn and prints its name: the 10 status LEDs first, then the 8x8 matrix row by row. Note the first one that does not light. The break is at that LED or just before it.

```bash
python3 hat_bringup.py colours
```

The 10 status LEDs should turn red, then green, then blue, matching what the terminal says.

```bash
python3 hat_leds.py --demo
```

The status LEDs light one by one in green, amber and red, then the matrix fills blue row by row. Everything turns off at the end.

## Live tests (bringup running)

Start bringup the usual way in another terminal. Then, in the test terminal, load ROS:

```bash
source /opt/ros/humble/setup.bash
source ~/f1tenth_ws/install/setup.bash
export ROS_DOMAIN_ID=206
cd ~/diag
```

Run **one** of the two scripts below at a time. Press Ctrl+C to stop it and turn the LEDs off. `hat_status_leds.py` may print a Python traceback as it stops; that is expected.

### Status LEDs

```bash
python3 hat_status_leds.py
```

This needs `/diagnostics`, which comes from `system_diagnostics.py`. `~/diag/start_diagnostics.sh` starts it along with bringup.

| LED | Shows |
|---|---|
| LiDAR | The LiDAR driver's own health |
| Camera | Camera |
| Network | The Orin's network links |
| VESC | VESC motor controller |
| Gamepad | Gamepad |
| 5-9 | Not assigned; they stay off |

Green is OK, amber is a warning, red is an error or stale data. An LED stays off if nothing has been reported for it.

To check one, unplug the camera USB: its LED should go red, then green when plugged back in. Restart bringup afterwards, because the camera program does not recover by itself.

### Matrix

```bash
python3 hat_obstacle_matrix.py
```

Move your hand or a box in front of the car. A dot should follow it: red under 0.5 m, amber under 1 m, green out to 4 m. Each row is 0.5 m, and the matrix covers the front 180 degrees. Check that something on the car's left lights the left side.

SW2 turns the matrix off and on, but see the button fault below.

## Buttons

```bash
python3 hat_bringup.py buttons
```

It first prints each button's resting level (all should be `HIGH`), then gives you 20 seconds to press SW1-SW6 once each.

> **Known fault on current PCB board:** each button registers only once per boot, then reads stuck `LOW` until the Orin is rebooted. On a second run, `stuck low` for buttons you have already pressed is this fault, not a new one. Reboot before retesting. Details and multimeter checks are in the [prototype README](../prototype/README.md#buttons-each-works-once-then-sticks-low-board-fault).

SW1 is on the arm. SW2-SW6 are the row on the strip, left to right.

## OLED screen

```bash
python3 hat_bringup.py oled
```

```bash
python3 hat_display.py --show-ip
```

The Wi-Fi address shows for 10 seconds. If it is upside down, add `--rotate 2`.

## When you are done

Stop any test still running (Ctrl+C), then start the service again:

```bash
systemctl --user start hat-run
```

If bringup is already running, the board lights right away for 5 minutes. Otherwise it waits for the next bringup.

To check on it:

```bash
systemctl --user status hat-run
```

If LEDs are still lit after you have stopped everything:

```bash
python3 ~/diag/hat_leds.py --off
```

## On a different car

Use that car's login, and set `ROS_DOMAIN_ID` to 200 plus the car number. The `systemctl` commands only apply if the service is [installed there](../prototype/README.md#diagnostics-hat).
