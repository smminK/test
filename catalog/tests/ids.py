"""기능 · 테스트 ID 검사의 공통 로직. DB를 쓰지 않고 매핑(notes/FEATURE_MAP.md)과 테스트 파일만 읽는다.

ID 규칙은 CLAUDE.md 「ID 규칙」. 문제마다 test_N_ids.py가 IdChecks를 받아 자기 문제의 몫만 검사한다.
문제 1의 테스트 주석에는 ID가 없어서, 문제 1 파일은 매핑에 적힌 테스트 이름이 있는지만 본다.
"""

import ast
import re
from collections import Counter
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP = "notes/FEATURE_MAP.md"
NAME_ONLY_PREFIX = "test_1_"

DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
FEATURE_ID = re.compile(rf"F-({DOMAINS})-(\d{{3}})")
TEST_ID = re.compile(rf"T-({DOMAINS})-(\d{{3}})-(FUNC|REG|INT|PERF)-\d{{3}}")
COMMENT_ID = re.compile(r"(?<![\w-])[FT]-[A-Z]{3,}-[\w-]+")
ENTRY = re.compile(r"(T-[\w-]+)\s*→\s*`?([\w./]+\.py):(test_\w+)`?")


def read_map():
    """[(기능 ID, [(테스트 ID, 파일, 테스트 이름)], [꼴이 틀린 항목])]"""
    rows = []
    for line in (APP / MAP).read_text(encoding="utf-8").splitlines():
        if not line.startswith("| F-"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        entries, bad = [], []
        for part in (cells[3] if len(cells) == 5 else line).split("<br>"):
            match = ENTRY.fullmatch(part.strip())
            if match:
                entries.append(match.groups())
            elif part.strip():
                bad.append(part.strip())
        rows.append((cells[0], entries, bad))
    return rows


def read_tests():
    """{(파일, 테스트 이름): [바로 위 주석에 적힌 ID]} — 두 앱의 tests/test_*.py."""
    found = {}
    for app in ("catalog", "reservations"):
        for file in sorted((APP / app / "tests").glob("test_*.py")):
            source = file.read_text(encoding="utf-8")
            lines = source.splitlines()
            for node in ast.walk(ast.parse(source)):
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) or not node.name.startswith("test_"):
                    continue
                above = min([node.lineno] + [d.lineno for d in node.decorator_list]) - 2
                comment = []
                while above >= 0 and lines[above].strip().startswith("#"):
                    comment.insert(0, lines[above])
                    above -= 1
                found[(f"{app}/tests/{file.name}", node.name)] = COMMENT_ID.findall(" ".join(comment))
    return found


def duplicates(values):
    return [value for value, count in Counter(values).items() if count > 1]


class IdChecks:
    """TestCase와 함께 상속한다. problem = 문제 번호, owns(도메인) = 매핑에서 이 문제의 행인가."""

    problem = None

    def owns(self, domain):
        raise NotImplementedError

    def own_rows(self):
        return [row for row in read_map() if self.owns((row[0].split("-") + [""])[1])]

    def own_tests(self):
        prefix = f"test_{self.problem}_"
        return {key: ids for key, ids in read_tests().items() if key[0].rsplit("/", 1)[1].startswith(prefix)}

    def report(self, problems):
        if problems:
            self.fail(f"ID 문제 {len(problems)}건: " + " / ".join(problems))

    # ID의 형식이 규칙과 맞고, 테스트 ID의 도메인 · 번호가 기능 ID와 같다
    def test_ids_format(self):
        problems = []

        def check(where, feature_ids, test_ids):
            for fid in feature_ids:
                if not FEATURE_ID.fullmatch(fid):
                    problems.append(f"{where}: 기능 ID 형식이 틀림 {fid}")
            for tid in test_ids:
                match = TEST_ID.fullmatch(tid)
                if not match:
                    problems.append(f"{where}: 테스트 ID 형식이 틀림 {tid}")
                elif f"F-{match[1]}-{match[2]}" not in feature_ids:
                    problems.append(f"{where}: {tid}의 도메인 · 번호가 기능 ID({', '.join(feature_ids) or '없음'})와 다름")

        for fid, entries, bad in self.own_rows():
            check(f"{MAP} {fid}", [fid], [tid for tid, _, _ in entries])
            problems += [f"{MAP} {fid}: 테스트 칸의 꼴이 틀림 「{part}」" for part in bad]
        for (file, name), ids in self.own_tests().items():
            check(f"{file} {name}", [i for i in ids if i.startswith("F-")], [i for i in ids if i.startswith("T-")])
        self.report(problems)

    # 기능 ID · 테스트 ID가 겹치지 않는다
    def test_ids_unique(self):
        rows = self.own_rows()
        problems = [f"{MAP}: 기능 ID 중복 {fid}" for fid in duplicates(fid for fid, _, _ in rows)]
        problems += [f"{MAP}: 테스트 ID 중복 {tid}" for tid in duplicates(t for _, entries, _ in rows for t, _, _ in entries)]
        in_comments = [i for ids in self.own_tests().values() for i in ids if i.startswith("T-")]
        problems += [f"test_{self.problem}_*.py 주석: 테스트 ID 중복 {tid}" for tid in duplicates(in_comments)]
        self.report(problems)

    # 매핑과 테스트가 서로 어긋나지 않는다(양방향)
    def test_ids_match_map(self):
        tests, problems = read_tests(), []

        # 매핑 → 테스트
        for fid, entries, _ in self.own_rows():
            for tid, file, name in entries:
                if (file, name) not in tests:
                    problems.append(f"{MAP} {tid}: 테스트가 없음 {file}:{name}")
                elif not file.rsplit("/", 1)[-1].startswith(NAME_ONLY_PREFIX):
                    missing = [i for i in (fid, tid) if i not in tests[(file, name)]]
                    if missing:
                        problems.append(f"{file} {name}: 주석에 매핑의 ID가 없음 {', '.join(missing)}")

        # 테스트 → 매핑
        mapped = {fid: entries for fid, entries, _ in read_map()}
        for (file, name), ids in self.own_tests().items():
            where = f"{file} {name}"
            feature_ids = [i for i in ids if i.startswith("F-")]
            test_ids = [i for i in ids if i.startswith("T-")]
            if not feature_ids or not test_ids:
                problems.append(f"{where}: 바로 위 주석에 기능 ID · 테스트 ID가 빠짐")
            for fid in feature_ids:
                if fid not in mapped:
                    problems.append(f"{where}: 매핑에 없는 기능 ID {fid}")
            for tid in test_ids:
                match = TEST_ID.fullmatch(tid)
                entries = mapped.get(f"F-{match[1]}-{match[2]}") if match else None
                if entries and (tid, file, name) not in entries:
                    problems.append(f"{where}: 매핑에 이 테스트로 적혀 있지 않음 {tid}")
        self.report(problems)
