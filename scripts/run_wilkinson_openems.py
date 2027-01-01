"""wilkinson 模板真跑冒烟：build_geometry → solve → sparams.csv 解析。"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from rfauto.adapters.em_solver_base import EMSolverConfig
from rfauto.adapters.openems_solver import OpenEMSSolver
from rfauto.adapters.openems_templates import TEMPLATE_NOMINAL


def resolve_openems_exe() -> str:
    """按 RFAUTO_OPENEMS_BIN（与 configs/solvers.yaml 同口径）或 PATH 解析 openEMS 可执行文件。"""
    env_bin = os.environ.get("RFAUTO_OPENEMS_BIN", "").strip()
    if env_bin:
        bin_dir = Path(env_bin)
        exe_name = "openEMS.exe" if os.name == "nt" else "openEMS"
        candidate = bin_dir / exe_name
        if not candidate.exists():
            alt = bin_dir / ("openEMS" if os.name == "nt" else "openEMS.exe")
            if alt.exists():
                candidate = alt
        os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
        return str(candidate)

    for name in ("openEMS.exe", "openEMS") if os.name == "nt" else ("openEMS", "openEMS.exe"):
        found = shutil.which(name)
        if found:
            return found

    raise RuntimeError(
        "未找到 openEMS 可执行文件：请设置环境变量 RFAUTO_OPENEMS_BIN（与 configs/solvers.yaml 一致），"
        "或将 openEMS 所在目录加入 PATH。"
    )


def default_wilkinson_params() -> dict:
    """返回现行合法的 Wilkinson 模板名义参数（单一事实源：TEMPLATE_NOMINAL['wilkinson']）。"""
    return dict(TEMPLATE_NOMINAL["wilkinson"])


def build_config(working_dir: str, exe_path: str | None = None) -> EMSolverConfig:
    return EMSolverConfig(
        solver_type="openems",
        exe_path=exe_path if exe_path is not None else resolve_openems_exe(),
        working_dir=working_dir,
        freq_range_ghz=(2.0, 3.0),
        mesh_resolution_mm=1.0,
    )


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    working_dir = args[0] if args else "runs/openems_wilk_smoke"
    cfg = build_config(working_dir=working_dir)
    solver = OpenEMSSolver(cfg)
    assert solver.connect(), "connect failed"
    assert solver.build_geometry({
        "template": "wilkinson",
        "params": default_wilkinson_params(),
    }), "build_geometry failed"
    print(open(os.path.join(cfg.working_dir, "simulation.py"), encoding="utf-8").read().splitlines()[0])
    result = solver.solve()
    print("success:", result.success)
    print("message:", result.message)
    if result.success:
        import numpy as np
        f, s = result.freq_ghz, result.s_params
        s11_db = 20 * np.log10(np.abs(s[:, 0, 0]) + 1e-12)
        print(f"n_freq={len(f)}, band S11 min={s11_db.min():.2f} dB @ {f[s11_db.argmin()]:.3f} GHz")
        print(f"S11 @2.5GHz = {s11_db[np.argmin(np.abs(f-2.5))]:.2f} dB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
