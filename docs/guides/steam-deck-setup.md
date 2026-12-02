# Steam Deck setup: drive a car with the Deck's sticks

How to set up a Steam Deck so that one Steam shortcut opens the dashboard full screen on whichever car is switched on, and the Deck's sticks drive the car. Follow it for a new Deck, or after wiping one. A brand-new Deck starts at [step 0](#0-a-brand-new-deck-steam-account-and-first-start).

This guide is for **whoever sets up a Deck**. Driving itself, arming and the safety rules are in [drive-tab.md](drive-tab.md). Seeing the Deck's controls live and fixing a button that lights wrongly is the [Controller tab](controller-tab.md#steam-deck-drive-from-its-browser).

## What you end up with

- A Steam shortcut. Launching it finds the car that is on (192.168.1.201 to .214), and opens its dashboard in Firefox, full screen, with no tabs or address bar.
- **Left stick** up/down: speed. **Right stick** left/right: steering. **B**: disarm. Centre both sticks and the car stops.
- **L1**, held, drives with the sticks too (the way the car's own controller does), and **R1**, held, starts an autonomous run when **Hold R1 to run** is on in the Drive tab.
- The dashboard's **Controller tab** has a **Steam Deck (this browser)** view that draws the Deck live, so you can check every button and **Map buttons** if one is wrong.
- A driving view laid out for the Deck: a wider side bar with big Arm and STOP, the speedometer and a **Full screen** button on the camera, and the LiDAR's controls under its map. See [Everyday use](#everyday-use).
- The touch screen is used for the page's buttons (the safety box, Arm). Gaming Mode gives no mouse.

The Deck is only a browser. Nothing is installed on the cars for it, apart from the dashboard files every car already serves.

## Before you start

- The Deck, the cars and your laptop are on the same network (the cars are at `192.168.1.200` plus their number).
- At least one car is switched on and running `start_diagnostics.sh`, so the dashboard is being served on port 8000. The robot side is in the [prototype README](../../prototype/README.md).
- You have the launcher script, [`prototype/tools/open_dashboard.sh`](../../prototype/tools/open_dashboard.sh), from this repo.

## 0. A brand-new Deck: Steam account and first start

Skip this if the Deck is already set up and signed in to Steam.

### The Steam account

A Steam Deck cannot be set up without signing in to a Steam account. Decide **before** making accounts who owns them and which email addresses they use, with the professor or the department's IT. Steam's terms treat an account as belonging to one person and not to be shared, so check what the lab wants: for example one account per Deck, registered to a lab email address the department controls, so the accounts do not leave with a student.

Write down, for each Deck, the account name, the email it uses, and where the password is kept. Without the email you cannot sign back in after a reset (Steam sends a code to it).

To make an account, on any computer:

1. Go to `store.steampowered.com/join`.
2. Enter the email address and country, and confirm you are over 13.
3. Open the email Steam sends and click the link to verify the address.
4. Back on the page, choose an account name and a password, and finish.

You do not need to buy anything, or add a payment method.

### First start of the Deck

The screens differ a little between SteamOS versions, but the order is:

1. Plug the Deck into its charger and hold the power button until it starts.
2. Choose the language, then the time zone.
3. Join the same Wi-Fi network as the cars (the network the cars' `192.168.1.x` addresses are on).
4. Let it download and install the system update it offers. It restarts on its own.
5. Sign in to the Steam account: with the account name and password, or by scanning the QR code with the Steam app on a phone signed in to that account. If it asks for a Steam Guard code, it is in that account's email.
6. Optionally, label the Deck on the back with its number, and note which account it uses.

### A password for Desktop Mode

Some steps below need `sudo` (administrator rights) in Desktop Mode, which needs a password for the `deck` user. A new Deck has none. In Desktop Mode, open **Konsole** (the terminal, in the application menu) and run:

```bash
passwd
```

Pick a password, type it twice (nothing shows while you type), and keep it with the Deck's account details.

## 1. Put the launcher on the Deck

Do this in **Desktop Mode** (Steam button, Power, Switch to Desktop).

Copy `open_dashboard.sh` to `/home/deck/open_dashboard.sh`. Either:

- **USB drive:** copy it to the drive, plug it into the Deck, and drag it into the Home folder in the file manager.
- **Over the network:** on the Deck, set a password with `passwd`, then `sudo systemctl enable --now sshd`. From the laptop, in the repo folder:
  ```bash
  scp prototype/tools/open_dashboard.sh deck@<deck-ip>:/home/deck/open_dashboard.sh
  ```
  Find the Deck's address with `ip a`.

Then, in a terminal on the Deck, make it runnable and strip Windows line endings (a file edited on Windows has them, and the script then fails with "permission denied" or finds no robot):

```bash
sed -i 's/\r$//' ~/open_dashboard.sh && chmod +x ~/open_dashboard.sh
```

## 2. Install Firefox and let it see gamepads

Firefox comes from the Discover store (the Flatpak version). If it is not installed, install it there first.

Check how it is installed:

```bash
flatpak list | grep -i firefox
```

If that prints a line, give it access to input devices. Without this, Firefox cannot see the Deck's gamepad:

```bash
flatpak override --user --device=all org.mozilla.firefox
```

## 3. Let Firefox use the gamepad on the cars' addresses

Firefox only offers the gamepad to pages loaded over `https` or `localhost`. The cars serve plain `http`, so the page sees no gamepad at all and says so: *No gamepad detected*, however many buttons you press. Tell Firefox to trust the cars' addresses. Once is enough; it is saved in the Firefox profile.

1. In a Deck terminal: `KIOSK=0 ~/open_dashboard.sh`. Firefox opens in a normal window.
2. Go to `about:config` and accept the warning.
3. Search for `dom.securecontext.allowlist`. If it does not exist, add it as a **String** with the **+** button.
4. Set it to every car's address, comma-separated, no spaces:
   ```
   192.168.1.201,192.168.1.202,192.168.1.203,192.168.1.204,192.168.1.205,192.168.1.206,192.168.1.207,192.168.1.208,192.168.1.209,192.168.1.210,192.168.1.211,192.168.1.212,192.168.1.213,192.168.1.214
   ```
5. While you are in `about:config`, also set `dom.allow_scripts_to_close_windows` to `true` (a boolean; toggle it if it exists, or add it). This lets the dashboard's **Close** button quit Firefox. Without it the button does nothing.
6. Close Firefox.

## 4. Add the Steam shortcut

Still in Desktop Mode, in Steam: **Games**, **Add a Non-Steam Game to My Library**, **Browse**. Set the file filter to **All files**, pick `open_dashboard.sh`, and add it.

Open the shortcut's **Properties** and set:

| Field | Value |
|---|---|
| **Target** | `"/home/deck/open_dashboard.sh"` |
| **Start In** | `"/home/deck/"` |
| **Launch Options** | empty |

Use the full `/home/deck/...` path. Steam does not expand `~`.

### Pinning a Deck to one car (optional)

With several cars switched on, the shortcut opens the lowest-numbered one (or shows a pick list if `zenity` is installed). To make a Deck always open one car, put that car's number in **Launch Options**, for example `6` for car 6. If the shortcut then still opens a different car, set **Target** to `"/home/deck/open_dashboard.sh" 6` instead.

The car's address shows at the bottom of the dashboard (`IP:`), which is the quickest way to check which car a Deck is showing.

## 5. Set the Gamepad layout

Switch back to **Gaming Mode**. Highlight the shortcut, press the controller icon, and choose the **Gamepad** layout.

This is the layout that hands the sticks and buttons to the page as a gamepad. A mouse, keyboard or web browser layout turns the sticks into keys or a pointer instead, and the page never sees them. Desktop Mode does the same (its left stick sends WASD), so test in Gaming Mode.

## 6. Test it

### Check the controls on the Controller tab

Launch the shortcut, open the **Controller** tab, and switch it to **Steam Deck (this browser)**. Press any button once (Firefox only shows a gamepad after a press). The drawing of the Deck should light up as you press: the face buttons, bumpers, D-pad and menu buttons, the triggers filling from the bottom, and the sticks moving.

- If the wrong button lights up, use **Map buttons** (it asks for each control in turn), or click a single control on the drawing to **Remap one**. **Ignore it** stops a misbehaving control being read. The mapping is saved in Firefox's profile on the Deck, so do it once per Deck; **Use the default** undoes it. While mapping, the Deck's buttons and sticks do nothing else on the page (no tab changes, no scrolling) until it finishes.
- The back grips (L4, L5, R4, R5) only show if the Gamepad layout sends them as buttons. The trackpads are drawn but cannot be read by a browser.
- If a button flickers on and off with nobody touching it, the tab says so in red. Do not drive until it stops, especially for L1 or R1.

### Drive

Put the car's **wheels off the ground** and have someone hold the paired PS4 controller, which is the hardware backup stop.

1. Launch the shortcut from Gaming Mode. It opens the car that is on.
2. Tick the **safety box** and touch **Arm**.
3. Press any button on the Deck once. Firefox only sees a gamepad after a press.
4. Read the alert line. It should say **Gamepad ready**. While a controller is connected, the driving view's top bar also says **Steam Deck: sticks drive · B stops**.
5. Push the left stick: the speed readout follows it. Push the right stick: the steering follows it. Centre both: the car stops. Press **B**: the car disarms.

| The alert line says | What to do |
|---|---|
| Gamepad ready | Working. |
| No gamepad detected | Check step 3 (the allowlist) first, then step 2 (the Flatpak access), then step 5 (the layout). Relaunch the shortcut fully after each change. |
| Found but not mapped as standard | Firefox sees a pad with the wrong layout. Check step 5. Holding **L1** still drives with the sticks through the Controller tab's mapping. |
| Controller tab says *No controller on this device yet* | Press a button on the Deck first. If it stays empty, see *No gamepad detected* above. |
| The wrong control lights on the Controller tab | Map it on the Controller tab (above). |
| No alert line at all | The car is serving an old `drive.js`, or Firefox cached it. See below. |

## Everyday use

### Getting around

- **Launch:** the shortcut. If two cars are on, a pick list appears when `zenity` is installed; otherwise the lowest number opens. To choose, run `~/open_dashboard.sh 6` for car 6, or [pin the Deck to a car](#pinning-a-deck-to-one-car-optional).
- **Scroll:** swipe up or down on the screen, or press **D-pad up / down**, or push the **left stick** up / down. The left stick drives the car while it is armed, so it only scrolls when the car is disarmed.
- **Switch tabs:** **R1** goes to the next tab (Overview, Drive, Controller, LiDAR, Advanced, then back to Overview) and **L1** to the previous one. Ignored while the car is armed, so a bumped bumper cannot leave the Drive tab mid-drive.
- **No text selection:** on the Deck, text cannot be selected or dragged, and a long press does not open a menu. Boxes you type in still work.
- **Exit:** touch **Close** in the dashboard's top bar, then confirm. It disarms the car first. The button only appears on the Deck: the launcher opens the page with `?deck=1`. If it does nothing, `dom.allow_scripts_to_close_windows` is not set (step 3); press the Steam button and choose **Exit Game** instead, which always works.
- **A normal window instead of full screen:** `KIOSK=0 ~/open_dashboard.sh`.

### Deck buttons in the driving view

| Button | What it does |
|---|---|
| Left stick / right stick | Speed / steering, while armed |
| **L1** held | Drives with the sticks (like the car's own controller) |
| **R1** held | Starts an autonomous run, when **Hold R1 to run** is on (it is on by default) |
| **B** | Stop and disarm |
| **X** | Full screen on or off (Drive tab only, and only while disarmed, because leaving full screen disarms) |
| **Y** | Hide or show the side bar |

### The driving view on the Deck

The Drive tab is laid out differently on a Deck than on a computer, and only on a Deck (the `?deck=1` the launcher adds):

- **Side bar** on the right, always (the top bar stays hidden): status, battery as a **percentage** (an estimate from the voltage; the volts show if you touch it), the big **Area clear** box and **Arm**, **STOP**, the pane buttons, Settings and Full screen. **Y** hides it for a bigger picture; arming needs it shown.
- **On the camera:** a **Full screen** button at the top left (gone once in full screen), and the **speedometer** at the bottom left. Closing the camera pane puts the speedometer back in the side bar.
- **LiDAR pane:** its controls sit under the map with big buttons: Lines / Detailed, **Nearest**, **Farthest** and **Average** distance (with the direction of the nearest and farthest), Range, and Warnings.
- **Hold to drive:** no on-screen drag pad or thumb sticks; the Deck's sticks drive. The STOP button stays.
- **Removed on the Deck:** the PS4 top speed control, the keyboard help, the yellow "This drives the real car" notice, and the Emergency stop buttons in the top bar and side bar. The page header's Emergency stop and the car's PS4 controller remain. Keep the PS4 controller with someone, as below.
- **Settings** are trimmed so they fit without scrolling. **Big controls** and **Keep the screen awake** are always on, and the top bar always hidden, so those switches are gone.

## When the dashboard code changes

The Deck itself holds no dashboard code: it shows whatever the car serves. To put new code on the cars, follow [Updating the dashboard on the cars](updating-cars.md). Do not copy `dashboard.html` straight over a car's: each car's copy has its own settings, and that guide shows how to keep them.

If the car serves the new version but the Deck still behaves the old way, Firefox on the Deck cached the old files:

1. Fully close the shortcut (Steam button, **Exit Game**) and launch it again.
2. If that does not help, in Desktop Mode run `KIOSK=0 ~/open_dashboard.sh`, press **Ctrl+Shift+R**, and close it.
3. If it still does not, in that same window open Firefox's settings, **Privacy & Security**, **Cookies and Site Data**, **Clear Data**, tick only **Cached Web Content**, and clear it. This keeps the button mapping and settings, which are site data, not cache.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| *Permission denied* running the script | Not executable. `chmod +x ~/open_dashboard.sh`. |
| *No robot answered* | The car is off, on another network, or its dashboard is not being served. Check it opens from a laptop at `http://192.168.1.2NN:8000/dashboard.html`. Also strip line endings (step 1). |
| Firefox shows tabs and a search bar | Launched without `--kiosk`. Use the current script. |
| No mouse in Gaming Mode | Expected with the Gamepad layout. Use the touch screen. |
| Sticks move the car in Desktop Mode but not Gaming Mode | In Desktop Mode the left stick sends WASD keys, which the page already handles. That is not the gamepad. Fix the Gaming Mode steps above. |
| The Deck shows a different car than expected | Several cars are on and it opened the lowest number. Check the `IP:` at the bottom of the page, and [pin the Deck to a car](#pinning-a-deck-to-one-car-optional). |
| A change made to the cars does not show on the Deck | Cached files. See [When the dashboard code changes](#when-the-dashboard-code-changes). |
| Page loads but shows no data | rosbridge only serves 10 browsers at once; the 11th gets nothing. Close extra dashboards and wait 30 seconds. See the [prototype README](../../prototype/README.md). |

## Safety

- Always have the PS4 controller paired and held by someone, wheels off the ground for the first test.
- Start with the speed slider turned down, in a clear area.
- Space, Esc and B disarm. A button that flickers (shown in red on the Controller tab) must be fixed or ignored before driving. The car also stops if the window loses focus or the connection drops.
- Do not leave a Deck armed and set down.
