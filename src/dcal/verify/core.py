"""Verification on an independent patch set (M6)."""

from __future__ import annotations

import math
from typing import Any, cast

from dcal.sim.display import xyz_to_xy


def xyz_to_lab(xyz: list[float]) -> list[float]:
    # D65 reference
    xn, yn, zn = 95.047, 100.0, 108.883
    f = []
    for v, n in zip(xyz, [xn, yn, zn], strict=False):
        r = v / n
        if r > 0.008856:
            f.append(r ** (1.0 / 3.0))
        else:
            f.append(7.787 * r + 16.0 / 116.0)
    L = 116.0 * f[1] - 16.0
    a = 500.0 * (f[0] - f[1])
    b = 200.0 * (f[1] - f[2])
    return [L, a, b]


def ciede2000(lab1: list[float], lab2: list[float]) -> float:
    L1, a1, b1 = lab1
    L2, a2, b2 = lab2
    # Standard CIEDE2000
    C1 = math.hypot(a1, b1)
    C2 = math.hypot(a2, b2)
    Cbar = (C1 + C2) / 2.0
    G = 0.5 * (1.0 - math.sqrt(Cbar**7 / (Cbar**7 + 25.0**7))) if Cbar > 0 else 0.0
    a1p = a1 * (1.0 + G)
    a2p = a2 * (1.0 + G)
    C1p = math.hypot(a1p, b1)
    C2p = math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360.0
    h2p = math.degrees(math.atan2(b2, a2p)) % 360.0
    dLp = L2 - L1
    dCp = C2p - C1p
    if C1p * C2p == 0:
        dhp = 0.0
    else:
        dh = h2p - h1p
        if dh > 180:
            dh -= 360
        elif dh < -180:
            dh += 360
        dhp = 2.0 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2.0))
    Lbarp = (L1 + L2) / 2.0
    Cbarp = (C1p + C2p) / 2.0
    if C1p * C2p == 0:
        hbarp = h1p + h2p
    else:
        if abs(h1p - h2p) <= 180:
            hbarp = (h1p + h2p) / 2.0
        else:
            if h1p + h2p < 360:
                hbarp = (h1p + h2p + 360) / 2.0
            else:
                hbarp = (h1p + h2p - 360) / 2.0
    T = (
        1.0
        - 0.17 * math.cos(math.radians(hbarp - 30))
        + 0.24 * math.cos(math.radians(2 * hbarp))
        + 0.32 * math.cos(math.radians(3 * hbarp + 6))
        - 0.20 * math.cos(math.radians(4 * hbarp - 63))
    )
    dTheta = 30.0 * math.exp(-(((hbarp - 275.0) / 25.0) ** 2))
    Rc = 2.0 * math.sqrt(Cbarp**7 / (Cbarp**7 + 25.0**7))
    SL = 1.0 + (0.015 * (Lbarp - 50.0) ** 2) / math.sqrt(20.0 + (Lbarp - 50.0) ** 2)
    SC = 1.0 + 0.045 * Cbarp
    SH = 1.0 + 0.015 * Cbarp * T
    RT = -math.sin(math.radians(2 * dTheta)) * Rc
    kL = kC = kH = 1.0
    dE = math.sqrt(
        (dLp / (kL * SL)) ** 2
        + (dCp / (kC * SC)) ** 2
        + (dhp / (kH * SH)) ** 2
        + RT * (dCp / (kC * SC)) * (dhp / (kH * SH))
    )
    return dE


PATCH_SET = {
    "grey_ramp": [i / 20.0 for i in range(21)],
    "primaries": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
    "secondaries": [[1, 1, 0], [0, 1, 1], [1, 0, 1]],
}


def verify(display: Any, sensor: Any, tier: int = 2) -> dict[str, Any]:
    results: dict[str, Any] = {"tier": tier, "patches": {}}
    # Grey ramp
    grey_ramp: list[Any] = cast(list[Any], PATCH_SET.get("grey_ramp", []))
    grey_vals: list[Any] = []
    for lvl in grey_ramp:
        r = sensor.measure([lvl, lvl, lvl])
        grey_vals.append(r)
    # gamma fit
    import math as _m

    xs, ys = [], []
    for lvl, r in zip(grey_ramp, grey_vals, strict=False):
        if lvl > 0.05:
            xyz = r.xyz if r.xyz is not None else None
            if xyz is not None:
                ys.append(xyz[1])
                xs.append(lvl)
    # simple gamma fit
    xs_log = [_m.log(x) for x in xs if x > 0]
    ys_log = [_m.log(y) for y in ys if y > 0]
    gamma_fit = 0.0
    if len(xs_log) >= 3:
        mx = sum(xs_log) / len(xs_log)
        my = sum(ys_log) / len(ys_log)
        num = sum((x - mx) * (y - my) for x, y in zip(xs_log, ys_log, strict=False))
        den = sum((x - mx) ** 2 for x in xs_log)
        if den > 0:
            gamma_fit = num / den
    results["gamma_fit"] = gamma_fit

    # White point
    w = sensor.measure([1.0, 1.0, 1.0])
    xyz = w.xyz if w.xyz is not None else None
    if xyz is not None:
        x, y = xyz_to_xy(xyz)
        results["white_xy"] = [x, y]
        results["white_Y"] = xyz[1]

    # dE2000 for primaries (Tier 2 only meaningful) vs sRGB targets
    if tier >= 2:
        des = []
        primaries = cast(list[Any], PATCH_SET.get("primaries", []))
        for p in primaries:
            r = sensor.measure(p)
            if r.xyz is not None:
                lab = xyz_to_lab(r.xyz)
                # reference: perfect primary not computed here; store measured
                des.append({"patch": p, "xyz": r.xyz, "lab": lab})
        results["primaries"] = des

    # Neutral imbalance for grey ramp
    imbs = []
    for r in grey_vals:
        if r.rgb is not None:
            imbs.append(max(r.rgb) - min(r.rgb))
    results["max_grey_imbalance"] = float(max(imbs)) if imbs else 0.0
    return results
