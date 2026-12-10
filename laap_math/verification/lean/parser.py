from __future__ import annotations
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class LeanDiagnostic:
    severity:str
    message:str
    line:int|None=None
    column:int|None=None

def parse_diagnostics(stdout:str,stderr:str)->tuple[LeanDiagnostic,...]:
    text=stdout+"\n"+stderr
    out=[]
    for line in text.splitlines():
        m=re.search(r"(?:(?:[^:]+):)?(\d+):(\d+):\s*(error|warning):\s*(.*)",line)
        if m: out.append(LeanDiagnostic(m.group(4),m.group(5),int(m.group(1)),int(m.group(2))))
        elif "error:" in line: out.append(LeanDiagnostic("error",line.split("error:",1)[1].strip()))
    return tuple(out)
