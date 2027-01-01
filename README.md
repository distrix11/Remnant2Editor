<div align="center">

<img src="docs/header.png" alt="Remnant 2 Save Editor">

**Analyze and edit Remnant 2 saves: resources, items, archetypes, teleport, Blood Moon, world loot.**

Pure Python · no dependencies · dark Remnant-style GUI + CLI · 14 languages

**Download:** [GitHub Releases](https://github.com/distrix11/Remnant2Editor/releases/latest) · [Nexus Mods](https://www.nexusmods.com/remnant2/mods/254) · [Website](https://distrix11.github.io/Remnant2Editor/)

![Collection tab](docs/screenshots/collection.png)

</div>

> [!NOTE]
> Unofficial fan tool, shared as is. Every save makes an **automatic backup** (*Backups…* restores it), and the
> editor refuses to save while the game is running, so **close Remnant 2 completely first**. Tested in solo play;
> co-op is not tested yet. The author is not responsible for damaged or lost saves, so for bigger changes also keep
> your own copy of the save folder.

## Features

| | |
|---|---|
| **Character** | Archetype level with a 0–10 slider (the editor sets the XP each level needs; exact XP still possible), "max level" for one archetype or all of them, overview of power level, trait rank and trait points |
| **Loadout** | The character with every slot around it, laid out like the game's character screen. Click a slot to pick an owned item that fits: weapons, mods, mutators, armor, rings, amulet, relic, fragments, **archetypes and skills**. **Copy build code** turns the gear and traits into a short code to share; **Paste a code…** shows someone's build, what you are missing, and wears it in one click. **My builds…** keeps builds under your own names. Builds carry the bonuses of the prism as well (*Set the prism too*) and the item levels (*Raise levels as in the build*) |
| **Search** | One field for the whole editor (**Ctrl+K**): items, traits, challenges and places, in your language or in English. Shows whether the character has it, where to get it and where it is in the current world, and takes you there |
| **Prism** | Laid out like the prism screen of the game: change the bonuses and their levels, choose **fused and legendary** ones, set the experience. Only prisms the game itself could make: up to five bonuses of +10, a legendary one next to five at +10 |
| **Resources** | Scrap, Lumenite, Relic Dust, irons, Blood Moon Essence, DLC alloys… Creates missing resources; **Set all** gives every resource one quantity at once |
| **Inventory** | Your items as tiles or as a table, with search and categories; stack quantity and upgrade level of weapons, mutators and relic fragments — capped at the game's maximum (**+10 for special / boss weapons**, +20 for standard weapons, 10 for mutators, 31 = Mythic for relic fragments), shown as `+7 / 10`; relic fragments are set by **rarity** (Solid, Regal, Mythic…); **Upgrade to max…** for the selected items or the whole list at once; **delete** weapons, mods, mutators, rings, amulets, armor, consumables and materials (refuses anything equipped or bound to the radial menu; what is in a deleted weapon goes back to the inventory) |
| **Quest items** | List the quest items each world keeps in `save_N.sav` (keys, coins…); duplicate Crimson King Coins; add the **Override Pin** (N'Erud) to a world that lacks it |
| **Traits** | Every trait as a card with an icon and ten dots (or as a list): change levels with − and +, **Reset all** gives the points back. Shows the free points of your archetype and keeps to the game's limits and your budget. **Add trait** unlocks traits you don't have yet (e.g. the co-op trait Leech), with where to get them in game. **Trait points…** sets how many points you have, also above the game's 85 |
| **Add item** (Inventory → *All items*) | Catalog of ~880 weapons, mods, relic fragments, rings, amulets, armor, relics, engrams, mutators, consumables and materials by name, with "where to get it in game" |
| **Teleport** | Pick where the game spawns you on the next load: world stones and checkpoints of the campaign or adventure, with the game's own world stone names (*World stone · Mournful Promenade*) and readable checkpoints (*Checkpoint · end*); search by zone or point. **Map** view: a diagram of the zones joined by their transitions, with clickable stones and checkpoints |
| **Open world stones** | Activate a world stone (or all stones of a world) so it appears in the in-game travel menu without walking there |
| **Blood Moon** | Make the game roll a Blood Moon on the next zone load, then reset the chance afterwards |
| **World analysis** | Bosses, dungeons, events and item pickups of the current roll, their loot and what you already own; filters for the current zone, unfinished places and your wish list; jump straight to the zone, copy the missing items. **Follows the game while it runs**: updated whenever the game saves |
| **In the game** | Press **F8** (or another key) and a small window above the game lists what is left in the current zone, in the whole world and on your wish list, with **how to get each item**, plus your **goals** (challenges); control it with the arrow keys, the mouse or a gamepad, choose its size. **Short messages** tell you what is left in a zone you enter, whether a new roll has anything from your wish list, what you have found and how far a pinned goal is. See [In the game](#in-the-game) |
| **Challenges** | 98 challenges and achievements with your progress, their steps and what they unlock; pin the ones you are working on and follow them in the game |
| **Wish list** | Mark the items you want with a star in the Collection, in the catalog, in World analysis or right in the game |
| **Collection** | Everything collectable (784 items: weapons, mods, mutators, rings, amulets, relics, fragments, armor, traits, engrams) against what you own: overall percentage, progress per type or world, tiles or a list; where to get each item and whether the current roll has it; add it or teleport to its zone |
| **Themes** | Winter, dark and light, in the settings (the gear). The first start follows the light theme of Windows |
| **All fields** | Raw editor for any number / bool / string in `profile.sav` and `save_N.sav`, for experienced users: values are not checked, so it asks before the first edit |
| **Safety** | Every file is checked on load: if writing it back unchanged would not give the same bytes (e.g. a game update changed the format) it opens **read-only**. Automatic backups (the newest 20 per file are kept — configurable), a backup browser that shows what is inside each backup, **what restoring it would change** (items, levels, traits, prism, world), and restores it, undo and redo (Ctrl+Z / Ctrl+Y), change list, protection against overwriting progress the game saved in the meantime |

<table>
<tr>
<td><img src="docs/screenshots/in_game.png" alt="The window and the messages above the game"></td>
<td><img src="docs/screenshots/world_analysis.png" alt="World analysis"></td>
</tr>
<tr>
<td align="center">The window and the messages above the game</td>
<td align="center">World analysis</td>
</tr>
<tr>
<td><img src="docs/screenshots/loadout.png" alt="Loadout"></td>
<td><img src="docs/screenshots/prism.png" alt="Prism"></td>
</tr>
<tr>
<td align="center">Loadout</td>
<td align="center">Prism</td>
</tr>
<tr>
<td><img src="docs/screenshots/traits.png" alt="Traits"></td>
<td><img src="docs/screenshots/my_builds.png" alt="My builds"></td>
</tr>
<tr>
<td align="center">Traits</td>
<td align="center">My builds</td>
</tr>
<tr>
<td><img src="docs/screenshots/teleport_map.png" alt="Teleport map"></td>
<td><img src="docs/screenshots/teleport.png" alt="Teleport"></td>
</tr>
<tr>
<td align="center">Teleport map</td>
<td align="center">Teleport &amp; Blood Moon</td>
</tr>
<tr>
<td><img src="docs/screenshots/character.png" alt="Character"></td>
<td><img src="docs/screenshots/add_item.png" alt="All items"></td>
</tr>
<tr>
<td align="center">Character</td>
<td align="center">Inventory: all items</td>
</tr>
<tr>
<td><img src="docs/screenshots/challenges.png" alt="Challenges"></td>
<td><img src="docs/screenshots/build_code.png" alt="Build code"></td>
</tr>
<tr>
<td align="center">Challenges</td>
<td align="center">Wearing a build from a code</td>
</tr>
<tr>
<td><img src="docs/screenshots/inventory.png" alt="My items as tiles"></td>
<td><img src="docs/screenshots/backups.png" alt="What restoring a backup would change"></td>
</tr>
<tr>
<td align="center">My items</td>
<td align="center">What restoring a backup would change</td>
</tr>
<tr>
<td><img src="docs/screenshots/light.png" alt="Light theme"></td>
<td><img src="docs/screenshots/winter.png" alt="Winter theme"></td>
</tr>
<tr>
<td align="center">Light theme</td>
<td align="center">Winter theme</td>
</tr>
</table>

## Getting started

### Quickest: download a release (no Python)

1. Open [**Releases**](https://github.com/distrix11/Remnant2Editor/releases/latest) and download
   `Remnant2SaveEditor-vX.Y.Z-win64.zip`.
2. Unpack the whole archive anywhere and run **`Remnant2SaveEditor\Remnant2SaveEditor.exe`**. Keep the exe inside
   its folder, next to `_internal` — it does not start on its own.
3. Continue with [Edit](#edit).

Release builds are made by GitHub Actions straight from the tagged source (the *Release* workflow), so anyone can
check what went into them.

### Script package (Nexus Mods, no .exe)

[Nexus Mods](https://www.nexusmods.com/remnant2/mods/254) gets `Remnant2SaveEditor-vX.Y.Z-scripts.zip` (also attached
to each GitHub release): the same editor as Python files, with no `.exe`, `.dll` or `.bat` inside.

1. Install **Python 3.8 or newer** from [python.org](https://www.python.org/downloads/windows/) once, with the default
   options (they include Tkinter and the launcher that opens `.pyw` files).
2. Unpack the whole archive anywhere and double-click **`Remnant2SaveEditor.pyw`**. If it opens in a text editor,
   right-click it → *Open with* → *Python*.

Settings are kept in `settings.json` next to the `.pyw`, the log in `%APPDATA%\Remnant2SaveEditor\editor.log`.

### Or run from source

#### 1. Install Python (once)

Download **Python 3.8 or newer** from [python.org](https://www.python.org/downloads/windows/) and run the installer:

- tick **Add python.exe to PATH**;
- keep **tcl/tk and IDLE** enabled (default) — the GUI needs it.

Check in a terminal (`Win + R` → `cmd`): `python --version` (or `py --version`) should print 3.8+.

#### 2. Get the editor

- **Code → Download ZIP** on this page and unpack it anywhere, **or**
- `git clone https://github.com/distrix11/Remnant2Editor.git`

#### 3. Run it

| Way | How |
|---|---|
| **Start Editor.bat** | Double-click. Starts the GUI without a console window. |
| `Remnant2SaveEditor.pyw` | Double-click (same thing, if `.pyw` files are associated with Python). |
| From a terminal | `cd Remnant2Editor` → `python Remnant2SaveEditor.pyw` (shows errors in the console, handy for debugging) |
| Command line tools | `python -m r2save --help` (see [Command line](#command-line)) |

The editor finds `%USERPROFILE%\Saved Games\Remnant2\Steam\<id>\profile.sav` automatically and opens the world
save `save_N.sav` of the selected character alongside. Another file: **Open…**.

**Platforms:** tested with the **Steam** version on Windows. The Epic folder (`...\Remnant2\EOS\<id>`) is
searched too but untested; **Xbox / Game Pass saves are not supported** (different storage format).

### Edit

1. **Close Remnant 2 completely** (not just to the main menu).
2. Make your changes. Every change can be undone (**Undo**, Ctrl+Z) and brought back (**Redo**, Ctrl+Y); **Changes (N)** lists them.
3. **Save** (Ctrl+S) — the editor shows the list, backs up the original and writes the file.
4. Start the game.

### In the game

Keep the editor running (it may be minimised) while you play, and set the game to **borderless** or **windowed** mode:
in exclusive fullscreen Windows does not draw other windows above it.

| Key | What it does |
|---|---|
| **F8** | shows and hides the window. Another key, or none, can be picked on the World analysis tab |
| **↑ ↓** | pick an item; *How to get it* is shown below the list |
| **← →** | switch between *Zone*, *Whole world*, *Wish list* and *Goals* |
| **End** | puts the item on the wish list or takes it off; pins a goal |

- The mouse works too whenever the game shows its cursor. Drag the window to move it.
- The arrow keys and End go to the window only while it is open and the game is in front. If you play with the arrow
  keys, untick *Arrow keys* on the World analysis tab.
- **Gamepad** (off by default, Xbox and PlayStation pads): tick *Gamepad* on the World analysis tab. Hold both sticks
  down (L3 + R3) for half a second to show or hide the window. While L3 is held, the right stick picks a line and
  changes the list, and a short press of R3 marks the item. The game sees these presses too.
- The messages can be switched off in the settings window (the gear) (*Pop-up messages in the game*).
- **How it works:** the editor only reads the save files after the game has written them, so news arrive a few seconds
  after the game saves. It is an ordinary Windows window: nothing is injected into the game and its memory is not
  touched. The keys are registered with Windows (`RegisterHotKey`), there is no keyboard hook. The gamepad
  is only read, only when switched on and while the game is in front.
- Do not save in the editor while the game is running (it refuses to).

Interface language: the language button in the top-right corner (**EN ▾**) opens the list of languages (English by
default, the choice is remembered): English, Deutsch, Español, Français, Italiano, Magyar, Polski, Português (Brasil),
Türkçe, Русский, Українська, 简体中文, 日本語 and 한국어. Item names stay English in Hungarian, Polish, Turkish and
Ukrainian. Found a wrong word? Please open an issue: most translations have not been checked by native speakers yet.

The window also remembers its size, the open tab and the world picked on the
Teleport and World analysis tabs (`settings.json`).

## Build a standalone .exe

A `Remnant2SaveEditor` folder with `Remnant2SaveEditor.exe` (~35 MB in total) that runs **without Python** — the same
thing the releases contain. You need Python only to build it.

### One click

Double-click **`build.bat`** in the editor folder. It:

1. creates a local virtual environment `.venv` (nothing is installed system-wide);
2. installs [PyInstaller](https://pyinstaller.org) into it;
3. builds **`dist\Remnant2SaveEditor\Remnant2SaveEditor.exe`** from `Remnant2SaveEditor.spec` and opens the folder.

`build.bat onefile` builds a single self-extracting `dist\Remnant2SaveEditor.exe` instead (see the antivirus note).

The first build takes 1–2 minutes (downloading PyInstaller), later ones ~30 seconds.

### Manually

```bat
cd Remnant2Editor
python -m venv .venv
.venv\Scripts\python -m pip install pyinstaller
.venv\Scripts\python -m PyInstaller --clean --noconfirm Remnant2SaveEditor.spec
```

### Notes

- The .exe bundles everything: item database, names, icons, the Montserrat font, Tcl/Tk.
- Settings (`settings.json`) and the error log (`editor.log`) of the .exe live in `%APPDATA%\Remnant2SaveEditor`.
  If something goes wrong, look at `editor.log` first.
- **Keep the exe in its folder.** It loads Python and the libraries from `_internal` next to it; copy or move the
  whole `Remnant2SaveEditor` folder, or make a desktop shortcut to the exe.
- **Update check:** once a day at startup the editor makes one HTTPS request to the GitHub releases API
  (`api.github.com`) and tells you if a newer release exists. It sends nothing but a normal request (your IP address
  and the user agent `Remnant2SaveEditor/<version>`), and nothing is downloaded unless you ask for it. Turn it off in the settings window (the gear) (*Check for updates at startup*) or with `"check_updates": false` in
  `settings.json` (in 1.5.1 only the file works: the checkbox is cut off at some display scalings; fixed in 1.5.2). Everything else in the editor works offline.
- **One-click update** (only the .exe folder build, from 1.11.0 on): **Update now** downloads the new archive from this
  repository's releases, checks its SHA-256 against the one GitHub lists, swaps the program files and restarts. If
  anything goes wrong, the old version stays. Your saves, settings and backups are not touched. The script package never
  updates itself.
- **Rebuild after updating the source**, if you build the .exe yourself. The version is shown in the settings
  window and in the exe's *Properties → Details*; both come from `__version__` in `r2save/__init__.py`.
- **"Windows protected your PC" on first launch** (SmartScreen, *Unknown publisher*): this is not an antivirus
  detection. SmartScreen judges reputation: the exe is new, downloaded from the internet and not code-signed.
  Click **More info → Run anyway**; Windows remembers the choice for that file. A new version of the exe may show
  it again until it has enough downloads. A code-signing certificate would remove it, but it costs money.
- **Antivirus:** unsigned PyInstaller exes are a common false positive. In testing (Nov 2026) Windows Defender
  flagged the one-file build (`Trojan:Win32/Wacatac.B!ml`, a machine-learning heuristic) but not the folder build;
  VirusTotal showed 1 heuristic hit out of ~70 for the folder build. That is why the folder build is the default.
- `build\`, `dist\` and `.venv\` are ignored by git. The command line (`python -m r2save ...`) still needs Python.

<details>
<summary>Troubleshooting</summary>

| Problem | Fix |
|---|---|
| `Python 3 not found` / `'python' is not recognized` | Reinstall Python with **Add python.exe to PATH**, or run from the folder with `py -3 Remnant2SaveEditor.pyw`. |
| `No module named tkinter` | Re-run the Python installer → *Modify* → enable **tcl/tk and IDLE**. |
| The window closes immediately | Run `python Remnant2SaveEditor.pyw` from a terminal to see the error; for the .exe check `%APPDATA%\Remnant2SaveEditor\editor.log`. |
| "Remnant 2 is running" on save | Close the game completely; check Task Manager for `Remnant2-Win64-Shipping.exe`. |
| "read-only" / "could not read" after a game update | The save format changed. Nothing was written. Report it on GitHub Issues or the Nexus page with `%APPDATA%\Remnant2SaveEditor\editor.log`, the game version and your platform. |
| "file changed on disk" on save | The game saved after you opened the editor. Press **Reload** and redo the edits. |
| Black screen after loading in game | Kill the game in Task Manager, **Backups…** → restore the previous `save_N.sav`. Possible cause: teleporting to an undiscovered world stone. |

</details>

## Safety

- **Backups.** Every save first copies the original to `<save folder>\_editor_backups\<file>.<date-time>.sav`.
  Only the newest editor backups of each file are kept (20 by default; 10 / 50 / 100 / all in **Backups…**);
  the game's own `.bak` files are never touched.
  **Backups…** lists editor backups and the game's own `.bak1–3` with a summary; **Restore** puts one back
  (the current file is backed up first).
- **Verified writes.** Before writing, the result must decompress to exactly the serialized bytes and re-parse
  identically; the file is replaced atomically. On real saves, parse → write reproduces the decompressed file
  **byte for byte** (`tests/roundtrip.py`).
- **Unknown formats stay read-only.** A file that does not reproduce byte for byte, or has a file format version
  the editor was not tested on (after a game patch), opens read-only and is never written.
- **No overwriting fresh progress.** If the game rewrote a file after the editor opened it, saving is refused
  and the editor offers to reload. With no pending edits it re-reads changed files by itself.
- **Undo.** Every edit can be undone; **Changes (N)** lists pending edits and saving shows the list for confirmation.
- **Game check.** The editor refuses to save while `Remnant2-Win64-Shipping.exe` is running.

## What has been tested in game

| Feature | Tested |
|---|---|
| Archetype XP (0 → level 10), level slider, *Max all (10)* | ✅ worn archetypes reached level 10 with the first kill and got their missing skills |
| Resource amounts, creating a missing resource from scratch | ✅ |
| Weapon upgrade level (power / item level recalculated by the game), also many at once (*Upgrade to max…*) | ✅ |
| Teleport to world stones and checkpoints you have discovered | ✅ |
| Teleport to a checkpoint of an unexplored zone | ✅ |
| Teleport to an **undiscovered world stone** | ⚠️ mixed: Mournful Promenade (zone already visited) → black screen; The Great Hall (zone not visited) → worked. The editor warns before it |
| Opening world stones (travel menu) | ✅ all stones of an Awakened King roll appeared and worked; travelling straight to the One True King and killing him completed the story quest |
| Duplicating Crimson King Coins | ✅ 1 coin → 3, the Red Prince accepted the tribute and *Succession* unlocked |
| Adding the Override Pin | ✅ added to the campaign, fed to the Nightweaver's Web in The Tormented Asylum, *Tormented Heart* received |
| Teleporting while the game sits in the main menu | ❌ doesn't work — close the game completely |
| Summon Blood Moon | ✅ |
| Adding catalog items | ✅ an amulet (*Echo of the Forest*, it opened the Trinity Crossbow room), a ring, an armor piece (gloves), a mutator, a consumable and a whole armor set (*Add whole set*) were added from the catalog and showed up in the game (materials not tried separately) |
| Adding weapons | ✅ a melee weapon (*Royal Broadsword*), a long gun (*Crossbow*) and a boss weapon with its built-in mod (*Enigma* with *Chaos Driver*) were added, equipped and used in game; the same for *Genesis* and *Redeemer* after the fix in 1.11.1 |
| Adding weapon mods | ✅ a mod was added, put on a weapon and used in game |
| Adding relic fragments | ✅ *Critical Damage* was added, showed as Regal at level 21 and as Mythic (+10%) at level 31, and was socketed |
| Changing gear on the Loadout tab | ✅ weapons in all three slots, a mod (*Soulbinder*) and a mutator (*Kill Switch*), an amulet, rings, relic fragments and the relic itself (*Tormented Heart*, the fragments and the prism moved over) were changed, worked and were kept by the game |
| The Prism tab | ✅ experience filled up for a level (the game let the prism level up and took exactly that much), the level of a bonus (*Mod Damage* +2 → +10) and another bonus in its place (*Cast Speed* → *Armor* +5) stayed after saving; so did a prism of +51 with a fused (*Athletic*) and a legendary bonus (*Outlaw*, it reloaded both weapons). The other bonuses were not tried one by one |
| Changing archetypes and skills | ✅ *Hunter* → *Challenger* (level 8): the game accepted it and added the right perks itself. Archetypes at **level 0** have to be started in the game first |
| Wearing a build from a code | ✅ the earlier gear was put back by its code |
| Wearing a build from *My builds* | ✅ weapons, armor, rings, the amulet and all trait levels came back as saved |
| The prism of a build | ✅ a build from a code raised four of the five bonuses (+27 → +43); all of them stayed after the game saved |
| The levels of a build | ✅ two mutators (+0 → +10) and three socketed relic fragments (→ Regal) were raised from a code and kept by the game |
| Relic fragment rarity | ✅ *Health Bonus* set to Mythic and *Melee Speed* to Regal +2, both kept by the game |
| Trait levels | ✅ changed on the cards and in the list; *Reset all* gave all 85 points back; the limits matched for Gunslinger and Medic (the free points of the other archetypes come from the wiki) |
| More than 85 trait points | ✅ 100 points were set and spent; they stayed after saving, restarting and changing an archetype (not tried by us over a longer time or in co-op). A player reported two days with up to 295 points, set with another editor: they stayed after changing archetypes and worked when hosting and joining co-op |
| Upgrading a mutator that is on a weapon | ✅ *Kill Switch* went from +0 to +5 |
| Adding (unlocking) a trait | ✅ Leech was added, showed up in the trait menu and stayed after the game saved (archetype traits not tried) |
| The window in the game (F8) | ✅ in borderless mode: it stays above the game, also after minimising it, does not take the focus, and the zone changes as soon as you walk into another one |
| The window with a gamepad | ✅ with a DualSense by cable: opening, picking, changing lists and marking (Xbox pads, DualShock 4 and Bluetooth not tried) |
| Messages in the game | ✅ the key hint at the start, the message about a zone and the progress of a pinned goal; the ones about a new roll and a found item were checked on copies of real saves |
| One-click update of the .exe | ✅ a test build updated itself to the current release |
| Deleting items | ✅ a ring, a melee weapon with a mutator in it (*Steel Sword*) and a mod (*Hot Shot*) were deleted; the game loaded and saved normally, and the mutator could be put into another weapon (other item types not tried) |

### Known risks

- **Skills can't be added**; the catalog does not offer them. An archetype without an unlocked skill, or at level 0, can't be
  put on in the editor either: start it in the game first.
- **Prisms:** new bonuses replace the old ones for good (*Undo* or a backup brings them back). Prisms made by other tools
  or mods, for example with levels above 10, can be opened and are not damaged, but such values cannot be set.
- **Build codes** carry the bonuses of the prism only from 1.14.0 on (older editors read the rest of the code). They go on
  only with *Set the prism too* ticked, and wearing a build changes item levels only with *Raise levels as in the build* ticked (up, never down). Traits change only from *My builds*, with
  *Set the traits too* ticked.
- **Upgrade level above the maximum** is refused (+20 standard, +10 special / boss weapons and mutators). Special
  weapons are recognised by the game's `Special` folder, their boss material or a short list checked against the
  Fextralife weapon list; the raw *All fields* editor is not limited.
- **Traits:** exceeding available points may make the game reset the allocation (the editor warns you).
- **Deleting items** works for weapons, mods, mutators, rings, amulets, armor, consumables and materials that are not
  worn. A mod or mutator in a deleted weapon goes back to the inventory. Deleting removes the inventory entry; its small data object stays in the file unreferenced (removing it
  would renumber every reference in the save) until the game rewrites the save. Undo works until you save; after
  that, re-add the item from the catalog or restore a backup.
- **Teleport to an undiscovered world stone** may give a black screen on load: one tested case did, another didn't.
  The GUI marks such stones with ⚠ and asks first; the CLI prints a warning.
- **Teleport** to transitions or unexplored zones can put you behind a fog wall or skip a quest trigger.
  World stones and checkpoints of discovered zones are the safe choice.
- **After a forced Blood Moon** the game keeps the chance at 100 %; press *Reset chance (5%)* (the editor warns you).
- **DLC items** you do not own stay locked in the inventory (the editor asks before adding one).
- **Steam Cloud:** if Steam ever asks which save to keep, choose the local one.
- A game update may change the save format. The editor then refuses to open the file or opens it read-only —
  it never writes a file it does not fully understand.

## Command line

```bat
python -m r2save info                                 :: characters and archetypes
python -m r2save currency                             :: all resources
python -m r2save currency scrap 50000                 :: set (creates it if missing)
python -m r2save items nightfall --paths              :: search the inventory
python -m r2save set-qty "relic dust" 999
python -m r2save set-level nightfall 10
python -m r2save archetype medic max                  :: or a number
python -m r2save add-item /Game/.../Ring_X.Ring_X_C --equipment
python -m r2save traits                               :: trait levels and traits not unlocked yet
python -m r2save add-trait leech                      :: unlock a trait (level 0)
python -m r2save worlds                               :: worlds and spawn points of the active world
python -m r2save teleport 229 536_Checkpoint          :: spawn there on the next load
python -m r2save open-stone --all                     :: open every world stone of the active world
python -m r2save quest-items                          :: quest items of every world
python -m r2save dup-quest-item 1 --copies 2          :: 1 Crimson King Coin -> 3
python -m r2save bloodmoon --now                      :: roll Blood Moon on the next zone load
python -m r2save backups                              :: editor + game backups
python -m r2save restore "<save folder>\_editor_backups\profile.20261105-163107.sav"
python -m r2save dump "<save folder>\save_0.sav" Quest  :: every field of any .sav
python -m r2save verify "<save folder>\profile.sav"   :: byte-exact round-trip check
```

`python -m r2save --version` prints the version.
Options: `--file <profile.sav>`, `--world <save_N.sav>`, `--slot N` (character), `--force` (skip the game check).

## How it works

```
[crc32][size][version=9]  +  zlib chunks (≤128 KiB, 49-byte header, tag 0x222222229E2A83C1)
   └─ FileHeader → PackageVersion → save class → OffsetInfo
      → object data (tagged UE properties, actor components) → objects table → names table
```

`profile.sav` holds the characters; each character's inventory, traits and archetypes live in a nested
`PersistenceBlob` (its own names table and objects). `save_N.sav` holds the worlds: every campaign / adventure
roll is a `PersistenceContainer` of actors — zones with their links (world stones, checkpoints, transitions),
quests (bosses, dungeons, events) and the Blood Moon event state. The editor edits the parsed model and
re-serializes everything, so lengths, offsets, names tables, chunks and the CRC are always recomputed.

<details>
<summary>Project layout</summary>

```
Remnant2SaveEditor.pyw   GUI entry point (Start Editor.bat runs it)
docs/nexus_description.bbcode  page text for Nexus Mods
docs/index.html, docs/site  the website (GitHub Pages serves the docs folder of main)
build.bat, *.spec        PyInstaller build of dist\Remnant2SaveEditor\ (see "Build a standalone .exe")
.github/workflows/      release.yml: builds and publishes a release on a v* tag; test-build.yml: manual trial builds
tools/release_notes.py  release notes from the changelog below
r2save/core.py           save format: compression, SaveData, objects, all property types, containers
r2save/nav.py            tree traversal
r2save/profile.py        Profile → Character → Item / Archetype / Trait
r2save/world.py          worlds, zones, spawn points, Blood Moon
r2save/analyzer.py       what is in a rolled world and what is already owned
r2save/collection.py     every collectable item vs. what is owned, and where the current rolls have it
r2save/loadout.py        worn items, attached mods and fragments, archetypes: reading and changing them
r2save/build.py          build codes (treated as untrusted text)   r2save/figure.py   the archetype figures
r2save/mybuilds.py       the player's saved builds (builds.json)   r2save/wishlist.py   the wish list (wishlist.json)
r2save/hotkey.py         the system-wide keys for the window in the game (RegisterHotKey)
r2save/updates.py        update check   r2save/selfupdate.py   one-click update of the .exe (not in the script package)
r2save/itemdb.py         item / event database and localized names
r2save/doc.py            open file + undo history + on-disk change detection
r2save/storage.py        save discovery, backups, restore, verified atomic writes
r2save/ui/app.py         GUI window: files, undo, save, refresh
r2save/ui/tab_*.py       one module per tab (character, resources, inventory, traits, add, teleport, …)
r2save/ui/live.py        follows the game while it runs   r2save/ui/news.py   what to tell the player in the game
r2save/ui/mini.py        the window and the messages above the game
r2save/ui/dialogs.py     changes, backups, about, what's new   r2save/ui/common.py   shared widgets
r2save/ui/anim.py        startup splash, tab transitions (can be switched off)
r2save/ui/tp_map.py      schematic zone map of the Teleport tab   r2save/ui/trait_board.py   the trait cards
r2save/theme.py          theme, fonts, icons, dialogs   r2save/gui.py         compatibility entry point
r2save/i18n.py           interface strings    r2save/settings.py  settings.json (language, window, backups to keep)
r2save/whatsnew.py       "What's new" notes shown once after an update (add an entry for every release)
r2save/cli.py            command line         r2save/__init__.py  version
r2save/data/             db.json, names.json (+ their licenses)
r2save/assets/           own icons and emblem, Montserrat font
tests/                   core_test.py, i18n_test.py, ... (CI, no saves); roundtrip.py, edit_test.py, loadout_test.py (real saves)
tools/make_icons.py      regenerates the icons (needs Pillow)
tools/make_nexus_preview.py  Nexus header / main image and docs/header.png (needs Pillow)
```

</details>

### Development

```bat
python tests\core_test.py && python tests\i18n_test.py                              :: no saves needed, also run in CI
python tests\roundtrip.py "<save folder>\profile.sav" "<save folder>\save_0.sav"   :: read-only
python tests\edit_test.py "<save folder>\profile.sav" "%TEMP%\r2test"               :: edits a copy
python tests\loadout_test.py "<copy of profile.sav>"                                 :: random gear changes, in memory
pip install pillow && python tools\make_icons.py                                    :: rebuild icons
```

## Releasing

Bump `__version__` in `r2save/__init__.py`, add a changelog entry below and a short player-facing entry to
`r2save/whatsnew.py` (shown once after the update), and push to `main`. Then either press
**Actions → Release → Run workflow** (it creates the tag `v<__version__>` on that commit), or push a tag yourself:
`git tag vX.Y.Z && git push origin vX.Y.Z`. The workflow checks the tag against `__version__`, builds the folder build
on Windows, zips it, builds the script package (`tools/make_script_package.py`, for Nexus Mods) and publishes both
with this changelog as notes.

## Changelog

**1.15.0**
- **New design:** buttons, tabs, slots and cards light up softly, tabs dissolve into each other, tiles scroll smoothly
  and the logo answers to clicks. *My items* and the archetypes are tiles (the inventory still has its table). Undo and
  Redo are icons, long notes sit behind a **?** sign. All animations follow the switch in the settings.
- **Messages with Undo:** a note in the corner says what has just happened and can take it back; what changed glows for
  a moment.
- **Search** across the editor (Ctrl+K): items, traits, challenges and places, with where to get them.
- **Backups… compares** a backup with the current save: items, levels, traits, prism and world, before you restore it.
- **Levels of a build:** *Raise levels as in the build* in *My builds* and when pasting a code. It never lowers a level.
- **Relic fragments by rarity:** pick Solid, Regal, Mythic… by name instead of a number.
- **All fields** has a warning on top and asks once before the first edit.
- The window in the game has the look of the editor: item cards, counters on the tabs, the hint in a panel of its own.
- Fixed: World analysis and the window in the game listed items that cannot be got (any more) in the current world. They
  now know what was picked up, what a story choice or the Override Pin has closed, which items need something this world
  does not have, and what was cut from the game. Thanks to LtTaggart for the detailed report.
- Fixed: edit buttons did nothing when no row was selected; now they say so. The teleport map sometimes opened away from
  the zone you load into.

**1.14.0**
- **Prism tab**, arranged like the prism screen of the game: 45 bonuses, 23 fused and 42 legendary ones, their levels and
  the experience of the prism. It keeps to what the game can make. Tested in the game with a prism of +51, a fused and
  a legendary bonus.
- **Builds carry the prism:** build codes and *My builds* keep its bonuses, *Set the prism too* puts them on. The format
  of the code is the same, older versions skip the prism.
- **Themes:** winter, dark and light. The first start is light if Windows is; otherwise winter from December to February
  and dark the rest of the year, until you choose one.
- **Settings** (the gear) replace the **?** window.
- Fixed: the relic keeps the level of its prism in step, as the game does.

**1.13.0**
- **14 interface languages.** New: German, Spanish, French, Italian, Portuguese (Brazil), Ukrainian, Polish, Hungarian,
  Turkish, Simplified Chinese, Japanese and Korean. Item names are translated where RemnantOverseer has them (not in
  Hungarian, Polish, Turkish and Ukrainian). "How to get it" hints, some achievements and What's New stay English.
  Corrections from native speakers are welcome.
- Chinese, Japanese and Korean use the fonts of Windows.
- **Trait points…** on the Traits tab sets how many trait points the character has, also above the game's 85. The game
  accepted 100 points in our test; longer play is untested.
- Fixed: the warning on the Teleport tab was cut off in a small window.

**1.12.0**
- **Challenges tab:** 98 challenges and achievements with progress, steps and rewards, read from the character and the
  account. Pinned ones come first.
- **Goals in the window above the game** (F8): the unfinished challenges with their progress. A pinned goal gets a
  message when it moves on. The game writes this progress only when it saves, so the list says how old it is.
- **Gamepad control** of that window (off by default): hold L3 + R3 to show or hide it; with L3 held, the right stick
  picks and changes lists, a short press of R3 marks. Xbox pads are read through XInput, DualSense and DualShock 4
  straight from the device, read-only and only while the game is in front.
- **Weapons and mods can be deleted** unless they are worn. A mod or mutator in a deleted weapon goes back to the
  inventory; a deleted mod or mutator is taken out of its weapon first, and the question says so.
- **Desktop shortcut** from the **?** window. Ctrl+0 opens the tenth tab.

**1.11.1**
- **Fixed:** *Genesis*, *Monorail* and *Redeemer* added by the editor (1.7.0 to 1.11.0) came without their built-in mod:
  the item database had a wrong path to it, and the game showed an empty mod slot. All item paths were checked against
  the game's own file list; only these three were wrong.
- Weapons that are already broken are found when a save is opened, and the editor offers to restore their mod. Another mod
  put in its place goes back to the inventory, the mutator stays.

**1.11.0**
- **A window in the game**: F8 shows and hides a small window above Remnant 2 (borderless or windowed mode) with what is
  left in the current zone, in the whole world and on your wish list: icon, kind, place and how to get it. Arrow keys,
  End, clicks and the mouse wheel control it; the key and the size can be chosen on the World analysis tab.
- **Messages in the game**: how much is left in a zone you enter, whether a new roll has anything from your wish list,
  what you have found, and at the start of the game which key opens the window. One switch in the **?** window.
- **Wish list**: a star in the Collection, the catalog, World analysis and the window in the game. *Only wish list*
  filters. Kept in `%APPDATA%\Remnant2SaveEditor\wishlist.json`, shared by all characters.
- **World analysis follows the game**: files the game has written are read again in the background, also while the editor
  has no focus; tab, filters, selection and scroll position stay. New filters *Current zone* and *Hide finished*.
- **One-click update** of the .exe folder build, with a SHA-256 check and the old version kept if anything fails. The
  script package does not have it.
- Save files are read in a way that does not stop the game from renaming or deleting them at the same moment.
- **Fixed:** World analysis counted trait books of traits the character already has as missing.

**1.10.0**
- **Traits tab with cards**: an icon for every trait, ten dots, **−** and **+**, *Unlock* for the ones you don't have
  yet, *Reset all*, search. *List* switches back to the table. Levels are limited the way the game does it: the
  primary archetype puts 5 free points into the base traits (gold dots), a trait stops at 10 together with them, and
  the trait of a worn archetype gets its level from the archetype.
- **My builds** (Loadout tab): keep the gear and traits under a name, see what the character has of each build, and
  put one on as a single undoable change, traits included if you like. Builds from a code can be kept too. They are
  stored in `%APPDATA%\Remnant2SaveEditor\builds.json`, shared by all characters.
- **Redo** (Ctrl+Y or Ctrl+Shift+Z). Also new: Ctrl+O opens a file, Ctrl+1 to 9 switch tabs.
- **Max all (10)** on the Character tab sets the XP of every archetype. The game recalculates the level only for the
  archetypes you wear, once you kill an enemy; the hints say so now.
- World analysis: search, filter by kind, trait books are listed too. Teleport map: zoom and *Center*. Tables show the
  sort direction, search fields have a clear button.
- Closing with unsaved changes offers *Save*, *Don't save* and *Cancel*. Without a save file the editor shows a start
  screen instead of empty tabs.
- **Fixed: 1.9.0 did not start with Python 3.8** (Tk 8.6.9): the click animation used something that version does not have.
- **Fixed:** upgrading a mutator or fragment that is in use changed its own level but not the copy of it kept in the
  weapon or relic.
- Fixed: skills on the Loadout tab reacted to the mouse far away from their icon.
- Reading damaged files is stricter, settings are written atomically, and the Game Pass process is recognised as a
  running game (Game Pass saves are still not supported).
- Correction: a level 0 archetype does not cost a trait point, as the notes of 1.9.0 said. The game only handed back a
  point that did not fit next to the free ones. Such archetypes still have to be started in the game first.

**1.9.0**
- **Loadout tab**: the character with every slot around it, arranged like the game's character screen. Click a slot to
  pick an owned item that fits, right-click to take it off. Mods, mutators and fragments are linked from both sides
  the way the game stores them; fragments and the prism move over when the relic is changed. Built-in mods of boss
  weapons and the prism are shown only.
- **Archetypes and skills can be changed.** All places the game keeps an archetype in are written together; the perks
  of the old one are dropped and the game adds the new ones. Archetypes at level 0 or without an unlocked skill are
  refused, because the game took a trait point away with a level 0 one.
- **Build codes**: *Copy build code* puts the gear and traits into a short text (database ids and levels only, no
  personal data). *Paste a code…* checks it, compares it with the character and wears it as one undoable change; a
  check box adds the missing items first. Damaged or forged codes are refused.
- Every archetype has its own **emblem** (also in the item lists) and **figure**; two archetypes show half of each. All
  drawn for the editor (`r2save/icons.py`, `r2save/figure.py`), no game art.
- **Click animations** for buttons, check boxes, cards, tiles, table rows and tabs, paced by the refresh rate of the
  screen. The *Animations* switch in the **?** window turns them off.
- Tabs and lists open faster: buttons and cards are drawn from one large image instead of many small ones.
- **Backups** shows what is inside each backup: archetypes and trait points, or the active world.

**1.8.0**
- **Weapon mods can be added**: all 36 are in *All items* and the Collection, stored like the game stores a mod
  that is not on a weapon. Mods no longer offer *Upgrade level*: they have none in the game.
- **Relic fragments can be added**: all 45 the game has. A new one gets the level of the character's best fragment;
  change it with *Upgrade level* (1 Cracked, 6 Ordinary, 11 Solid, 16 Polished, 21 Regal, 26 Flawless, 31 Mythic) or
  *Upgrade to max…*.
- 14 fragments and 2 traits that were cut from the game are no longer offered or counted in the Collection (784
  items instead of 800).
- **Upgrade level from the tiles**: right-click owned items in *All items* or the Collection, one or several; owned
  tiles show their level.
- **Launch Game** button: starts Remnant 2 through Steam and offers to save unsaved changes first. It turns into
  a red *Launched* while the game runs.
- Fixed: with Python 3.15 on a non-English Windows the editor did not notice that the game was running, so neither the
  warning nor the block on saving worked.
- **Refreshed design**: softer colours in clear steps, rounded buttons, inputs and cards (drawn at startup by
  `r2save/shapes.py`, no extra files or dependencies), column headers aligned with their data, row highlight under
  the mouse. The **Character** tab shows both archetypes and the key numbers as cards.
- **Add item is part of the Inventory tab**: a switch at the top shows *My items* or *All items* (the catalog), with
  one search box for both. When a search finds nothing among the character's items, the editor offers the matches
  from the catalog. Double-clicking an owned item in the catalog jumps to it in *My items*.
- **Tiles with icons** for *All items* (or a table, the choice is remembered) and the Collection. The icons are line
  drawings made for the editor (`r2save/icons.py`), one per kind of item; no game art is used.
- **Right-click menus** in every table and on the Collection tiles.
- **Add many items at once**: multi-select in **All items** and **Collection** (Ctrl/Shift+click, Ctrl+A), and
  **Add all missing…** for everything the Collection filters show. One undoable change. Traits of archetypes below
  level 10 are left out, because the game removes them on load.
- **Save**, **Changes** and **Undo** are active only when there is something to save or undo.
- **World analysis**: only missing items are highlighted (gold), finished places fade.
- **Winter theme** with snow from December to February by the system clock; a switch in the **?** window.
- Item paths under the tables are shown only with *Technical columns* on (or use *Copy path* in the menu).
- Fixed: two item names with stray spaces (*Disciple Vambraces* was sorted first).

**1.7.0**
- **Weapons can be added**: all 112 weapons are in the **Add item** catalog (type *Weapon*) and can be added from
  the **Collection** tab. They are stored exactly like the game stores a new weapon: melee weapons as a plain
  entry, guns with a full clip, and boss weapons together with their built-in mod (for example *Enigma* with
  *Chaos Driver*). Added at +0; upgrade them in game or with **Upgrade to max…**.
- **Quest items → Add Override Pin…** puts the N'Erud Override Pin into the selected world's quest inventory
  (for the Sha'Hala terminal, the Nightweaver's Web or Spark's trade), shaped like the entries the game writes.
  Refused when the world already holds one; other quest items stay non-addable until each is checked in game.

**1.6.1**
- Inventory: **Upgrade to max…** raises weapons (+20, boss weapons +10) and mutators (+10) to the in-game maximum
  in one undoable change, for the selected rows (the table now allows Ctrl/Shift+click multi-select) or, with one
  or none selected, for everything the list shows. It lists what will change first; levels only go up, and items
  whose maximum is unknown are left alone.
- A save with a file format version the editor was not tested on (for example after a game patch) opens
  read-only with an explanation, even if it reproduces byte for byte: an edit could otherwise land in a field
  that now means something else.
- Tests run in CI on every push (Python 3.8 and 3.12): a synthetic save built in code covers the parser, writer,
  compression, safe writes, backups, undo and the "game saved in the meantime" check; UI strings are checked for
  both languages.

**1.6.0**
- New **Collection** tab: every collectable item of the game (800: weapons, mods, mutators, rings, amulets, relics,
  relic fragments, armor, traits, engrams) against what the character owns. A ring with the overall percentage and
  cards per type or per world (click to filter), items as tiles or a list, search and filters (only missing, only
  in the current roll).
- For each item: where to get it in game, and whether one of the worlds rolled now has it (marked with a red
  diamond, with the boss / dungeon / zone). **Add to inventory** (rings, amulets, armor, relics, mutators, engrams,
  traits) and **Teleport to the zone** from the item.
- Teleport: **Map** view next to the table — a diagram of the world's zones joined by their transitions (laid out
  from Ward 13), with each zone's world stones, checkpoints and (optionally) transitions as clickable marks. Click
  selects, double-click teleports, drag and wheel move the map; it opens centred on the current spawn point. The
  save has no coordinates, so this is a diagram of connections, not the in-game map.
- Jumping to a zone that has no stone or checkpoint to pick shows a message instead of an unrelated list.
- Fixed: closing the window could raise a Tcl error when a timer was still pending.

**1.5.5**
- Add item: engrams are labelled *Engram: …* (they were just *Engineer*, easy to miss next to the Technician armor);
  selecting one explains that it is picked in game from the engram list. The 14 items engrams are made from
  (Alien Device, Rusty Medal...) are no longer in the catalog: the game did not accept them when added (player
  report), and the engram itself can be added directly.
- Resources: **Set all…** gives every resource one quantity in one undoable change (Corrupted Shards stay at 10,
  missing DLC alloys are not created).
- Teleport: search box. World analysis: **Copy missing items** puts what the roll still lacks on the clipboard.
- Hover hints on buttons and checkboxes. Hotkeys: Ctrl+F focuses the tab's search, F5 reloads, Delete removes the
  selected catalog item from the inventory.
- Update check: the window shows the changes of the new release (from its notes) and offers *Later* / *Skip this
  version* (before, *No* silently skipped the version for good).
- Russian interface: archetype names are translated (taken from their engrams).
- What's new and the update window fade in (off together with the other animations).

**1.5.4**
- New: **Add trait…** on the Traits tab (and `python -m r2save traits` / `add-trait`): unlocks traits the character
  does not have yet, at level 0, with where to get them in game. Archetype traits (unlocked by an archetype at
  level 10) ask first, since the game may take them back if that archetype is lower.
- Fixed: the Traits tab labelled many ordinary traits (Bloodstream, Blood Bond...) as *core*; only Vigor,
  Endurance, Spirit and Expertise are.
- Fixed: Gifted and Barrier were treated as archetypes (greyed out, not counted in the trait point budget).
- Archetype level is set with a 0–10 slider instead of typing XP; the editor fills in the XP the level needs
  (thresholds from the Remnant 2 wiki, matching real saves) and shows the XP to the next level.
- Add trait: search box. Inventory: the selected item shows where it comes from in game.
- World analysis: the *Where* column is wider. Closing the window no longer writes Tk errors to `editor.log`.
- Dialogs (Changes, Backups, Add trait...) scale with the Windows display scaling; they were cut off at 125 %.

**1.5.3**
- New: a startup splash with a loading bar (the save is read while it is shown) and an animated emblem; smooth tab
  transitions (the underline glides to the selected tab, the page slides in). Switch them off in the **?** window
  (*Animations*).
- New: **What's new** window, shown once after an update (also a button in the **?** window).
- Language choice is a menu now: the language button in the top-right corner (**EN ▾**) lists the languages.
- Fixed: the Russian interface did not fit the window (tabs, column headers and the character list were cut off). The
  default window size now follows the Windows display scaling (125 %, 150 %) and never starts smaller than its content.
- Fixed: the warning at the bottom of the Teleport tab (and the second note on the Character tab) was pushed out of
  the window and not visible.
- Fixed: when one file was written and the other was not (e.g. disk or antivirus error), Undo crashed and the change
  list still showed the written edits. Now the message says which file was written, and only the unsaved edits stay.
- Fixed: adventure names such as *Adventure: DLC3_OneShot* are shown readably (*N'Erud (The Dark Horizon)*); quest
  items lying directly in the item folder no longer make their own inventory category.
- Tables keep the selection, scroll position, sort order and expanded rows after an edit instead of jumping to the top.
- The window remembers its size and position, the open tab and the world picked on Teleport / World analysis.
- Technical columns (data type, IDs) are hidden behind a **Technical columns** checkbox (Inventory, Teleport).
- Add item tab: manual add by path is folded away, so the catalog shows more rows.
- Translated the rest of the Russian interface: power level, item level, trait rank, inventory categories, adventures.
- Ctrl+Z / Ctrl+S work with a Cyrillic keyboard layout too, and only in the main window (not in dialogs).
- The file path in the header is shortened so it no longer runs into the title.
- The **?** window shows the log path for the script package too.

**1.5.2**
- Fixed: the **?** window was cut off at some display scalings, hiding the *Check for updates at startup* checkbox and
  the buttons. The window now grows to fit its content.
- Add item tab: items you already own are now shown by default, marked with ✓ and counted ("N items, M already
  owned"), instead of being hidden (the *Hide owned* checkbox is still there). Searching for a set you own used to
  return nothing, which looked like the editor did not see it (the Engineer armor set is named *Technician ...* in
  the item data).
- Add item tab: new **Remove from inventory** button for the selected owned item, with the same safety checks and
  confirmation as Inventory > Delete.
- Inventory: armor, rings and amulets show quantity 1 instead of an empty cell (they have no quantity field).
- New: a red banner at the top of the window while Remnant 2 is running ("close the game completely"), checked every
  few seconds, so you do not edit first and find out only when saving.
- Add item tab: new **Add whole set** button for armor (it appears when the Armor filter is on or an armor piece is selected). Select any piece of a set and all missing pieces are added in
  one undoable step (27 four-piece sets in the catalog). Verified in game.
- **?** window: new **Open log folder** button (the folder with `editor.log`, the file to attach to a bug report).
- Verified in game: adding a ring, armor, a mutator and a consumable; deleting a ring; changing trait levels.

**1.5.1**
- New: update check. Once a day (and on the **Check now** button in the **?** window) the editor asks GitHub
  whether a newer release exists and offers to open the download page. Notification only: nothing is downloaded or
  installed automatically. Can be switched off in `settings.json` (`"check_updates": false`). The **?** window has a checkbox for it
  from 1.5.2 on; in 1.5.1 it is cut off at some display scalings.
- Fixed: the editor did not notice that Remnant 2 was running (`tasklist` shortens the process name to 25
  characters, so the check never matched) and saved while the game was open. Now it refuses and asks you to close
  the game completely, as intended. Saving while the game runs can be undone by the game itself (it rewrites its
  files), so the changes may not stay.

**1.5.0**
- Saves the editor does not fully understand (e.g. after a game update) open read-only: on load the file must
  write back byte-for-byte unchanged, otherwise editing and saving are refused. Clear messages for damaged files,
  unknown formats and failed pre-save checks, with what to report (CLI too).
- Adding a DLC item asks once per session: without the DLC the item stays locked in the inventory.

**1.4.0**
- Releases on GitHub: a zipped Windows folder build (no Python needed), built by GitHub Actions from the tag.
  `build.bat` now builds that folder by default; `build.bat onefile` builds one exe (Defender flagged that one).
- Upgrade levels are capped per item: special / boss weapons +10, standard weapons +20, mutators 10. The inventory
  shows `+7 / 10`, the level prompt says which kind it is, `set-level` refuses higher values.

**1.3.0**
- Quest items: Inventory → **Quest items…** lists what each world keeps in its own inventory (keys, coins…) and can
  duplicate Crimson King Coins (`python -m r2save quest-items` / `dup-quest-item`). Other quest items are read-only.

**1.2.1**
- Opening world stones confirmed in game; the confirmation no longer says "not tested".

**1.2.0**
- Open world stones: one or all stones of a world become available in the in-game travel menu
  (Teleport tab buttons, `python -m r2save open-stone`). Only the stone's `IsActive` flag changes — the same flag the
  game sets when you touch it.

**1.1.3**
- Undiscovered world stone warning corrected: one tested case gave a black screen, another worked. The CLI warns
  instead of refusing (`--undiscovered-ok` removed).

**1.1.2**
- Undiscovered world stones are marked ⚠ and need an explicit confirmation (black screen on load, tested);
  the CLI refuses them without `--undiscovered-ok`.

**1.1.1**
- Teleport shows world stones by their in-game travel-menu names (read from the save, every world and DLC), also in
  `python -m r2save worlds`.

**1.1.0**
- Delete items from the inventory (safe kinds only, with checks for equipped / attached / radial-bound items).
- Trait point budget on the Traits tab, warnings before overspending and on save.
- Backup rotation: keep the newest N editor backups per file (default 20).
- About window (**?**), version number, version info in the .exe properties, `--version` in the CLI.
- GUI split into one module per tab (`r2save/ui/`).

**1.0.0** — first public version.

## Credits

- [**lib.remnant2.saves**](https://github.com/AndrewSav/lib.remnant2.saves) by Andrew Savinykh: the save format; `r2save/core.py` is a Python port (MIT).
- [**lib.remnant2.analyzer**](https://github.com/AndrewSav/lib.remnant2.analyzer) by Andrew Savinykh: item and loot database (MIT).
- [**Remnant 2 Prism Planner**](https://github.com/AndrewSav/remnant-two-prism-planner) by Andrew Savinykh: names of the prism bonuses (MIT).
- [**RemnantOverseer**](https://github.com/Angelore/remnant-two-overseer) by Angelore: item names in all languages but Hungarian, Polish, Turkish and Ukrainian (MIT).
- [**Montserrat**](https://github.com/JulietaUla/Montserrat): UI font (SIL OFL 1.1).

Details in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

**AI disclosure:** the code was written largely by Claude (Anthropic, via Claude Code); the author set the
requirements, made the design decisions and tested every feature on his own saves in game.

## License

[MIT](LICENSE) © 2026 Dima (distrix11).

Remnant and Remnant II are trademarks of their respective owners. This project is not affiliated with or endorsed
by Gunfire Games or Gearbox Publishing, and contains no game assets.
