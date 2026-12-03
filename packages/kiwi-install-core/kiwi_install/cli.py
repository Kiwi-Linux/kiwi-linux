"""kiwi-install: the Kiwi Linux installer backend.

  kiwi-install install --config install.json [--json]   install (root)
  kiwi-install validate --config install.json            check a config, print problems
  kiwi-install probe                                     disks, firmware, memory (JSON)
  kiwi-install min-size PARTITION                        smallest size to shrink to (MiB)
  kiwi-install os-prober                                 other installed systems (JSON)
  kiwi-install list timezones|locales|keymaps            choices for front-ends (JSON)
  kiwi-install defaults                                  default config (JSON)
"""
import argparse
import json
import sys

from . import config, probe
from .util import InstallError, Reporter, set_reporter


def main(argv=None):
    ap = argparse.ArgumentParser(prog="kiwi-install", description="Kiwi Linux installer backend")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("install"); p.add_argument("--config", required=True); p.add_argument("--json", action="store_true")
    p = sub.add_parser("validate"); p.add_argument("--config", required=True)
    sub.add_parser("probe")
    p = sub.add_parser("min-size"); p.add_argument("partition")
    sub.add_parser("os-prober")
    p = sub.add_parser("list"); p.add_argument("what", choices=["timezones", "locales", "keymaps"])
    sub.add_parser("defaults")
    a = ap.parse_args(argv)

    if a.cmd == "probe":
        print(json.dumps(probe.summary(), indent=2))
    elif a.cmd == "min-size":
        print(json.dumps({"partition": a.partition, "min_mib": probe.min_size_mib(a.partition)}))
    elif a.cmd == "os-prober":
        print(json.dumps(probe.other_systems()))
    elif a.cmd == "list":
        print(json.dumps({"timezones": probe.timezones, "locales": probe.locales,
                          "keymaps": probe.keymaps}[a.what]()))
    elif a.cmd == "defaults":
        print(json.dumps(config.DEFAULTS, indent=2))
    elif a.cmd == "validate":
        errs = config.validate(config.load(a.config))
        print(json.dumps({"ok": not errs, "errors": errs}))
        return 0 if not errs else 1
    elif a.cmd == "install":
        rep = Reporter(json_mode=a.json)
        set_reporter(rep)
        # modules imported REPORTER at import time: point them at the new one
        from . import disk, install, system, util, users  # noqa: F401
        for m in (disk, install, system):
            m.REPORTER = rep
        util.REPORTER = rep
        try:
            install.install(config.load(a.config))
        except InstallError as e:
            rep.error(str(e))
            return 1
        except Exception as e:  # unexpected: report, keep the traceback in the log
            import traceback
            if rep.log_file:
                rep.log_file.write(traceback.format_exc())
            rep.error(f"unexpected error: {e}")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
