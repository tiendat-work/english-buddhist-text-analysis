from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from lxml import etree

TEI_NS = "http://www.tei-c.org/ns/1.0"
_NS = {"tei": TEI_NS}

_DROP_SUBTREE = {"note", "rdg", "teiHeader", "back", "figure", "milestone", "byline"}
_MARKER_TAGS = {"lb", "pb", "cb", "pc"}

GAIJI_PLACEHOLDER = "�"


@dataclass
class ParsedText:
    source_path: Path
    t_number: str | None
    title: str | None
    translator: str | None
    dynasty: str | None
    text: str
    n_lines: int = 0
    n_gaiji: int = 0
    variant_readings_dropped: int = 0

    def label(self) -> str:
        parts = [p for p in (self.t_number, self.translator) if p]
        raw = "_".join(parts) if parts else self.source_path.stem
        return "".join(c if (c.isalnum() or c in "_-") else "-" for c in raw)


def _local(tag) -> str:
    if not isinstance(tag, str):
        return ""
    return tag.split("}", 1)[-1]


class CbetaXmlParser:
    def __init__(self, keep_line_markers: bool = False):
        self.keep_line_markers = keep_line_markers

    def parse_file(self, path: str | Path) -> ParsedText:
        path = Path(path)
        parser = etree.XMLParser(recover=True, resolve_entities=False, no_network=True)
        tree = etree.parse(str(path), parser)
        root = tree.getroot()
        return self._parse_root(root, path)

    def parse_string(self, xml: str, source_path: str | Path = "<string>") -> ParsedText:
        parser = etree.XMLParser(recover=True, resolve_entities=False, no_network=True)
        root = etree.fromstring(xml.encode("utf-8"), parser)
        return self._parse_root(root, Path(source_path))


    def _parse_root(self, root, path: Path) -> ParsedText:
        meta = self._extract_metadata(root, path)
        body = self._find_body(root)
        counters = {"lines": 0, "gaiji": 0, "variants": 0}
        text = "" if body is None else self._collect_text(body, counters).strip()
        return ParsedText(
            source_path=path,
            t_number=meta["t_number"],
            title=meta["title"],
            translator=meta["translator"],
            dynasty=meta["dynasty"],
            text=text,
            n_lines=(text.count("\n") + 1) if text else 0,
            n_gaiji=counters["gaiji"],
            variant_readings_dropped=counters["variants"],
        )

    def _find_body(self, root):
        for xp in (".//tei:text/tei:body", ".//tei:body", ".//body"):
            found = root.xpath(xp, namespaces=_NS) if xp.startswith(".//tei") else root.xpath(xp)
            if found:
                return found[0]
        return root

    def _collect_text(self, node, counters: dict) -> str:
        tag = _local(node.tag)
        if tag in _DROP_SUBTREE:
            if tag == "rdg":
                counters["variants"] += 1
            return node.tail or ""

        if tag == "g":
            counters["gaiji"] += 1
            return GAIJI_PLACEHOLDER + (node.tail or "")

        out: list[str] = []
        if tag in _MARKER_TAGS:
            if self.keep_line_markers and tag in ("lb", "pb"):
                out.append("\n")
                counters["lines"] += 1
        else:
            if node.text:
                out.append(node.text)

        for child in node:
            if not isinstance(child.tag, str):
                if child.tail:
                    out.append(child.tail)
                continue
            out.append(self._collect_text(child, counters))

        if node.tail:
            out.append(node.tail)
        return "".join(out)

    def _extract_metadata(self, root, path: Path) -> dict:
        def first(xpaths: list[str]) -> str | None:
            for xp in xpaths:
                res = root.xpath(xp, namespaces=_NS)
                for r in res:
                    val = (r if isinstance(r, str) else r.text) or ""
                    val = val.strip()
                    if val:
                        return val
            return None

        title = first([
            ".//tei:titleStmt/tei:title[@level='m'][@xml:lang]/text()",
            ".//tei:titleStmt/tei:title[@level='m']/text()",
            ".//tei:titleStmt/tei:title/text()",
        ])
        raw_author = first([
            ".//tei:byline//tei:persName[@role='translator']/text()",
            ".//tei:titleStmt//tei:author[@role='translator']/text()",
            ".//tei:titleStmt/tei:author/text()",
            ".//tei:byline//tei:persName/text()",
        ])
        dynasty, translator = _parse_author(raw_author)
        t_number = first([".//tei:idno[@type='T']/text()", ".//tei:idno/text()"])
        t_number = _normalise_t_number(t_number) or _t_number_from_name(path.name)
        return {"title": title, "translator": translator, "dynasty": dynasty, "t_number": t_number}


_ROLE_SUFFIXES = "譯撰述著造集"


def _parse_author(raw: str | None) -> tuple[str | None, str | None]:
    if not raw:
        return None, None
    raw = raw.strip()
    if any(marker in raw for marker in ("失譯", "闕譯", "不載譯", "未詳", "佚名")):
        return None, "失譯"
    dynasty: str | None = None
    name = raw
    if " " in raw or "　" in raw:
        parts = raw.replace("　", " ").split(None, 1)
        if len(parts) == 2:
            dynasty, name = parts[0], parts[1]
    stripped = name.rstrip(_ROLE_SUFFIXES)
    name = stripped or name
    return dynasty or None, name or None


def _normalise_t_number(raw: str | None) -> str | None:
    if not raw:
        return None
    import re
    m = re.search(r"[Tt]?\s*0*(\d{1,4})", raw)
    return f"T{int(m.group(1)):04d}" if m else None


def _t_number_from_name(name: str) -> str | None:
    import re
    m = re.search(r"[Tt]\d{0,2}[nN]?(\d{4})", name)
    return f"T{m.group(1)}" if m else None
