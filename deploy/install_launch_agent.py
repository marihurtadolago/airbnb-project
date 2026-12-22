"""Install the provisional daily launchd schedule for the current macOS user."""

import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

LABEL = "org.madrid-airbnb.daily"
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    if sys.platform != "darwin":
        raise SystemExit("This scheduler requires macOS")

    python = PROJECT_ROOT / ".venv" / "bin" / "python"
    if not python.is_file():
        raise SystemExit("Create the project's .venv and install requirements first")

    agents = Path.home() / "Library" / "LaunchAgents"
    agents.mkdir(parents=True, exist_ok=True)
    plist = agents / f"{LABEL}.plist"
    logs = PROJECT_ROOT / "logs"
    logs.mkdir(exist_ok=True)
    # launchd does not inherit the interactive shell's Azure CLI search path.
    search_path = "/usr/bin:/bin:/usr/sbin:/sbin"
    azure_cli = shutil.which("az")
    if azure_cli:
        cli_dir = str(Path(azure_cli).absolute().parent)
        if cli_dir not in search_path.split(os.pathsep):
            search_path += os.pathsep + cli_dir
    config = {
        "Label": LABEL,
        "ProgramArguments": [str(python), "-m", "pipeline.run_daily"],
        "WorkingDirectory": str(PROJECT_ROOT),
        "EnvironmentVariables": {"PATH": search_path},
        "StartCalendarInterval": {"Hour": 7, "Minute": 0},
        "StandardOutPath": str(logs / "launchd.log"),
        "StandardErrorPath": str(logs / "launchd.log"),
    }

    domain = f"gui/{os.getuid()}"
    service = f"{domain}/{LABEL}"
    subprocess.run(["launchctl", "print", domain], check=True, stdout=subprocess.DEVNULL)
    if subprocess.run(["launchctl", "print", service], capture_output=True).returncode == 0:
        subprocess.run(["launchctl", "bootout", service], check=True)
    with plist.open("wb") as file:
        plistlib.dump(config, file)
    subprocess.run(["launchctl", "enable", service], check=True)
    subprocess.run(["launchctl", "bootstrap", domain, str(plist)], check=True)
    print(f"Installed {service} for 07:00 local time every day.")


if __name__ == "__main__":
    main()
