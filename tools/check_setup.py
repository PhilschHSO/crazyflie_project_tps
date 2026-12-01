"""Quick health check of the Crazyflie setup.

Connects to the drone and prints firmware revision, detected decks,
battery voltage and Lighthouse base station reception.

Usage (cfclient must be closed, only one program can use the radio):
    python tools/check_setup.py
    CFLIB_URI=radio://0/80/2M/E7E7E7E7E7 python tools/check_setup.py
"""
import logging
import time

import cflib.crtp
from cflib.crazyflie import Crazyflie
from cflib.crazyflie.log import LogConfig
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie
from cflib.crazyflie.syncLogger import SyncLogger
from cflib.utils import uri_helper

URI = uri_helper.uri_from_env(default="radio://0/80/2M/E7E7E7E7E7")

logging.basicConfig(level=logging.ERROR)


def has_log_var(cf, name):
    group, var = name.split(".")
    return var in cf.log.toc.toc.get(group, {})


def read_log_once(scf, names):
    conf = LogConfig(name="check", period_in_ms=100)
    for name in names:
        conf.add_variable(name)
    with SyncLogger(scf, conf) as logger:
        for _, data, _ in logger:
            return data


def bitmask_to_list(mask, n=16):
    return [i for i in range(n) if mask & (1 << i)]


def main():
    cflib.crtp.init_drivers()
    print(f"Connecting to {URI} ...")
    with SyncCrazyflie(URI, cf=Crazyflie(rw_cache="./cache")) as scf:
        cf = scf.cf
        print("Connected.\n")

        # Firmware
        rev0 = int(cf.param.get_value("firmware.revision0"))
        rev1 = int(cf.param.get_value("firmware.revision1"))
        modified = cf.param.get_value("firmware.modified") == "1"
        print("Firmware")
        print(f"  revision   : {rev0:08x}{rev1:04x}")
        print(f"  modified   : {modified}")
        print(f"  protocol   : {cf.platform.get_protocol_version()}\n")

        # Decks (params deck.bc* are 1 when the deck is detected)
        decks = [name for name, _ in cf.param.toc.toc.get("deck", {}).items()
                 if cf.param.get_value(f"deck.{name}") == "1"]
        print("Decks detected")
        print("  " + (", ".join(decks) if decks else "none") + "\n")

        # Battery and Lighthouse
        names = ["pm.vbat"]
        lh = has_log_var(cf, "lighthouse.bsActive")
        if lh:
            names += ["lighthouse.bsActive", "lighthouse.bsReceive"]
        time.sleep(0.5)
        data = read_log_once(scf, names)

        print("Battery")
        print(f"  voltage    : {data['pm.vbat']:.2f} V\n")

        print("Lighthouse")
        if not lh:
            print("  no Lighthouse log variables (deck missing?)")
        else:
            print(f"  receiving  : base stations {bitmask_to_list(data['lighthouse.bsReceive'])}")
            print(f"  active     : base stations {bitmask_to_list(data['lighthouse.bsActive'])}")
            print("  (active = received AND geometry/calibration known)")


if __name__ == "__main__":
    main()
