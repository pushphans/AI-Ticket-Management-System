from math import ceil


def paginate(items: list, total: int, page: int, page_size: int) -> dict:
    """Standard pagination envelope (docs/04 §1)."""
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": ceil(total / page_size) if page_size else 0,
    }
