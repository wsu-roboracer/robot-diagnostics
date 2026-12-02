#!/usr/bin/env python3
"""Run the diagnostics HAT for a few minutes each time bringup starts.

One process drives the whole board, so the status LEDs and the matrix share one LED
buffer (two separate scripts overwrite each other's LEDs):

    status LEDs 0-4  hat_status_leds.py  (/diagnostics: LiDAR, Camera, Network, VESC, Gamepad)
    8x8 matrix       hat_obstacle_matrix.py  (/scan, front 180 degrees)
    OLED             hat_display.py  (the Wi-Fi address, large)

It waits for bringup (urg_node in the ROS graph), shows everything for --minutes
(default 5), then turns it all off and waits for the NEXT bringup. Stopping it any way
(Ctrl+C, kill, closed terminal) turns the LEDs and the screen off. Runs as a user service
on robot 6, see hat-run.service.

    python3 hat_run.py                # needs a sourced ROS 2 and the HAT
    python3 hat_run.py --minutes 10
    python3 hat_run.py --self-test    # no ROS, no HAT
"""

import argparse
import signal
import sys
import time

BRINGUP_NODE = "urg_node"     # in the graph while bringup runs

WAIT, SHOW, DONE = "wait for bringup", "showing", "shown, wait for bringup to stop"


def next_state(state, running, now, until):
    """One step of the run loop -> (state, until). `until` is when SHOW ends."""
    if state == WAIT and running:
        return SHOW, until
    if state == SHOW and (not running or now >= until):
        return (DONE if running else WAIT), until
    if state == DONE and not running:
        return WAIT, until
    return state, until


def self_test():
    assert next_state(WAIT, False, 0, 0) == (WAIT, 0)
    assert next_state(WAIT, True, 0, 300)[0] == SHOW
    assert next_state(SHOW, True, 100, 300)[0] == SHOW
    assert next_state(SHOW, True, 300, 300)[0] == DONE, "time up -> off, but no re-show"
    assert next_state(SHOW, False, 100, 300)[0] == WAIT, "bringup stopped early -> off"
    assert next_state(DONE, True, 900, 300)[0] == DONE, "same bringup never re-shows"
    assert next_state(DONE, False, 900, 300)[0] == WAIT, "next bringup shows again"
    print("hat_run self-test passed")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--minutes", type=float, default=5.0)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()

    import rclpy
    from rclpy.executors import SingleThreadedExecutor

    import hat_display
    import hat_obstacle_matrix
    import hat_status_leds
    from hat_leds import HatLeds

    # kill / closed terminal / dropped ssh: leave through `finally` so the board goes dark
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, lambda *_: sys.exit(0))

    rclpy.init()
    watcher = rclpy.create_node("hat_run")
    ex = SingleThreadedExecutor()
    ex.add_node(watcher)
    leds = screen = None
    shown = []
    state, until = WAIT, 0.0

    def start():
        nonlocal leds, screen
        leds = HatLeds()
        try:
            screen = hat_display.HatDisplay()
            screen.show_big(hat_display.wifi_address(hat_display.ip_addresses()))
        except Exception as e:  # noqa: BLE001 - no OLED fitted (any luma/I2C error): LEDs still work
            watcher.get_logger().warn(f"screen not available: {e}")
            screen = None
        shown[:] = [hat_status_leds.StatusLedsNode(leds), hat_obstacle_matrix.ObstacleMatrixNode(leds)]
        for n in shown:
            ex.add_node(n)

    def stop():
        nonlocal leds, screen
        for n in shown:
            ex.remove_node(n)
            n.destroy_node()
        shown.clear()
        if leds:
            leds.close()
        if screen:
            screen.clear()
        leds = screen = None

    print("waiting for bringup", flush=True)
    try:
        while rclpy.ok():
            ex.spin_once(timeout_sec=0.1 if state == SHOW else 1.0)
            running = BRINGUP_NODE in watcher.get_node_names()
            now = time.time()
            new, until = next_state(state, running, now, until)
            if new == SHOW and state != SHOW:
                until = now + args.minutes * 60
                start()
            elif state == SHOW and new != SHOW:
                stop()
            if new != state:
                print(f"{time.strftime('%H:%M:%S')} {new}", flush=True)
            state = new
    except KeyboardInterrupt:
        pass
    finally:
        stop()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
