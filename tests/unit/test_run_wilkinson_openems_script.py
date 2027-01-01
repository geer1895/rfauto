"""回归测试：scripts/run_wilkinson_openems.py 路径可移植化与名义参数对齐 (#3)。"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from rfauto.adapters.openems_solver import OpenEMSSolver
from rfauto.adapters.openems_templates import TEMPLATE_NOMINAL

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "run_wilkinson_openems.py"


def _load_script_module():
    spec = importlib.util.spec_from_file_location("run_wilkinson_openems", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_script_has_no_hardcoded_machine_path():
    source = SCRIPT_PATH.read_text(encoding="utf-8")
    assert r"E:\openEMS" not in source


def test_resolve_openems_exe_uses_env_var(monkeypatch, tmp_path):
    mod = _load_script_module()
    fake_bin = tmp_path / "openems_bin"
    fake_bin.mkdir()
    monkeypatch.setenv("RFAUTO_OPENEMS_BIN", str(fake_bin))

    exe = mod.resolve_openems_exe()
    assert Path(exe).parent == fake_bin
    assert Path(exe).name in ("openEMS.exe", "openEMS")


def test_resolve_openems_exe_raises_actionable_error_when_unconfigured(monkeypatch):
    mod = _load_script_module()
    monkeypatch.delenv("RFAUTO_OPENEMS_BIN", raising=False)
    monkeypatch.setattr(mod.shutil, "which", lambda _name: None)

    with pytest.raises(RuntimeError, match="RFAUTO_OPENEMS_BIN"):
        mod.resolve_openems_exe()


def test_default_wilkinson_params_match_nominal_and_pass_build_geometry(tmp_path):
    mod = _load_script_module()
    params = mod.default_wilkinson_params()
    assert params == dict(TEMPLATE_NOMINAL["wilkinson"])

    fake_exe = tmp_path / "openEMS"
    fake_exe.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    fake_exe.chmod(0o755)
    cfg = mod.build_config(working_dir=str(tmp_path / "smoke"), exe_path=str(fake_exe))
    solver = OpenEMSSolver(cfg)
    assert solver.connect()
    assert solver.build_geometry({"template": "wilkinson", "params": params})
