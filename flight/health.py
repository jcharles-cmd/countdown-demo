# DM-1 onboard health checks.
# The spacecraft judges its own health against these limits and reports the result.
# Status codes: 0 GREEN (nominal), 1 YELLOW (watch it), 2 RED (act now), 3 NO DATA.

GREEN = 0
YELLOW = 1
RED = 2
NODATA = 3
NAMES = ("GREEN", "YELLOW", "RED", "NO DATA")

# Each limit: (red_low, yellow_low, yellow_high, red_high).
# GREEN is between yellow_low and yellow_high.
LIMITS = {
    # Battery (the battery knob simulates it, modeled as 4 AA NiMH cells). Nominal 4.8 V;
    # below 4.3 V is nearly empty; above 6.0 V is wrong.
    "bat_v": (4.3, 4.6, 5.6, 6.0),
    # Air temperature in the spacecraft (deg C). Electronics like 0 to 40.
    "air_c": (-10.0, 0.0, 40.0, 50.0),
    # Body rotation rate (deg/s). Fast spin means tumbling.
    "rate": (-1.0, -1.0, 10.0, 30.0),
    # Radio signal strength (dBm). Closer to 0 is stronger.
    "rssi": (-85.0, -70.0, 0.0, 10.0),
}


def check(name, value):
    """Return the status code for one telemetry value."""
    if value is None:
        return NODATA
    red_lo, yel_lo, yel_hi, red_hi = LIMITS[name]
    if value < red_lo or value > red_hi:
        return RED
    if value < yel_lo or value > yel_hi:
        return YELLOW
    return GREEN


def worst(*codes):
    """Overall status = the worst subsystem. NO DATA counts as worse than YELLOW, better than RED."""
    rank = {GREEN: 0, YELLOW: 1, NODATA: 2, RED: 3}
    out = GREEN
    for c in codes:
        if rank[c] > rank[out]:
            out = c
    return out


def evaluate(tlm):
    """Add h_pwr, h_thm, h_adcs, h_com and h_all to a telemetry dict."""
    tlm["h_pwr"] = check("bat_v", tlm.get("bat_v"))
    tlm["h_thm"] = check("air_c", tlm.get("air_c"))
    tlm["h_adcs"] = check("rate", tlm.get("rate"))
    tlm["h_com"] = check("rssi", tlm.get("rssi"))
    tlm["h_all"] = worst(tlm["h_pwr"], tlm["h_thm"], tlm["h_adcs"], tlm["h_com"])
    return tlm
