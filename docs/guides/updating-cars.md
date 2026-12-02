# Updating the dashboard on the cars

How to put a newer version of the dashboard on a car from a Windows laptop, without undoing that car's own settings. Use it whenever the code in this repo has changed and a car should get it. Repeat it for each car.

The cars do not update themselves. Merging to `main` changes nothing on a car until someone copies the files over.

## Before you start

- The laptop and the car are on the same network. Car *N* is at `192.168.1.(200+N)`, so car 6 is `192.168.1.206`.
- Each car's login is `f1-wsu-N`, for example `f1-wsu-6`.
- You know the car's login password, or you have set up an SSH key ([below](#set-up-an-ssh-key-optional-saves-typing-passwords)).
- You have this repo on the laptop, on the branch whose code you want on the car, with no unfinished edits. Check with `git status`.
- The car is switched on. It does not need to be driving.
- Run every command below in **PowerShell**, from the repo's `prototype` folder:
  ```powershell
  cd <path to the repo>\prototype
  ```

## Why not just copy every file over

Each car keeps up to **three copies** of the dashboard:

| Copy on the car | What it is |
|---|---|
| `~/diag` | The development copy, used by `start_diagnostics.sh` |
| `~/f1tenth_ws/src/f1tenth_system/f1tenth_stack/dashboard` | The f1tenth source copy |
| `~/f1tenth_ws/install/f1tenth_stack/share/f1tenth_stack/dashboard` | The copy that is actually served on port 8000 when bringup runs |

And some files on the cars are **edited on purpose** and differ from the repo:

- **`dashboard.html`** holds each car's starting settings: Max speed and the full-screen Max speed start at 1 m/s, the autonomous Speed starts at 0.7 m/s, and Full speed starts off. The f1tenth copies also say "restart bringup" where the repo says `start_diagnostics.sh`.
- **`js/checks.js`** has car-specific edits too.

Copying the repo's `dashboard.html` or `checks.js` over a car's would silently put those settings back to the repo's values. **Never copy those two files whole.** Copy the other css and js files, and change only the lines you need in the car's `dashboard.html`.

## 1. Set the car and its folders

Change the number for the car you are updating. These stay set until you close PowerShell. If a later command fails with an empty address, run these again.

```powershell
$R = "f1-wsu-6@192.168.1.206"
$dirs = "diag", "f1tenth_ws/src/f1tenth_system/f1tenth_stack/dashboard", "f1tenth_ws/install/f1tenth_stack/share/f1tenth_stack/dashboard"
```

Check which of the three copies this car has (not every car has all three):

```powershell
foreach ($d in $dirs) { ssh $R "test -f ~/$d/dashboard.html && echo 'has ~/$d' || echo 'no ~/$d'" }
```

Remove any copy it does not have from `$dirs`, or the next steps report errors for it.

## 2. Copy the changed css and js files

List each file that changed since the car was last updated. For example, if `js/deck.js` and `css/advanced.css` changed:

```powershell
foreach ($d in $dirs) {
  scp css/advanced.css "${R}:$d/css/"
  scp js/deck.js "${R}:$d/js/"
}
```

