"""Non-destructive metadata normalization aligned with DS-08 defaults."""

import re


def normalize_arxiv_id(value, version_policy="preserve"):
    if version_policy not in {"preserve", "strip_suffix"}:
        raise ValueError("Unsupported arXiv version policy")
    if not isinstance(value, str) or not value.strip():
        return None
    result = value.strip()
    if version_policy == "strip_suffix":
        result = re.sub(r"v[1-9][0-9]*$", "", result)
    return result or None


def clean_text(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Text field must be a string or null")
    return " ".join(value.split())


def category_list(value):
    if value is None:
        return []
    if not isinstance(value, str):
        raise ValueError("Categories must be a string or null")
    return list(dict.fromkeys(value.split()))


def extract_record(record, version_policy="preserve"):
    if not isinstance(record, dict):
        raise ValueError("Record must be an object")
    raw_id = record.get("id")
    paper_id = normalize_arxiv_id(raw_id, version_policy)
    if paper_id is None:
        raise ValueError("Missing or invalid identifier")
    fields = {}
    for name in ("title", "abstract", "authors", "categories", "doi", "update_date"):
        value = record.get(name)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"Invalid type for {name}")
        fields[name] = value
    return {
        "id": raw_id,
        "arxiv_id": paper_id,
        **fields,
        "title_clean": clean_text(fields["title"]),
        "abstract_clean": clean_text(fields["abstract"]),
        "categories_list": category_list(fields["categories"]),
    }
