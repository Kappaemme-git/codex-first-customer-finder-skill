"""Reproduce the two offline shortlists in a fresh directory without installing anything."""

import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    outputs = ROOT / "outputs"
    outputs.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="demo-", dir=outputs))
    generator = ROOT / "first-customer-finder" / "scripts" / "generate_report.py"
    for name, options in [
        ("all", []),
        ("recent", ["--within-days", "30", "--require-route", "--compare", folder / "all" / "shortlist.json"]),
    ]:
        run = folder / name
        subprocess.run([sys.executable, generator, ROOT / "examples" / "demo.json", run / "report.md",
                        "--html", run / "report.html", "--csv", run / "prospects.csv",
                        "--snapshot", run / "shortlist.json", "--state", folder / "state.json",
                        *options], check=True)
    print("Fictional demo. Open the interactive report and compare the filtered selection.")
    for name in ("all", "recent"):
        print((folder / name / "report.html").as_uri())


if __name__ == "__main__":
    main()
