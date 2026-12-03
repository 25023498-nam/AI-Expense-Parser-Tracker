"""Prepare the local environment and launch Streamlit locally."""

import getpass
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import warnings

ROOT = Path(__file__).resolve().parent
KEY_NAME = "GEMINI_API_KEY"
VENV = ROOT / ".venv"


def run_in_project_environment():
    python = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file() or not (VENV / "pyvenv.cfg").is_file():
        print("Đang tạo môi trường Python...", flush=True)
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], cwd=ROOT, check=True)

    return subprocess.run([str(python), str(ROOT / "start.py")], cwd=ROOT).returncode


def install_requirements():
    requirements = ROOT / "requirements.txt"
    stamp = Path(sys.prefix) / ".requirements.sha256"
    checksum = hashlib.sha256(requirements.read_bytes()).hexdigest()
    if stamp.is_file() and stamp.read_text(encoding="ascii") == checksum:
        return

    print("Đang cài các thư viện cần thiết...", flush=True)
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(requirements)],
        cwd=ROOT,
        check=True,
    )
    stamp.write_text(checksum, encoding="ascii")


def get_api_key():
    from dotenv import dotenv_values, set_key

    env_file = ROOT / ".env"
    example_key = dotenv_values(ROOT / ".env.example").get(KEY_NAME)
    existing_keys = (os.environ.get(KEY_NAME), dotenv_values(env_file).get(KEY_NAME))
    for key in existing_keys:
        if key and key.strip() and key != example_key:
            return key

    print("Cần khóa Gemini API để đọc ảnh hóa đơn.")
    while True:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            key = getpass.getpass("Dán khóa Gemini API hoặc nhấn Enter để dùng chức năng nhập tay: ").strip()
        if not key:
            return ""
        if key != example_key:
            break
        print("Hãy nhập khóa Gemini API của bạn.")

    set_key(str(env_file), KEY_NAME, key)
    return key


def main():
    try:
        if Path(sys.prefix).resolve() != VENV.resolve():
            return run_in_project_environment()

        install_requirements()
        key = get_api_key()
        print("Đang mở ứng dụng trong trình duyệt...", flush=True)
        subprocess.run(
            [
                sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py"),
                "--server.address", "127.0.0.1", "--server.headless", "false",
            ],
            cwd=ROOT,
            env={**os.environ, KEY_NAME: key},
            check=True,
        )
    except KeyboardInterrupt:
        return 0
    except getpass.GetPassWarning:
        print("Hãy nhập khóa trong terminal tương tác hoặc cấu hình GEMINI_API_KEY trong .env.", file=sys.stderr)
        return 1
    except (EOFError, OSError, subprocess.CalledProcessError) as error:
        print(f"Không thể khởi động ứng dụng. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    # Redirected output on Windows may use a code page without Vietnamese characters.
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")
    raise SystemExit(main())
