"""Giao diện tiếng Anh.

Trang viết bằng tiếng Việt. Người dùng chọn English thì máy chủ dịch trang vừa dựng theo bản dịch gettext ở
`locale/en/LC_MESSAGES/messages.po`. Chữ do JavaScript thêm vào sau được `static/js/i18n.js` dịch bằng cùng bản dịch,
lấy từ `/i18n/en.js`; hai bên phải khớp chữ theo cùng một cách (xem tests/test_i18n.py).

- msgid có {0}, {1}... khớp chữ ghép số liệu ("{0} phút"); {*0} khớp chữ bất kỳ.
- Dòng ghép bằng " · " không có bản dịch chung thì dịch từng phần.
- msgctxt "block": câu bị thẻ <a>, <b>... chia thành nhiều đoạn, các đoạn nối bằng " | ".
- Không dịch: phần tử có translate="no", biểu tượng, <script>, <textarea>, <code>, <pre>.
"""
import hashlib
import re
from functools import lru_cache
from html import escape, unescape
from pathlib import Path

from babel.messages.pofile import read_po

from .http import dumps

LANGS = ("vi", "en")
COOKIE = "engpro_lang"
PO_FILE = Path(__file__).resolve().parent / "locale" / "en" / "LC_MESSAGES" / "messages.po"

