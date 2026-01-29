#!/usr/bin/env python3
"""
Run all pipeline scripts sequentially and log output to console + markdown file.
"""

import subprocess
import sys
from datetime import datetime
from pathlib import Path

# Urutan script sesuai pipeline data (dari scrape → merge → filter)
SCRIPTS = [
    ("gamalytic_scraper.py", "1. Scrape data Gamalytic (output/)"),
    ("metacritic_scraper.py", "2. Enrich dengan Metacritic (output_with_metacritic/)"),
    ("merge_csv.py", "3. Merge chunk CSV (output_csv_merged/)"),
    ("filter_csv.py", "4. Filter population & sample (output_result/)"),
]

# Script opsional: test API dan index (fetch alternatif)
OPTIONAL_SCRIPTS = [
    ("test.py", "Test API Gamalytic (opsional)"),
    ("index.py", "Fetch Gamalytic ke JSON - alternatif (opsional)"),
]

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)


def run_script(script_path: str, description: str) -> tuple[str, str, int]:
    """Jalankan satu script, tangkap stdout/stderr, return (stdout, stderr, returncode)."""
    path = Path(script_path)
    if not path.exists():
        return f"File tidak ditemukan: {script_path}", "", 1

    proc = subprocess.Popen(
        [sys.executable, str(path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        cwd=Path(__file__).resolve().parent,
    )

    stdout_lines = []
    stderr_lines = []

    def read_stream(stream, lines, label):
        for line in iter(stream.readline, ""):
            lines.append(line)
            print(line, end="")
        stream.close()

    import threading
    t1 = threading.Thread(target=read_stream, args=(proc.stdout, stdout_lines, "stdout"))
    t2 = threading.Thread(target=read_stream, args=(proc.stderr, stderr_lines, "stderr"))
    t1.daemon = True
    t2.daemon = True
    t1.start()
    t2.start()
    proc.wait()
    t1.join(timeout=0.5)
    t2.join(timeout=0.5)

    stdout_str = "".join(stdout_lines)
    stderr_str = "".join(stderr_lines)
    return stdout_str, stderr_str, proc.returncode


def escape_md_block(text: str) -> str:
    """Hindari penutup code block di dalam output."""
    if not text.strip():
        return "(no output)"
    return text.strip()


def main():
    include_optional = "--all" in sys.argv or "-a" in sys.argv
    scripts_to_run = list(SCRIPTS)
    if include_optional:
        print("ℹ️  Mode: menyertakan script opsional (test.py, index.py)\n")
        scripts_to_run = list(OPTIONAL_SCRIPTS) + scripts_to_run

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    log_path = LOG_DIR / f"run_log_{timestamp}.md"

    with open(log_path, "w", encoding="utf-8") as log_file:
        log_file.write(f"# Run All Scripts — {timestamp}\n\n")
        log_file.write(f"Total script: {len(scripts_to_run)}\n\n---\n\n")

        for i, (script_name, description) in enumerate(scripts_to_run, 1):
            print("\n" + "=" * 70)
            print(f"[{i}/{len(scripts_to_run)}] {script_name}")
            print(description)
            print("=" * 70 + "\n")

            start = datetime.now()
            stdout, stderr, returncode = run_script(script_name, description)
            elapsed = (datetime.now() - start).total_seconds()

            status = "✅ OK" if returncode == 0 else f"❌ Exit code: {returncode}"
            log_file.write(f"## {i}. {script_name}\n\n")
            log_file.write(f"- **Deskripsi:** {description}\n")
            log_file.write(f"- **Status:** {status}\n")
            log_file.write(f"- **Waktu:** {elapsed:.1f}s\n")
            log_file.write(f"- **Selesai:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            log_file.write("### Stdout\n\n```\n")
            log_file.write(escape_md_block(stdout))
            log_file.write("\n```\n\n")
            if stderr.strip():
                log_file.write("### Stderr\n\n```\n")
                log_file.write(escape_md_block(stderr))
                log_file.write("\n```\n\n")
            log_file.write("---\n\n")

            if returncode != 0:
                print(f"\n❌ Script gagal: {script_name} (exit code {returncode})")
                choice = input("Lanjut ke script berikutnya? [y/N]: ").strip().lower()
                if choice != "y":
                    log_file.write("\n**Pipeline dihentikan oleh user.**\n")
                    break

        log_file.write(f"\n**Log selesai:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    print("\n" + "=" * 70)
    print(f"📄 Log disimpan ke: {log_path}")
    print("=" * 70)


if __name__ == "__main__":
    main()
