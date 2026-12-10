from __future__ import annotations
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
import re
from .federation import FormalSource
from .models import ProofStatus

_DECL_RE = re.compile(r"^\s*(?P<kind>theorem|lemma|def|example|structure|class|inductive)\s+(?P<name>[A-Za-z_][A-Za-z0-9_'.]*)")

@dataclass(frozen=True)
class DeclarationRecord:
    declaration_id: str
    name: str
    kind: str
    statement: str
    source_id: str
    source_revision: str
    file_path: str
    start_line: int
    end_line: int
    content_hash: str
    proof_status: ProofStatus = ProofStatus.UNFORMALIZED
    dependencies: tuple[str, ...] = ()

@dataclass
class LeanSourceScanner:
    """Conservative indexer, not a semantic Lean parser."""
    def scan_file(self, path: Path, source: FormalSource) -> list[DeclarationRecord]:
        lines = path.read_text(encoding="utf-8").splitlines()
        out, current = [], None
        for n, line in enumerate(lines, 1):
            m = _DECL_RE.match(line)
            if m:
                if current is not None:
                    out.append(self._record(path, lines, current[0], n - 1, source))
                current = (n, m)
        if current is not None:
            out.append(self._record(path, lines, current[0], len(lines), source))
        return out

    def scan_tree(self, root: Path, source: FormalSource) -> list[DeclarationRecord]:
        out = []
        for path in sorted(root.rglob("*.lean")):
            out.extend(self.scan_file(path, source))
        return out

    def _record(self, path, lines, start, end, source):
        chunk = "\n".join(lines[start - 1:end]).strip()
        m = _DECL_RE.match(lines[start - 1])
        assert m is not None
        name, kind = m.group("name"), m.group("kind")
        digest = sha256(chunk.encode()).hexdigest()
        identity = f"{source.source_id}:{source.revision}:{path}:{start}:{name}:{digest}"
        return DeclarationRecord(
            declaration_id=sha256(identity.encode()).hexdigest(),
            name=name, kind=kind, statement=chunk,
            source_id=source.source_id, source_revision=source.revision,
            file_path=str(path), start_line=start, end_line=end,
            content_hash=digest,
        )

@dataclass
class FormalCorpusIndex:
    records: dict[str, DeclarationRecord] = field(default_factory=dict)
    def upsert(self, record: DeclarationRecord) -> None:
        self.records[record.declaration_id] = record
    def get(self, declaration_id: str):
        return self.records.get(declaration_id)
    def search_text(self, query: str):
        q = query.casefold()
        return [r for r in self.records.values() if q in r.name.casefold() or q in r.statement.casefold()]