_VI = re.compile("[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.IGNORECASE)
_PLACEHOLDER = re.compile(r"(\{\*?\d\})")
_SPACES = re.compile(r"\s+")
_TOKEN = re.compile(r"""<!--.*?-->|<![^>]*>|</?[a-zA-Z](?:"[^"]*"|'[^']*'|[^'">])*>|[^<]+|<""", re.DOTALL)
_TAG_NAME = re.compile(r"</?([a-zA-Z][\w:-]*)")
_ATTR = re.compile(r"""(\s)(placeholder|title|aria-label|alt)=("[^"]*"|'[^']*')""")
_RAW = {"script", "style", "textarea"}   # nội dung không phải HTML, đọc thẳng tới thẻ đóng
_SKIP = {"script", "style", "noscript", "textarea", "code", "pre", "svg", "iframe"}
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr", "path", "circle", "rect", "line"}


def norm(text: str) -> str:
    return _SPACES.sub(" ", text).strip()


def pick_lang(cookie: str | None, user: dict | None) -> str:
    """Lựa chọn trên trình duyệt này; chưa chọn thì theo tài khoản; còn lại là tiếng Việt."""
    if cookie in LANGS:
        return cookie
    return "en" if user and user.get("ui_language") == "en" else "vi"


class Translator:
    def __init__(self, po_file: Path = PO_FILE):
        with po_file.open("rb") as f:
            messages = [m for m in read_po(f, locale="en") if m.id and m.string and not m.fuzzy]
        self.entries = {m.id: m.string for m in messages if not m.context}
        self.blocks = {m.id: m.string.split(" | ") for m in messages if m.context == "block"}
        self.exact = {k: v for k, v in self.entries.items() if not _PLACEHOLDER.search(k)}
        patterns = []
        for key, en in self.entries.items():
            if key in self.exact:
                continue
            parts = _PLACEHOLDER.split(key)
            regex = "".join(re.escape(p) if i % 2 == 0 else "(.+?)" if p[1] == "*" else r"([0-9][0-9.,:/]*)" for i, p in enumerate(parts))
            order = [int(p.strip("{*}")) for p in parts[1::2]]
            patterns.append((sum(map(len, parts[::2])), re.compile(regex), order, en))
        self.patterns = sorted(patterns, key=lambda p: -p[0])   # mẫu nhiều chữ cố định hơn thì thử trước
        source = f"window.ENGPRO_I18N_EN={dumps({'text': self.entries, 'blocks': self.blocks})};\n"
        self.client_js = source
        self.client_version = hashlib.sha256(source.encode()).hexdigest()[:10]
        self.text = lru_cache(maxsize=4096)(self._text)

    def _text(self, text: str) -> str | None:
        """Bản dịch của một đoạn chữ, None nếu không có."""
        key = norm(text)
        if key in self.exact:
            return self.exact[key]
        if not _VI.search(key):
            return None
        for _, regex, order, en in self.patterns:
            m = regex.fullmatch(key)
            if m:
                def value(ref):
                    n = int(ref[1])
                    raw = m[order.index(n) + 1] if n in order else ""
                    done = self.text(raw)
                    return raw if done is None else done
                return re.sub(r"\{(\d)\}", value, en)
        if " · " in key:   # dòng ghép nhiều thông tin: dịch từng phần
            parts = key.split(" · ")
            done = [self.text(p) for p in parts]
            if any(d is not None for d in done):
                return " · ".join(p if d is None else d for p, d in zip(parts, done))
        return None

    def html(self, page: str) -> str:
        """Dịch một trang HTML: chữ giữa các thẻ và các thuộc tính placeholder, title, aria-label, alt."""
        tokens, root = _parse(page)
        self._element(root, tokens)
        return "".join(tokens)

    def _element(self, el: "_Element", tokens: list[str]) -> None:
        if el.skip and el.tag != "textarea" or el.no_translate:
            return
        if el.at is not None:
            tokens[el.at] = _ATTR.sub(self._attr, tokens[el.at])
        if el.tag == "textarea" or (el.mixed(tokens) and self._block(el, tokens)):
            return
        for child in el.children:
            if isinstance(child, _Element):
                self._element(child, tokens)
            else:
                en = self.text(unescape(tokens[child]))
                if en is not None:
                    _replace(tokens, child, en)

    def _attr(self, m: re.Match) -> str:
        en = self.text(unescape(m[3][1:-1]))
        return m[0] if en is None else f'{m[1]}{m[2]}="{escape(en)}"'

    def _block(self, el: "_Element", tokens: list[str]) -> bool:
        nodes = list(el.segments(tokens))
        parts = self.blocks.get(" | ".join(norm(unescape(tokens[n])) for n in nodes))
        if not parts or len(parts) != len(nodes):
            return False
        for node, part in zip(nodes, parts):
            _replace(tokens, node, part)
        return True


class _Element:
    """Một phần tử trên trang. `children` gồm phần tử con và vị trí (trong danh sách token) của các đoạn chữ."""

    def __init__(self, tag: str, at: int | None = None, source: str = ""):
        self.tag, self.at, self.children = tag, at, []
        classes = re.search(r"""\sclass=("[^"]*"|'[^']*')""", source)
        self.icon = bool(classes) and "material-symbols-outlined" in classes[1][1:-1].split()
        self.no_translate = bool(re.search(r"""\stranslate=["']?no\b""", source))
        self.skip = tag in _SKIP or self.icon or self.no_translate

    def mixed(self, tokens) -> bool:
        return (any(not isinstance(c, _Element) and tokens[c].strip() for c in self.children)
                and any(isinstance(c, _Element) and not c.icon for c in self.children))

    def segments(self, tokens):
        for c in self.children:
            if not isinstance(c, _Element):
                if tokens[c].strip():
                    yield c
            elif not c.skip:
                yield from c.segments(tokens)


def _parse(page: str) -> tuple[list[str], _Element]:
    tokens, root, pos = [], _Element(""), 0
    stack = [root]
    while pos < len(page):
        m = _TOKEN.match(page, pos)
        token, pos, at = m[0], m.end(), len(tokens)
        tokens.append(token)
        name = _TAG_NAME.match(token)
        if not name:
            if not token.startswith("<!"):
                stack[-1].children.append(at)
            continue
        tag = name[1].lower()
        if token[1] == "/":
            # Thẻ đóng: bỏ qua các thẻ con không có thẻ đóng riêng
            for depth in range(len(stack) - 1, 0, -1):
                if stack[depth].tag == tag:
                    del stack[depth:]
                    break
            continue
        el = _Element(tag, at, token)
        stack[-1].children.append(el)
        if tag in _RAW:
            end = re.compile(rf"</{tag}\s*>", re.IGNORECASE).search(page, pos)
            tokens.append(page[pos:end.end() if end else len(page)])
            pos = end.end() if end else len(page)
        elif tag not in _VOID and not token.endswith("/>"):
            stack.append(el)
    return tokens, root


def _replace(tokens: list[str], at: int, en: str) -> None:
    raw = tokens[at]
    tokens[at] = raw[:len(raw) - len(raw.lstrip())] + escape(en, quote=False) + raw[len(raw.rstrip()):]


@lru_cache(maxsize=1)
def _load(_mtime: int) -> Translator:
    return Translator()


def translator() -> Translator:
    """Bản dịch hiện tại; sửa file .po thì trang kế tiếp dùng ngay bản mới."""
    return _load(PO_FILE.stat().st_mtime_ns)
