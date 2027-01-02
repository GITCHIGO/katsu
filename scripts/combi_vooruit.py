"""
Draait H-A, H-D, de twee verkenningen (ronde getallen, Turtle Soup) en goud overnacht opnieuw, met exact dezelfde
code, op de doorlopende data tot nu (…_M15_tot_nu.pkl), zodat ook zij een vooruit-periode (vanaf 10 okt 2026) hebben.
Schrijft naar een aparte map; de oorspronkelijke bestanden in katsu-data blijven onaangeroerd.

Gebruik: python -m scripts.combi_vooruit <map met *_M15_tot_nu.pkl> <katsu-data map> <werkmap>
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pandas as pd

import scripts.goudnacht as GN
import scripts.ha_test as HA
import scripts.hd_test as HD
import scripts.verken2_build as V2

END = "2027-01-01"


def main(m15_dir, data_dir, work):
    work = Path(work); link = work / "m15link"; tmp = work / "data"
    link.mkdir(parents=True, exist_ok=True); tmp.mkdir(parents=True, exist_ok=True)
    for m in ("EURUSD", "GBPUSD", "XAUUSD"):                 # de scripts verwachten *_M15_full.pkl
        dst = link / f"{m}_M15_full.pkl"
        if dst.exists() or dst.is_symlink():
            dst.unlink()
        dst.symlink_to(Path(m15_dir).resolve() / f"{m}_M15_tot_nu.pkl")
    if (Path(data_dir) / "historiek").exists() and not (tmp / "historiek").exists():
        shutil.copytree(Path(data_dir) / "historiek", tmp / "historiek")
    # alleen de periode 2025–nu (2010–2019 verandert niet)
    V2.END = pd.Timestamp(END)
    V2.PERIODS = {1: ("speelveld 2025–nu", "2024-09-01", END, "2025-01-01", END)}
    if not (tmp / "verken2" / "TS.csv").exists():
        V2.main(link, tmp, work / "verken2.json")
    GN.PERIODS[1] = ("2025–nu", "2024-06-01", END, "2025-01-01", "2026-12-31")     # 2017–2019 blijft erbij
    GN.main(link / "XAUUSD_M15_full.pkl", tmp, work / "goudnacht.md", work / "goudnacht.json")
    HA.main(link, tmp, work / "ha.md")
    HD.main(link, tmp, work / "hd.md")
    od = Path(data_dir) / "combi"; od.mkdir(exist_ok=True)
    for src, name in ((tmp / "verken2" / "RG.csv", "RG.csv"), (tmp / "verken2" / "TS.csv", "TS.csv"),
                      (tmp / "goudnacht" / "trades.csv", "goudnacht.csv"),
                      (tmp / "ha" / "ha_v0.1_2025-26.csv", "ha.csv"), (tmp / "ha" / "hd_v0.1_2025-26.csv", "hd.csv")):
        x = pd.read_csv(src)
        t = pd.to_datetime(x.fill_time, format="mixed")
        print(name, len(x), t.min(), t.max())
        x.to_csv(od / name, index=False)


if __name__ == "__main__":
    main(*sys.argv[1:4])
