"""The installation sequence."""
import os

from . import disk as disklib
from . import system
from .config import firmware, validate
from .util import REPORTER, InstallError

TARGET = "/mnt/kiwi-target"


def install(cfg, target=TARGET):
    errs = validate(cfg)
    if errs:
        raise InstallError("invalid configuration:\n  " + "\n  ".join(errs))
    if os.geteuid() != 0:
        raise InstallError("the installer must run as root")
    fw = firmware(cfg)
    REPORTER.log(f"Firmware: {fw}, disk mode: {cfg['disk']['mode']}, "
                 f"filesystem: {cfg['disk']['filesystem']}, bootloader: {cfg['disk']['bootloader']}")
    system.find_source(cfg)              # fail early if there is nothing to install

    layout = None
    try:
        REPORTER.step("partition", "Preparing the disk", 0.01)
        layout = disklib.prepare(cfg, target)

        REPORTER.step("copy", "Copying Kiwi Linux to the disk", 0.10)
        system.copy_system(cfg, target, 0.10, 0.70)

        with system.Chroot(target, system.find_medium(cfg), fw == "uefi"):
            REPORTER.step("configure", "Setting up the system", 0.71)
            system.write_fstab(layout, target)
            system.configure_locale(cfg, target)
            REPORTER.progress(0.74)
            system.configure_keyboard(cfg, target)
            system.configure_time_and_host(cfg, target)

            REPORTER.step("users", "Creating your account", 0.76)
            from .users import create_user
            create_user(cfg, target)

            REPORTER.step("cleanup", "Removing live-session software", 0.78)
            system.remove_live_bits(target)
            system.configure_kiwi(cfg, target)
            system.configure_snapper(layout, target)

            REPORTER.step("initramfs", "Preparing the boot files", 0.84)
            system.rebuild_initramfs(target)

            REPORTER.step("bootloader", "Installing the boot loader", 0.92)
            system.install_bootloader(cfg, layout, target)

        REPORTER.step("finish", "Finishing", 0.99)
    finally:
        disklib.unmount(target)
    REPORTER.progress(1.0)
    REPORTER.done()
