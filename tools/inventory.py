"""Local extension counts only. Never open study files or print their names."""
from collections import Counter
import os
from pathlib import Path
import stat
import sys

REPO = Path(__file__).resolve().parents[1]
KNOWN = frozenset(
    "cnt eeg edf bdf vhdr vmrk set fdt fif mff raw cdt dpa dap rs3 cef ceo avg "
    "evt trg ev2 dat mat bin erp edat edat2 edat3 es es2 es3 ebs2 ebs3 log "
    "csv tsv txt sav xls xlsx zip rar 7z gz tar".split()
)


def root_allowed(root, repo=REPO):
    """Use resolved paths to check that the study and the checkout are separate."""
    return (
        root.is_absolute() and root.parent != root and root != Path.home().resolve()
        and root != repo and root not in repo.parents and repo not in root.parents
        and root.is_dir()
    )


def count_files(root):
    totals = Counter()
    skipped = errors = 0
    stack = [root]
    while stack:
        folder = stack.pop()
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    try:
                        info = entry.stat(follow_symlinks=False)
                        is_link = stat.S_ISLNK(info.st_mode) or (
                            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                        )
                        if is_link:
                            skipped += 1
                        elif stat.S_ISDIR(info.st_mode):
                            stack.append(entry.path)
                        elif stat.S_ISREG(info.st_mode):
                            suffix = Path(entry.name).suffix.lower().lstrip(".")
                            totals[suffix if suffix in KNOWN else "other"] += 1
                        else:
                            skipped += 1
                    except OSError:
                        errors += 1
        except OSError:
            errors += 1
    return totals, skipped, errors


def main():
    try:
        raw = os.environ.get("ERP_DATA_ROOT", "").strip()
        if not raw or not Path(raw).is_absolute():
            raise ValueError
        root = Path(raw).resolve(strict=True)
        if not root_allowed(root):
            raise ValueError
        totals, skipped, errors = count_files(root)
    except (ValueError, OSError, RuntimeError):
        print("请在本地设置 ERP_DATA_ROOT，指向仓库外独立且可读的研究目录。", file=sys.stderr)
        return 2
    print("仅供本地核查 · 扩展名与文件数。未检查文件内容。")
    for name in sorted(totals):
        print(f"{name}\t{totals[name]}")
    print(f"文件合计 {sum(totals.values())}  跳过链接或特殊项 {skipped}  访问错误 {errors}")
    if errors:
        print("盘点不完整，请在本地核实访问范围。", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
