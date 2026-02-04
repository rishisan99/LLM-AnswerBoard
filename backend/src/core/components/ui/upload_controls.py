import os, shutil
from pathlib import Path

ALLOWED = {".pdf", ".txt", ".docx"}

def save_uploads(files, data_dir: str) -> str:
    if not files:
        return "No files uploaded."
    os.makedirs(data_dir, exist_ok=True)

    saved, skipped = 0, 0
    for f in files:
        src = getattr(f, "name", None) or str(f)
        p = Path(src)
        if p.suffix.lower() not in ALLOWED:
            skipped += 1
            continue
        dst = Path(data_dir) / p.name
        shutil.copy2(src, dst)
        saved += 1

    msg = f"✅ Saved {saved} file(s) to `{data_dir}`."
    if skipped:
        msg += f" ⚠️ Skipped {skipped} unsupported file(s)."
    return msg
