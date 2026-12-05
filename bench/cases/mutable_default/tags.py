"""Tag normalisation helpers."""


def normalize_tags(raw_tags, seen=[]):
    """Return cleaned (stripped, lower-cased), de-duplicated tags in first-seen order.

    ``seen`` may be given to skip tags that are already attached elsewhere.
    Blank tags are dropped.
    """
    result = []
    for tag in raw_tags:
        cleaned = tag.strip().lower()
        if not cleaned or cleaned in seen:
            continue
        seen.append(cleaned)
        result.append(cleaned)
    return result
