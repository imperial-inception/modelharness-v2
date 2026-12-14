"""ModelHarness v2.1 — Zero-Dependency OMG ReqIF (`.reqif` / `.reqifz`) Loader (`MH-SYS-03`, `SA-3`).

Uses ONLY Python >= 3.12 standard library (`xml.etree.ElementTree`, `zipfile`, `html`, `re`).
Enforces strict pre-parse `<!DOCTYPE` / `<!ENTITY` rejection to prevent XML Billion Laughs
and external entity attacks (`SA-3`).
"""

from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from core.schemas import RequirementRow

_FORBIDDEN_XML_DECL_RE = re.compile(r"<!\s*(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"<[^>]+>")


class ReqIFSecurityError(ValueError):
    """Raised when a ReqIF XML payload contains forbidden DTD or ENTITY declarations."""


class ReqIFParseError(ValueError):
    """Raised when a ReqIF file is malformed or contains no parseable requirement objects."""


def _norm_attr_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.strip().lower())


def _local_tag(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[-1]
    return tag


def _strip_xhtml(element: ET.Element) -> str:
    """Extract human-readable text from a ReqIF XHTML `THE-VALUE` node or string attribute."""
    raw_attr = element.attrib.get("THE-VALUE")
    if raw_attr is not None:
        cleaned = _HTML_TAG_RE.sub(" ", html.unescape(raw_attr))
        return " ".join(cleaned.split())

    text_chunks: list[str] = []
    for chunk in element.itertext():
        if chunk and chunk.strip():
            text_chunks.append(chunk.strip())
    joined = " ".join(text_chunks)
    cleaned = _HTML_TAG_RE.sub(" ", html.unescape(joined))
    return " ".join(cleaned.split())


def assert_safe_reqif_xml(xml_text: str) -> None:
    """Reject any XML payload containing `<!DOCTYPE` or `<!ENTITY` before parsing (`SA-3`)."""
    if _FORBIDDEN_XML_DECL_RE.search(xml_text):
        raise ReqIFSecurityError(
            "Security policy violation: ReqIF XML containing <!DOCTYPE or <!ENTITY declarations is forbidden."
        )


def load_requirements_reqif_text(xml_text: str) -> list[RequirementRow]:
    """Parse an OMG ReqIF XML string into canonical `RequirementRow` records."""
    # Strip UTF-8 BOM if present
    cleaned_xml = xml_text.lstrip("\ufeff")
    assert_safe_reqif_xml(cleaned_xml)

    try:
        root = ET.fromstring(cleaned_xml)
    except ET.ParseError as exc:
        raise ReqIFParseError(f"Malformed ReqIF XML: {exc}") from exc

    # 1. Index ENUM-VALUE identifier -> human label (`LONG-NAME` or `OTHER-CONTENT`)
    enum_labels: dict[str, str] = {}
    for el in root.iter():
        if _local_tag(el.tag) == "ENUM-VALUE":
            ident = el.attrib.get("IDENTIFIER", "").strip()
            label = el.attrib.get("LONG-NAME", "").strip()
            if not label:
                for sub in el.iter():
                    if _local_tag(sub.tag) == "EMBEDDED-VALUE":
                        label = (
                            sub.attrib.get("OTHER-CONTENT", "").strip()
                            or sub.attrib.get("KEY", "").strip()
                        )
                        if label:
                            break
            if ident and label:
                enum_labels[ident] = label

    # 2. Index ATTRIBUTE-DEFINITION-* identifier -> normalized attribute name (`LONG-NAME`)
    attr_defs: dict[str, str] = {}
    for el in root.iter():
        ltag = _local_tag(el.tag)
        if ltag.startswith("ATTRIBUTE-DEFINITION-"):
            ident = el.attrib.get("IDENTIFIER", "").strip()
            lname = el.attrib.get("LONG-NAME", "").strip()
            if ident and lname:
                attr_defs[ident] = lname

    # 3. Extract parent-child links from SPEC-HIERARCHY trees and SPEC-RELATION elements
    spec_obj_parent_ref: dict[str, str] = {}

    def _walk_hierarchy(node: ET.Element, parent_spec_obj_ref: str | None) -> None:
        current_obj_ref: str | None = None
        for child in node:
            ctag = _local_tag(child.tag)
            if ctag == "OBJECT":
                for ref_el in child:
                    if _local_tag(ref_el.tag) == "SPEC-OBJECT-REF" and ref_el.text:
                        current_obj_ref = ref_el.text.strip()
                        break
        if current_obj_ref and parent_spec_obj_ref and current_obj_ref != parent_spec_obj_ref:
            spec_obj_parent_ref.setdefault(current_obj_ref, parent_spec_obj_ref)

        for child in node:
            ctag = _local_tag(child.tag)
            if ctag == "CHILDREN":
                for sub_h in child:
                    if _local_tag(sub_h.tag) == "SPEC-HIERARCHY":
                        _walk_hierarchy(sub_h, current_obj_ref or parent_spec_obj_ref)
            elif ctag == "SPEC-HIERARCHY":
                _walk_hierarchy(child, current_obj_ref or parent_spec_obj_ref)

    for el in root.iter():
        ltag = _local_tag(el.tag)
        if ltag == "SPECIFICATION":
            _walk_hierarchy(el, None)
        elif ltag == "SPEC-RELATION":
            src_ref = ""
            tgt_ref = ""
            for child in el:
                ctag = _local_tag(child.tag)
                if ctag == "SOURCE":
                    for r in child:
                        if r.text and r.text.strip():
                            src_ref = r.text.strip()
                elif ctag == "TARGET":
                    for r in child:
                        if r.text and r.text.strip():
                            tgt_ref = r.text.strip()
            # Standard ReqIF derivation/trace relation: SOURCE (child) -> TARGET (parent)
            if src_ref and tgt_ref and src_ref != tgt_ref:
                spec_obj_parent_ref.setdefault(src_ref, tgt_ref)

    # 4. Extract all SPEC-OBJECT records
    raw_objects: list[tuple[str, dict[str, str]]] = []
    obj_ref_to_req_id: dict[str, str] = {}

    for el in root.iter():
        if _local_tag(el.tag) != "SPEC-OBJECT":
            continue
        obj_ident = el.attrib.get("IDENTIFIER", "").strip()
        obj_long_name = el.attrib.get("LONG-NAME", "").strip()
        field_map: dict[str, str] = {}

        for child in el:
            if _local_tag(child.tag) != "VALUES":
                continue
            for val_el in child:
                vtag = _local_tag(val_el.tag)
                if not vtag.startswith("ATTRIBUTE-VALUE-"):
                    continue

                # Resolve definition reference
                def_ref = ""
                for sub in val_el:
                    if _local_tag(sub.tag) == "DEFINITION":
                        for ref_node in sub:
                            if ref_node.text and ref_node.text.strip():
                                def_ref = ref_node.text.strip()
                                break

                attr_name = _norm_attr_key(attr_defs.get(def_ref, def_ref))
                val_str = ""

                if vtag == "ATTRIBUTE-VALUE-ENUMERATION":
                    enum_vals: list[str] = []
                    for sub in val_el.iter():
                        if _local_tag(sub.tag) == "ENUM-VALUE-REF" and sub.text:
                            eref = sub.text.strip()
                            enum_vals.append(enum_labels.get(eref, eref))
                    val_str = ", ".join(enum_vals)
                elif vtag == "ATTRIBUTE-VALUE-XHTML":
                    for sub in val_el:
                        if _local_tag(sub.tag) == "THE-VALUE":
                            val_str = _strip_xhtml(sub)
                            break
                    if not val_str:
                        val_str = _strip_xhtml(val_el)
                else:
                    val_str = _strip_xhtml(val_el)

                if attr_name:
                    field_map[attr_name] = val_str

        def _pick(*keys: str, default: str = "") -> str:
            for k in keys:
                nk = _norm_attr_key(k)
                if nk in field_map and field_map[nk]:
                    return field_map[nk]
            return default

        req_id = _pick(
            "req_id",
            "reqid",
            "reqif.foreignid",
            "foreignid",
            "identifier",
            "id",
            "key",
            default=obj_long_name or obj_ident,
        )
        text = _pick(
            "text",
            "reqif.text",
            "statement",
            "requirement text",
            "requirement",
            "description",
            "reqif.name",
        )
        # Skip heading-only SpecObjects that carry a chapter title without requirement text
        if not text:
            continue

        if obj_ident and req_id:
            obj_ref_to_req_id[obj_ident] = req_id
        raw_objects.append((obj_ident, {**field_map, "__resolved_req_id": req_id, "__resolved_text": text}))

    rows: list[RequirementRow] = []
    for obj_ident, fmap in raw_objects:
        def _get(*keys: str) -> str:
            for k in keys:
                nk = _norm_attr_key(k)
                if nk in fmap and fmap[nk]:
                    return fmap[nk]
            return ""

        explicit_parent = _get("parent_req_id", "parent", "parentid", "parent_id", "derived_from", "traces_to")
        if not explicit_parent and obj_ident in spec_obj_parent_ref:
            parent_obj_ref = spec_obj_parent_ref[obj_ident]
            explicit_parent = obj_ref_to_req_id.get(parent_obj_ref, "")

        rows.append(
            RequirementRow(
                req_id=fmap["__resolved_req_id"],
                parent_req_id=explicit_parent or None,
                text=fmap["__resolved_text"],
                dal=_get("dal", "criticality", "assurance_level", "safety_level", "asil", "sil"),
                verification_method=_get(
                    "verification_method",
                    "verification",
                    "v&v method",
                    "vv_method",
                    "iadt",
                ),
                owner=_get("owner", "subsystem", "responsible", "team", "allocated_owner"),
                category=_get("category", "req_type", "requirement_type", "type"),
                spec_level=_get("spec_level", "level", "tier", "specification_level"),
                doc_section=_get("doc_section", "section", "chapter", "reqif.chaptername"),
                rationale_note=_get("rationale_note", "rationale", "justification", "notes"),
            )
        )

    return rows


def load_requirements_reqif(path: str | Path) -> list[RequirementRow]:
    """Load requirements from an OMG `.reqif` XML file or `.reqifz` ZIP bundle."""
    target = Path(path)
    if not target.is_file():
        raise FileNotFoundError(f"ReqIF file not found: {target}")

    if target.suffix.lower() == ".reqifz":
        rows: list[RequirementRow] = []
        with zipfile.ZipFile(target, "r") as zf:
            reqif_members = sorted(n for n in zf.namelist() if n.lower().endswith(".reqif"))
            if not reqif_members:
                raise ReqIFParseError(f"Archive {target.name} contains no .reqif XML entries.")
            for member in reqif_members:
                xml_bytes = zf.read(member)
                rows.extend(load_requirements_reqif_text(xml_bytes.decode("utf-8-sig")))
        return rows

    xml_text = target.read_text(encoding="utf-8-sig")
    return load_requirements_reqif_text(xml_text)
