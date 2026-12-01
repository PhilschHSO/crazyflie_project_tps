"""Read drone information for meta.yaml (firmware, decks, battery)."""
from cflib.crazyflie.log import LogConfig
from cflib.crazyflie.syncLogger import SyncLogger


def read_battery_voltage(scf):
    conf = LogConfig(name="vbat", period_in_ms=100)
    conf.add_variable("pm.vbat", "float")
    with SyncLogger(scf, conf) as logger:
        for _, data, _ in logger:
            return round(float(data["pm.vbat"]), 3)


def drone_meta(scf):
    cf = scf.cf
    rev0 = int(cf.param.get_value("firmware.revision0"))
    rev1 = int(cf.param.get_value("firmware.revision1"))
    decks = [n for n in cf.param.toc.toc.get("deck", {})
             if cf.param.get_value(f"deck.{n}") == "1"]
    return {
        "firmware_revision": f"{rev0:08x}{rev1:04x}",
        "firmware_modified": cf.param.get_value("firmware.modified") == "1",
        "protocol_version": cf.platform.get_protocol_version(),
        "decks": decks,
    }
