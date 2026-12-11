MacFinder OS - bootable ISO kit
===============================
You do NOT need Linux. GitHub builds the ISO for you (free, about 20-40 minutes).

1. Make a free account at github.com and click New repository (any name). Private is fine.
2. Unzip this kit. Upload ALL of it to the repository: "Add file" > "Upload files" > drag everything in
   (macfinder, overlay, build-iso.sh, README.txt and the .github folder).
   If GitHub skips the hidden ".github" folder: Add file > Create new file, type
   .github/workflows/build-iso.yml  and paste in the contents of that file from this kit.
3. Click the "Actions" tab > "Build MacFinder OS ISO" > "Run workflow" > Run.
4. When it turns green, open the repository's "Releases" (right side) and download MacFinderOS.iso
   (it is also under the run's "Artifacts").
5. Use the ISO:
   - Virtual machine (easiest test): VirtualBox or VMware > new Linux 64-bit VM, 4 GB RAM, attach the ISO, start.
   - Real PC: write it to a USB stick with balenaEtcher or Rufus (choose "DD mode"), then boot from the USB.
     Works on BIOS and UEFI PCs.

SAVING YOUR DATA (OLD WAY, second stick): a live ISO forgets everything when you turn it off. To keep your account, notes, settings and
apps, plug in a second USB stick (or use a spare disk partition), format it ext4, exFAT or NTFS, and give it the
label MACDATA before booting. It is picked up automatically.

Inside the ISO the OS runs on a Linux version of the server (macfinder/server.py): real files, real Terminal,
real system info. Shut Down in the Apple menu powers the PC off.

Build it yourself on Linux/WSL instead:  bash build-iso.sh   (output: build/MacFinderOS.iso)

WHAT IS WIRED TO THE REAL PC INSIDE THE ISO
  Files, folders, Trash (~/.local/share/Trash), Terminal (bash, Python), system info, battery, Wi-Fi list AND joining
  a network (Settings > Wi-Fi: click a network name), volume (Control Center / Sound slider), Restart and Shut Down
  (Apple menu really reboots / powers off the PC).
NOT WIRED (the screen shows them, but they do not change the hardware):
  Bluetooth toggle, Airplane Mode, screen brightness is a software dimmer, printers, AirDrop/FaceTime camera,
  Messages/Mail only work inside this PC, Weather/Maps/Monaco editor/built-in Python need internet.


LIVE USB THAT SAVES YOUR SETUP (new)
  1. Write MacFinderOS.iso to a USB stick of 8 GB or more with balenaEtcher, or Rufus in "DD Image" mode.
     (Do not use Rufus "ISO Image" mode - it fills the whole stick and leaves no room for your data.)
  2. Boot the PC from that USB. The first time, it adds a data partition in the unused space of THE SAME USB
     (about 20 seconds). Your setup, account, notes, settings, apps, Time Machine backups and your Desktop /
     Documents / Downloads / Pictures files are saved there from then on.
  3. Next boots go straight to the login screen with everything as you left it.
  It runs from the USB only. There is no installer, and it never formats, mounts or writes to any other disk
  in the PC. Always use Apple menu > Shut Down so your data is written before you unplug the stick.
  To start over: reflash the USB (that also erases your saved data on that stick).
  If saving does not work, open Terminal in the OS and run:  cat /tmp/persist.log   and send it to me.


CLEAN BOOT (no text screen)
  The OS now starts as its own full-screen service, not from a terminal login, and the kernel text is switched off.
  You should see: PC logo / a short boot menu (it picks "Live system" by itself) -> a black screen for about 10-20 seconds
  (longer the very first time, while it prepares the storage on the USB) -> the Apple logo -> the macOS startup.
  If you ever get a plain black screen for more than a minute: press Ctrl+Alt+F2, log in with user / live, and run
  journalctl -u macfinder -b   then send me what it prints.
