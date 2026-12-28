"""점심 지도 파일을 검사한다. 사용: python3 check_places.py"""
import re
import subprocess
import sys
from pathlib import Path

PRICE = re.compile(r"\d{1,3}(,\d{3})*원")
LINK = re.compile(r'(?:href|src)="([^"]*)"')
SECRET = re.compile(
    r"ghp_\w{30,}|github_pat_\w{30,}|AKIA[0-9A-Z]{16}"
    r"|(?:KEY|TOKEN|SECRET|PASSWORD)\s*=\s*[\w-]{12,}"
)
errors = []


def report(path, number, message):
    errors.append(f"{path}:{number}: {message}")


def read_lines(path):
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    return enumerate(text.splitlines(), start=1)


def check_table(path):
    """표의 빈 칸과 가격 모양을 보고, 가게 수를 돌려준다."""
    header, count = None, 0
    for number, line in read_lines(path):
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        cells = [c.strip() for c in line.strip()[1:-1].split("|")]
        if header is None:
            header = cells
            continue
        count += 1
        if len(cells) != len(header):
            report(path, number, "칸 수가 제목 줄과 달라요")
        for name, cell in zip(header, cells):
            if not cell:
                report(path, number, f"'{name}' 칸이 비었어요")
            elif name == "가격" and not PRICE.fullmatch(cell):
                report(path, number, f"가격 모양이 달라요: {cell}")
    return count


def check_links(path):
    """저장소 안을 가리키는 링크의 파일이 있는지 본다."""
    for number, line in read_lines(path):
        for link in LINK.findall(line):
            if re.match(r"[a-z]+:|#|//", link):
                continue
            if not Path(link.split("#")[0]).exists():
                report(path, number, f"없는 파일을 가리켜요: {link}")


def check_secrets():
    """Git이 기록하는 파일에서 비밀값처럼 생긴 글자를 찾는다."""
    listed = subprocess.run(
        ["git", "ls-files", "-z"], capture_output=True, check=True
    ).stdout.decode("utf-8")
    for path in filter(None, listed.split("\0")):
        if not Path(path).exists():
            continue  # 방금 지운 파일
        for number, line in read_lines(path):
            if SECRET.search(line):
                report(path, number, "비밀값처럼 보여요")


count = check_table("places.md")
check_links("index.html")
check_secrets()
if count == 0:
    report("places.md", 1, "가게 표를 찾지 못했어요")
if errors:
    print("\n".join(errors))
    print(f"고칠 곳이 {len(errors)}개 있어요.")
    sys.exit(1)
print(f"문제없어요. 가게 {count}곳을 확인했어요.")
