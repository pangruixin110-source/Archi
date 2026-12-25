"""Check the skill inventory without executing skill code."""
from pathlib import Path

root = Path(__file__).resolve().parent


source = root / "skills"
inventory = (root / "skills.txt").read_text(encoding="utf-8").splitlines()
found = sorted(p.relative_to(root).as_posix() for p in source.rglob("SKILL.md"))
if not found or inventory != found:
    raise ValueError("Check skills.txt and skill paths: " + str(set(found) ^ set(inventory)))
if len({Path(item).parent.name for item in found}) != len(found):
    raise ValueError("Duplicate skill directory name")
for item in found:
    if not (root / item).read_text(encoding="utf-8").strip():
        raise ValueError(item)
for script in source.rglob("*.py"):
    compile(script.read_bytes(), str(script), "exec")
print("Verified", len(found), "skill entries and Python syntax.")
