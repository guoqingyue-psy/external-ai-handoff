"""Check the public legacy-erp handoff. No automatic commit, push or data access."""
import argparse
import datetime
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "legacy-erp"
REPO = "guoqingyue-psy/external-ai-handoff"
URLS = {f"{prefix}{REPO}{suffix}" for prefix in
        ("https://github.com/", "git@github.com:", "ssh://git@github.com/")
        for suffix in ("", ".git")}
DOCS = {
    "README.md", "HANDOFF.md", "START_HERE.md", "LEARNING_GOALS.md",
    "AGENTS.md", "AI_WORKFLOW.md", "COPY_PROMPT.md", "docs/LOCAL_CHECK.md",
    ".gitignore", ".gitattributes",
}
RISK = re.compile(
    r"(?i)(?:(?<![a-z0-9_])[a-z]:[\\/]|/(?:home|Users|mnt|media|Volumes|private|workspace|data|srv)/"
    r"|\\\\[a-z0-9_.-]+\\|(?<![\w.+-])(?!git@github\.com[:/])[\w.+-]+@[\w.-]+\.[a-z]{2,}"
    r"|(?:gh[pousr]_|github_pat_|sk-)[\w-]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY"
    r"|\b(?:password|token|api_key|secret)\s*[:=]\s*['\"a-z0-9_]"
    r"|\b1[3-9]\d{9}\b|\b\d{17}[\dx]\b"
    r"|(?:被试|subject|subj|sub)[_ -]?\d{2,}(?!\d)"
    r"|[\w.-]+\.(?:cnt|edf|bdf|edat[23]?|set|vmrk|vhdr|fdt|cdt|sav|fif|eeg)\b)"
)


class Stop(Exception):
    pass


def git(*args):
    cmd = ["git", "-C", str(ROOT), *args]
    run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if run.returncode:
        raise Stop(f"Git 操作失败（{args[0]}）。在本地检查访问、分支和工作区，勿外发日志。")
    return run.stdout.decode("utf-8").rstrip("\n")


def validate_origin():
    if git("branch", "--show-current") != BRANCH:
        raise Stop("当前分支不匹配。请使用独立的 legacy-erp 工作副本。")
    for options in [(), ("--push",)]:
        urls = git("remote", "get-url", "--all", *options, "origin").splitlines()
        if len(urls) != 1 or urls[0] not in URLS:
            raise Stop("origin 地址不匹配。请在本地核实官方仓库，勿贴含凭据的网址。")


def remote_head():
    git("fetch", "--no-tags", "--no-recurse-submodules", "origin", "refs/heads/" + BRANCH)
    return git("rev-parse", "FETCH_HEAD")


def field(source, label):
    matches = re.findall(r"^\| *" + label + r" *\| *([^|\r\n]+?) *\| *$", source, re.M)
    if len(matches) != 1:
        raise Stop(f"交接表缺少或重复字段「{label}」。")
    return matches[0].strip()


def number(source):
    match = re.fullmatch(r"ERP-(\d{4,})", field(source, "交接号"))
    if not match:
        raise Stop("请使用 ERP-0001 形式的交接号。")
    return int(match[1])


def validate_note(old, new, head):
    if number(new) != number(old) + 1 or field(new, "基于提交") != head[:12]:
        raise Stop("交接号需在上一轮基础上加一，基于提交填开始工作时 HEAD 的前 12 位。")
    try:
        datetime.date.fromisoformat(field(new, "更新日期"))
    except ValueError:
        raise Stop("更新日期请使用 YYYY-MM-DD。") from None
    for label in ("阶段", "交给"):
        if not field(new, label):
            raise Stop("请补齐交接表。")
    for label in ("已确认", "本轮完成与核查", "仍待核实", "下一步", "交回内容"):
        section = re.search(r"^## " + label + r"\s*$\n(.*?)(?=^## |\Z)", new, re.M | re.S)
        if not section or not section[1].strip():
            raise Stop(f"请保留并填写「{label}」。")
    if new.partition("## 已确认")[2].strip() == old.partition("## 已确认")[2].strip():
        raise Stop("请写明本轮进展或阻塞，不能只改编号。")


def allowed(path):
    if path in DOCS:
        return True
    if not re.fullmatch(r"(?:(?:tools|src)/[a-z]|tests/test_[a-z])[a-z0-9_]*\.py", path):
        return False
    name = path.split("/")[-1]
    return not (name.startswith("local") or name.endswith("_local.py") or
                name == "config.py" or "secret" in name or "credential" in name)


def validate_staged(head):
    # Check the index, not a possibly different copy in the working tree.
    changed = git("diff", "--cached", "--name-only", "--no-renames", "-z", "HEAD").split("\0")
    paths = [p for p in changed if p]
    if "HANDOFF.md" not in paths:
        raise Stop("请将更新后的 HANDOFF.md 一并暂存。")
    if git("diff", "--name-only", "-z"):
        raise Stop("仍有未暂存的跟踪文件改动。请先在本地检查。")
    for path in paths:
        if not allowed(path) or not git("ls-files", "-s", "--", path).startswith(("100644 ", "100755 ")):
            raise Stop("存在不允许的路径、删除或链接。请只暂存经过审阅的普通文本文件。")
        if int(git("cat-file", "-s", ":" + path)) > 128 * 1024:
            raise Stop("暂存文件过大，请检查是否误放了输出。")
        data = git("show", ":" + path)
        if "\0" in data or RISK.search(data):
            raise Stop("暂存内容疑似有本地路径、标识、数据文件名或凭据。请在本地复查。")
    validate_note(git("show", "HEAD:HANDOFF.md"), git("show", ":HANDOFF.md"), head)
    git("diff", "--cached", "--check")
    print(f"已检查 {len(paths)} 个暂存文件。仍需人工审阅公开范围和提交说明。未提交、未推送。")


def run(mode):
    validate_origin()
    if mode != "check" and git("status", "--porcelain", "--untracked-files=normal"):
        raise Stop("工作区有改动，先在本地核对并保留。不会覆盖或自动收起。")
    head = git("rev-parse", "HEAD")
    remote = remote_head()
    if mode == "start" and head != remote:
        if git("merge-base", head, remote) != head:
            raise Stop("本地领先或两端已分叉，请先核对双方记录。")
        git("merge", "--ff-only", "--no-overwrite-ignore", remote)
        head = git("rev-parse", "HEAD")
    if head != remote:
        raise Stop("远端与本地版本不同。先核对远端交接，禁止强推。")
    if mode == "check":
        validate_staged(head)
        return
    note = git("show", "HEAD:HANDOFF.md")
    print(f"{BRANCH}  ERP-{number(note):04d}  {head[:12]}")
    print(f"https://github.com/{REPO}/commit/{head}")
    if mode == "start":
        print(note)
    else:
        print("本地与远端提交一致。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("start", "check", "verify"))
    try:
        run(parser.parse_args().mode)
    except (Stop, OSError, UnicodeError) as exc:
        print(str(exc) if isinstance(exc, Stop) else "请在本地检查 Git、权限或文本编码。", file=sys.stderr)
        sys.exit(1)
