"""Illustrative two-buffer schedule, independent of hardware and drawing."""

def stages(count):
    """Two-buffer schedule (load, execute), including fill and drain."""
    if count<1: raise ValueError("empty pipeline")
    for t in range(count+1):
        yield (t if t<count else None, t-1 if t else None)
