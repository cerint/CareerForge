#!/usr/bin/env python3
"""
CareerForge: Environment Setup & Bootstrapper Script
Checks for system dependencies (typst, python3), creates virtualenv .venv in the
repo root, and installs the pinned packages listed in requirements.txt.
Exits non-zero if any required step fails; optional problems are listed as warnings.
"""

import sys
import os
import shutil
import subprocess

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_cmd(cmd):
    """Run an argument list (no shell). Returns True on success, False on failure."""
    print(f"--> Running: {' '.join(str(c) for c in cmd)}")
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
    except OSError as e:
        print(f"Error executing command: {e}")
        return False
    if res.returncode != 0:
        print(f"Error: command exited with code {res.returncode}\n{res.stderr}")
        return False
    return True


def main():
    print("==========================================================")
    print("   CareerForge: Open-Source Environment Setup")
    print("==========================================================")

    failures = []
    warnings = []

    # 1. Check Python Version
    py_ver = sys.version_info
    print(f"[*] Python version: {py_ver.major}.{py_ver.minor}.{py_ver.micro}")
    if py_ver.major < 3 or (py_ver.major == 3 and py_ver.minor < 10):
        print("[!] Error: Python 3.10+ is required (the pinned packages need it).")
        sys.exit(1)

    # 2. Check Typst
    typst_path = shutil.which("typst")
    if typst_path:
        print(f"[*] Typst CLI found at: {typst_path}")
    else:
        print("[!] Typst CLI not found. Attempting installation...")
        if shutil.which("brew"):
            if not run_cmd(["brew", "install", "typst"]):
                warnings.append("Typst installation via Homebrew failed; install manually: https://github.com/typst/typst#installation")
            elif not shutil.which("typst"):
                warnings.append("Typst was installed via Homebrew but is not on PATH.")
        else:
            print("[!] Homebrew not found. Please install Typst manually: https://github.com/typst/typst#installation")
            warnings.append("Typst CLI not found and Homebrew is unavailable; install manually: https://github.com/typst/typst#installation")

    # 3. Create .venv in repo root if not exists
    venv_dir = os.path.join(REPO_ROOT, ".venv")
    if os.name == "nt":
        pip_bin = os.path.join(venv_dir, "Scripts", "pip.exe")
    else:
        pip_bin = os.path.join(venv_dir, "bin", "pip")

    if not os.path.exists(venv_dir):
        print(f"[*] Creating virtual environment ({venv_dir})...")
        if not run_cmd([sys.executable, "-m", "venv", venv_dir]):
            failures.append("Virtual environment creation failed.")

    # 4. Install Dependencies
    req_file = os.path.join(REPO_ROOT, "requirements.txt")
    if failures:
        pass  # no venv, nothing to install into
    elif not os.path.exists(pip_bin):
        failures.append(f"pip not found at {pip_bin}.")
    elif not os.path.exists(req_file):
        failures.append(f"requirements.txt not found at {req_file}.")
    else:
        print("[*] Upgrading pip and installing dependencies...")
        if not run_cmd([pip_bin, "install", "--upgrade", "pip"]):
            warnings.append("pip upgrade failed; continuing with the existing pip.")
        if not run_cmd([pip_bin, "install", "-r", req_file]):
            failures.append("Installing dependencies from requirements.txt failed.")

    # 5. Summary
    print("\n==========================================================")
    if failures:
        print("[X] CareerForge environment setup FAILED:")
        for f in failures:
            print(f"    - {f}")
    else:
        print("[✓] CareerForge environment setup completed successfully!")
    if warnings:
        print("[!] Warnings:")
        for w in warnings:
            print(f"    - {w}")
    print("==========================================================")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
