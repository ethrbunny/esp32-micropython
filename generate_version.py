import subprocess
from pathlib import Path

version = subprocess.check_output(
    ["git", "rev-parse", "--short", "HEAD"],
    text=True
).strip()

Path("software_version.py").write_text(
    'SOFTWARE_VERSION = "{}"\n'.format(version)
)

print("Generated software version:", version)
