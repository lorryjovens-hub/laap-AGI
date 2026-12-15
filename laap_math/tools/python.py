from __future__ import annotations
import ast
import operator as op
from .base import ToolContext, ToolResult

_BIN={ast.Add:op.add,ast.Sub:op.sub,ast.Mult:op.mul,ast.Div:op.truediv,ast.Pow:op.pow,ast.Mod:op.mod}
_UN={ast.UAdd:op.pos,ast.USub:op.neg}

def _eval(node):
    if isinstance(node,ast.Constant) and isinstance(node.value,(int,float)): return node.value
    if isinstance(node,ast.BinOp) and type(node.op) in _BIN: return _BIN[type(node.op)](_eval(node.left),_eval(node.right))
    if isinstance(node,ast.UnaryOp) and type(node.op) in _UN: return _UN[type(node.op)](_eval(node.operand))
    raise ValueError("expression contains unsupported syntax")

class ArithmeticTool:
    name="arithmetic"; permission="compute"
    async def execute(self,arguments,context:ToolContext)->ToolResult:
        expr=str(arguments.get("expression",""))
        if len(expr)>256: return ToolResult(self.name,False,error="expression too long")
        try: value=_eval(ast.parse(expr,mode="eval").body)
        except Exception as exc: return ToolResult(self.name,False,error=f"invalid arithmetic: {exc}")
        return ToolResult(self.name,True,value,metadata={"expression":expr})
