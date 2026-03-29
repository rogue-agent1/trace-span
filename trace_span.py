#!/usr/bin/env python3
"""trace_span - Distributed tracing with spans, context propagation, and timing."""
import sys, time, uuid

class Span:
    def __init__(self, name, trace_id=None, parent_id=None):
        self.name = name
        self.trace_id = trace_id or uuid.uuid4().hex[:16]
        self.span_id = uuid.uuid4().hex[:16]
        self.parent_id = parent_id
        self.start_time = None
        self.end_time = None
        self.tags = {}
        self.events = []
        self.status = "ok"
    def start(self): self.start_time = time.monotonic(); return self
    def end(self): self.end_time = time.monotonic(); return self
    def tag(self, **kw): self.tags.update(kw); return self
    def event(self, name, **kw): self.events.append({"name": name, "ts": time.monotonic(), **kw})
    def child(self, name): return Span(name, self.trace_id, self.span_id)
    @property
    def duration(self):
        if self.start_time and self.end_time: return self.end_time - self.start_time
        return 0
    def __enter__(self): return self.start()
    def __exit__(self, exc_type, *args):
        if exc_type: self.status = "error"; self.tag(error=str(exc_type.__name__))
        self.end()

class Tracer:
    def __init__(self): self.spans = []
    def start_span(self, name, parent=None):
        s = Span(name, parent.trace_id if parent else None, parent.span_id if parent else None)
        self.spans.append(s)
        return s

def test():
    t = Tracer()
    root = t.start_span("request")
    with root:
        root.tag(method="GET", path="/api")
        child = t.start_span("db_query", parent=root)
        with child:
            child.tag(query="SELECT *")
            time.sleep(0.01)
    assert root.duration >= 0.01
    assert child.trace_id == root.trace_id
    assert child.parent_id == root.span_id
    assert root.status == "ok"
    assert len(t.spans) == 2
    # Error span
    err_span = t.start_span("fail")
    try:
        with err_span: raise ValueError("boom")
    except ValueError: pass
    assert err_span.status == "error"
    print("trace_span: all tests passed")

if __name__ == "__main__":
    test() if "--test" in sys.argv else print("Usage: trace_span.py --test")
