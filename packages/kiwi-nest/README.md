# Kiwi Nest

System snapshots for [Kiwi Linux](https://kiwi-linux.github.io): go back to how the system
was before an update, a new kernel or an experiment.

- **Snapshots:** see what each one was made for, make your own, rename, protect or delete them.
- **Restore:** put back the whole system, or only single files. The current system is saved
  as a snapshot first.
- **Storage:** free space, what each snapshot takes up, and a check of the disk for errors.
- **Settings:** how many snapshots to keep, and snapshots on a schedule.

Snapshots cover the system, not `/home`, and live on the same disk. They are not a backup.

## How restoring works

The Kiwi Linux installer puts the system in the Btrfs subvolume `@` and Snapper's snapshots in
`@snapshots`. `nest-helper` (root, through polkit) makes a writable copy of the snapshot, swaps it
with `@` in one step, and prepares the boot menu. The running system isn't touched, and the
restored one starts with the next restart. If preparing the boot menu fails, the swap is undone.

Kernels that snapshots don't contain are handled per boot setup:

- **GRUB:** kernels are part of the snapshot.
- **GRUB with encryption:** `/boot` is its own partition. Kernels the snapshot has no modules for
  move to `/boot/kiwi-nest`, and come back if a later restore needs them.
- **systemd-boot:** the entries on the EFI partition are made again from the snapshot.

A snapshot that none of the available kernels fits is refused. If you start the computer from a
snapshot in the GRUB menu, Kiwi Nest offers to restore that one.

## Where it is developed

This repository is a mirror of [`packages/kiwi-nest`](https://github.com/Kiwi-Linux/kiwi-linux/tree/main/packages/kiwi-nest)
in [Kiwi-Linux/kiwi-linux](https://github.com/Kiwi-Linux/kiwi-linux), where Kiwi Linux is
built. Please open issues and pull requests there.

## Building

```
make check
dpkg-buildpackage -b -us -uc
```

Packages are published in the Kiwi apt repository, <https://kiwi-linux.github.io/apt>.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
