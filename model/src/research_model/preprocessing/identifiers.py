"""Derive identifiers without overwriting their source representations."""


def preprocess_identifiers(frame, trim=True, arxiv_version_policy="preserve"):
    if arxiv_version_policy not in {"preserve", "strip_suffix"}:
        raise ValueError("Unsupported arXiv version policy")
    result = frame.copy(deep=True)
    result["user_id_raw"] = result["user_id"].astype("string")
    users = result["user_id_raw"].str.strip() if trim else result["user_id_raw"]
    raw_papers = result["arxiv_id"].astype("string")
    papers = raw_papers.str.strip() if trim else raw_papers.copy()
    if arxiv_version_policy == "strip_suffix":
        papers = papers.str.replace(r"v[1-9][0-9]*$", "", regex=True)
    if users.isna().any() or users.str.strip().eq("").any():
        raise ValueError("Missing or empty user identifiers after transformation")
    if papers.isna().any() or papers.str.strip().eq("").any():
        raise ValueError("Missing or empty paper identifiers after transformation")
    result["user_id_normalized"] = users
    result["arxiv_id_normalized"] = papers
    user_collisions = (
        result.groupby("user_id_normalized", dropna=False).user_id_raw.nunique() > 1
    ).sum()
    paper_collisions = (
        result.assign(_raw_paper=raw_papers)
        .groupby("arxiv_id_normalized", dropna=False)
        ._raw_paper.nunique()
        .gt(1)
        .sum()
    )
    stats = {
        "user_ids_changed": int(users.ne(result.user_id_raw).sum()),
        "arxiv_ids_changed": int(papers.ne(raw_papers).sum()),
        "user_normalization_collisions": int(user_collisions),
        "arxiv_normalization_collisions": int(paper_collisions),
    }
    return result, stats
