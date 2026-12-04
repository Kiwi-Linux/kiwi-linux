"""User accounts in the target system."""
import os
import subprocess

from .util import run, write_file

DEFAULT_GROUPS = ["sudo", "adm", "cdrom", "audio", "video", "plugdev", "netdev",
                  "lpadmin", "bluetooth", "scanner", "users", "render", "input"]


def hash_password(password):
    """SHA-512 crypt hash (accepted by chpasswd -e and the config file)."""
    return subprocess.run(["openssl", "passwd", "-6", "-stdin"], input=password,
                          capture_output=True, text=True, check=True).stdout.strip()


def _existing_groups(target):
    groups = set()
    with open(os.path.join(target, "etc/group")) as f:
        for line in f:
            groups.add(line.split(":", 1)[0])
    return groups


def _no_password(name, target):
    """An account without a password: empty password at the login screen and lock
    screen, and sudo and admin (polkit) actions without asking."""
    run(["passwd", "-d", name], chroot=target)
    sudoers = os.path.join(target, "etc/sudoers.d/kiwi-no-password")
    write_file(sudoers, f"{name} ALL=(ALL:ALL) NOPASSWD: ALL\n", mode=0o440)
    write_file(os.path.join(target, "etc/polkit-1/rules.d/49-kiwi-no-password.rules"),
               "// Kiwi Linux: this account was installed without a password.\n"
               "polkit.addRule(function(action, subject) {\n"
               f"    if (subject.user == \"{name}\") return polkit.Result.YES;\n"
               "});\n")


def create_user(cfg, target):
    u = cfg["user"]
    groups = [g for g in DEFAULT_GROUPS if g in _existing_groups(target)]
    run(["useradd", "-m", "-s", "/bin/bash", "-c", u.get("fullname") or u["name"],
         "-G", ",".join(groups), u["name"]], chroot=target)
    if u.get("no_password"):
        _no_password(u["name"], target)
    elif u.get("password"):
        run(["chpasswd"], chroot=target, input=f"{u['name']}:{u['password']}\n", quiet=False)
    else:
        run(["chpasswd", "-e"], chroot=target, input=f"{u['name']}:{u['password_hash']}\n")

    root_pw = cfg.get("root_password")
    root_hash = cfg.get("root_password_hash")
    if root_pw:
        run(["chpasswd"], chroot=target, input=f"root:{root_pw}\n")
    elif root_hash:
        run(["chpasswd", "-e"], chroot=target, input=f"root:{root_hash}\n")
    else:
        run(["passwd", "-l", "root"], chroot=target)

    if u.get("autologin"):
        write_file(os.path.join(target, "etc/sddm.conf.d/kiwi-autologin.conf"),
                   f"[Autologin]\nUser={u['name']}\nSession=plasma.desktop\n")

    # Keyboard layout for the Plasma session
    kb = cfg["keyboard"]
    home = os.path.join(target, "home", u["name"])
    write_file(os.path.join(home, ".config/kxkbrc"),
               "[Layout]\n"
               f"LayoutList={kb['layout']}\n"
               f"VariantList={kb.get('variant') or ''}\n"
               "Use=true\n")
    run(["chown", "-R", f"{u['name']}:{u['name']}", f"/home/{u['name']}/.config"], chroot=target)