Leave `js/checks.js` out (see [js/checks.js](#jschecksjs)).

To find what changed, compare with the commit the car was last updated from, for example `git diff --stat <that commit> -- css js`. If you do not know, copying every css and js file except `checks.js` is safe:

```powershell
$files = Get-ChildItem css, js -File | Where-Object { $_.Name -ne "checks.js" } | ForEach-Object { "$($_.Directory.Name)/$($_.Name)" }
foreach ($d in $dirs) { foreach ($f in $files) { scp $f "${R}:$d/$f" } }
```

This asks for the password once per file unless you have an SSH key.

## 3. Update the version numbers in the car's dashboard.html

A browser keeps an old copy of a file until the number after `?v=` in `dashboard.html` changes. For every file you copied that has a new `?v=` in the repo's `prototype/dashboard.html`, change the same line in each of the car's copies. For example, if the repo now loads `js/deck.js?v=20261118x`:

```powershell
foreach ($d in $dirs) { ssh $R "sed -i -E 's#js/deck\.js\?v=\w+#js/deck.js?v=20261118x#' ~/$d/dashboard.html" }
```

Repeat for each file, changing both the file name and the version. The `\.` and `\?` stay as they are. This changes only that one number, so the car's own settings in the file stay.

## 4. If dashboard.html itself changed

Most changes are to css and js files only, and steps 2 and 3 cover them. When someone adds new page structure (a new tab, a new panel, a new `<script>` tag), the car's `dashboard.html` needs that markup too. Copying the repo's file would lose the car's settings, so add just the new part.

- **The LiDAR tab** has its own patch script, [`apply_lidar_tab.py`](../../prototype/tools/apply_lidar_tab.py). It finds its place in the file by text, keeps the car's edits, and does nothing if the tab is already there:
  ```powershell
  scp tools/apply_lidar_tab.py "${R}:/tmp/apply_lidar_tab.py"
  foreach ($d in $dirs) { ssh $R "python3 /tmp/apply_lidar_tab.py ~/$d/dashboard.html" }
  ```
  Each line prints `LiDAR tab added` or `already has the LiDAR tab`. Both are fine.
- **Anything else:** whoever makes the markup change should say exactly which lines to add and where, or write a small patch script like `apply_lidar_tab.py`. Then add it to this list.

## 5. Check it

Check the car's speed defaults survived, in each copy:

```powershell
foreach ($d in $dirs) { ssh $R "grep -o -E 'id=\`"(maxSpeed|cockpitMaxSpeed|autoSpeed|autoFull)\`"[^>]*' ~/$d/dashboard.html" }
```

Max speed and full-screen Max speed should show `value="1"`, autonomous Speed `value="0.7"`, and Full speed no `checked`.

Check the car serves the new version numbers (only while its web server is running):

```powershell
curl.exe -s http://192.168.1.206:8000/dashboard.html | Select-String -Pattern 'js/[a-z-]*\.js\?v=\w+' -AllMatches | % { $_.Matches.Value }
```

Compare with the `?v=` numbers in `prototype/dashboard.html` in the repo. The car's web server reads the files from disk, so nothing needs restarting for page files.

Then reload the dashboard in the browser. On a laptop press Ctrl+Shift+R. On a Steam Deck, fully close and reopen the shortcut. If the Deck still shows the old behaviour, see [Steam Deck setup](steam-deck-setup.md#when-the-dashboard-code-changes).

## Set up an SSH key (optional, saves typing passwords)

Without a key, every `scp` and `ssh` asks for the car's password. With a key, they ask for nothing. Do this once per laptop, then once per car.

On the laptop, if you have no key yet (press Enter at each question):

```powershell
ssh-keygen -t ed25519
```

Then for each car (this asks for the car's password one last time):

```powershell
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh f1-wsu-6@192.168.1.206 "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"
```

Change `f1-wsu-6@192.168.1.206` for each car.

## The Python files on the car

`system_diagnostics.py` and `camera_http.py` need care too. The f1tenth copies on the cars have a license header and different docstrings from the repo's, so copying the repo's over them would lose those. Change only the lines that changed, on the car. For example, this made the Obstacle stop start off:

```powershell
ssh $R "sed -i '/declare_parameter(.obstacle_stop/s/True/False/' ~/diag/system_diagnostics.py ~/f1tenth_ws/src/f1tenth_system/f1tenth_stack/f1tenth_stack/system_diagnostics.py"
ssh $R "grep -n 'declare_parameter(.obstacle_stop' ~/diag/system_diagnostics.py ~/f1tenth_ws/src/f1tenth_system/f1tenth_stack/f1tenth_stack/system_diagnostics.py"
```

Python changes only take effect after a rebuild and a restart of bringup. That restarts the car's whole ROS stack, so do it with the car stopped and nobody driving:

```powershell
ssh $R 'cd ~/f1tenth_ws && source /opt/ros/humble/setup.bash && colcon build --packages-select f1tenth_stack && systemctl --user restart f1tenth-bringup'
```

`colcon build` also copies the dashboard from the f1tenth source copy into the install copy. If you updated both of those the same way (steps 2 to 4 do), this is safe. If you edited only one by hand, make the same edit to the other before building.

Do not run `~/diag/start_diagnostics.sh` while the `f1tenth-bringup` service is on.

## js/checks.js

Not copied, because the cars have their own edits in it. If the repo's `checks.js` changed, make the same change by hand in each copy on the car, and update its `?v=` in each copy's `dashboard.html` as in step 3.

## When you change the dashboard code

So the cars and browsers pick up a change:

- **Edited a css or js file?** Give it a new version in `prototype/dashboard.html`: change its `?v=...` to something newer than any version it had before. Today's date plus a letter works, for example `20261203a`, then `20261203b` for a second change that day.
- **Never reuse an old version number.** A browser that saw that number long ago may still have that old file.
- **Changed `dashboard.html` markup?** Write down exactly what you added and where, so it can be added to each car by hand ([step 4](#4-if-dashboardhtml-itself-changed)).

## Starting a new car from nothing

A car that has never had the dashboard needs the full setup, not this update. That is in the [prototype README](../../prototype/README.md) and [system-overview.md](../system-overview.md#copying-the-files-to-a-robot). Once it serves the dashboard, use this guide for later updates.
