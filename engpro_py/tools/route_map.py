"""Lập bảng route của server.js và đánh dấu route nào đã có trong bản Python.

Chạy (trong engpro_py/): uv run python tools/route_map.py
Kết quả ghi vào docs/ROUTES.md. Chạy lại sau mỗi lần chuyển xong một nhóm route.
"""
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
METHODS = "get|post|put|delete|patch"


def norm(path: str) -> str:
    """/api/x/:id và /api/x/{id} cùng đổi thành /api/x/{} để so khớp."""
    return re.sub(r"\{[^}]+\}|:[A-Za-z_]+", "{}", path.rstrip("/") or "/")


def node_routes() -> list[tuple[str, str, int]]:
    lines = (ROOT / "server.js").read_text(encoding="utf-8").splitlines()
    text = "\n".join(lines)

    # Thân các hàm đăng ký route theo mẫu (đường dẫn dạng `${base}/...`) và các base được gọi
    templated: dict[str, tuple[int, int]] = {}
    for name in ("registerTestContentRoutes", "registerTakeRoutes"):
        start = next(i for i, l in enumerate(lines) if l.startswith(f"function {name}("))
        end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("}"))
        templated[name] = (start, end)
    bases = defaultdict(list)
    for m in re.finditer(r"^(registerTestContentRoutes|registerTakeRoutes)\('([^']+)',\s*'([^']+)'\)", text, re.M):
        bases[m.group(1)].append(m.group(2) if m.group(2).startswith("/") else m.group(3))

    out = []
    current_route = None
    for i, line in enumerate(lines):
        owner = next((n for n, (s, e) in templated.items() if s < i < e), None)
        if m := re.match(r"\s*app\.route\('([^']+)'\)", line):
            current_route = m.group(1)
            continue
        if current_route and (m := re.match(rf"\s+\.({METHODS})\(", line)):
            out.append((m.group(1).upper(), current_route, i + 1))
            continue
        if not line.startswith(" ") and not line.startswith("\t") and line.strip() and not line.lstrip().startswith("."):
            current_route = None
        for m in re.finditer(rf"app\.({METHODS})\(\s*(\[[^\]]*\]|'[^']*'|`[^`]*`)", line):
            method, arg = m.group(1).upper(), m.group(2)
            paths = re.findall(r"['`]([^'`]+)['`]", arg)
            for p in paths:
                if "${base}" in p and owner:
                    out.extend((method, p.replace("${base}", b), i + 1) for b in bases[owner])
                elif p.startswith("/"):
                    out.append((method, p, i + 1))
    return out


def python_routes() -> set[tuple[str, str]]:
    from list_routes import routes
    return {(m, norm(p)) for m, p in routes()}


def group_of(path: str) -> str:
    parts = path.strip("/").split("/")
    if parts[0] == "api" and len(parts) > 1:
        return parts[1]
    return "(trang & tệp)"


def main() -> None:
    routes = node_routes()
    done = python_routes()
    groups = defaultdict(list)
    for method, path, line in routes:
        groups[group_of(path)].append((method, path, line, (method, norm(path)) in done))

    total = len(routes)
    ported = sum(1 for g in groups.values() for r in g if r[3])
    md = [
        "# Bản đồ route: server.js → engpro_py",
        "",
        "Tệp này sinh tự động bằng `uv run python tools/route_map.py`, đừng sửa tay.",
        "",
        f"**Tiến độ: {ported}/{total} route đã có trong bản Python.**",
        "",
        "| Nhóm | Số route | Đã chuyển |",
        "|---|---:|---:|",
    ]
    for g in sorted(groups, key=lambda k: -len(groups[k])):
        rs = groups[g]
        md.append(f"| [`{g}`](#{g.replace('(', '').replace(')', '').replace(' & ', '--').replace(' ', '-')}) | {len(rs)} | {sum(r[3] for r in rs)} |")
    for g in sorted(groups, key=lambda k: -len(groups[k])):
        md += ["", f"## {g}", "", "| | Phương thức | Đường dẫn | Dòng trong server.js |", "|:-:|---|---|---:|"]
        for method, path, line, ok in sorted(groups[g], key=lambda r: (r[1], r[0])):
            md.append(f"| {'✅' if ok else '⬜'} | `{method}` | `{path}` | {line} |")
    (HERE / "docs" / "ROUTES.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{ported}/{total} route đã chuyển, {len(groups)} nhóm. Đã ghi docs/ROUTES.md")


if __name__ == "__main__":
    main()
