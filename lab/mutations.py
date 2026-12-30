"""Small, explainable Python expression mutations for local GGUF retries."""

import ast
import copy
import re


def variants(node):
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        flip = {
            ast.Lt: ast.LtE,
            ast.LtE: ast.Lt,
            ast.Gt: ast.GtE,
            ast.GtE: ast.Gt,
            ast.Eq: ast.NotEq,
            ast.NotEq: ast.Eq,
        }
        if type(node.ops[0]) in flip:
            other = copy.copy(node)
            other.ops = [flip[type(node.ops[0])]()]
            yield "comparison boundary", other
    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        name = node.func.id
        if name in ("min", "max"):
            other = copy.copy(node)
            other.func = ast.Name(id="min" if name == "max" else "max", ctx=ast.Load())
            yield "minimum maximum", other
        elif name == "sorted" and not node.keywords:
            other = copy.copy(node)
            other.keywords = [ast.keyword(arg="reverse", value=ast.Constant(True))]
            yield "sort descending reverse order", other
        elif len(node.args)==2 and not node.keywords:
            other=copy.copy(node)
            other.args=list(reversed(node.args))
            yield "swap argument order",other
    elif isinstance(node, ast.BoolOp):
        other=copy.copy(node)
        other.op=ast.Or() if isinstance(node.op,ast.And) else ast.And()
        yield "boolean conjunction disjunction",other
    elif isinstance(node, ast.BinOp):
        if isinstance(node.op,ast.Mult):
            for side in ('left','right'):
                operand=getattr(node,side)
                if isinstance(operand,ast.Name):
                    other=copy.copy(node)
                    setattr(other,side,ast.BinOp(left=operand,op=ast.Sub(),right=ast.Constant(1)))
                    yield "one based indexing offset", other
        if isinstance(node.op,ast.Sub) and isinstance(node.right,ast.Name):
            amount=ast.BinOp(left=node.left,op=ast.Mult(),right=node.right)
            yield "percentage reduction", ast.BinOp(left=node.left,op=ast.Sub(),right=ast.BinOp(left=amount,op=ast.Div(),right=ast.Constant(100)))

        if isinstance(node.op, (ast.Add, ast.Sub, ast.Mult)):
            for op in (ast.Add, ast.Sub, ast.Mult):
                if not isinstance(node.op, op):
                    yield (
                        "arithmetic operator",
                        ast.BinOp(left=node.left, op=op(), right=node.right),
                    )
            if isinstance(node.left, ast.Name) and isinstance(node.right, ast.Name):
                for name, reason in [
                    ("max", "lower bound at zero"),
                    ("min", "upper bound at zero"),
                ]:
                    yield (
                        reason,
                        ast.Call(
                            func=ast.Name(id=name, ctx=ast.Load()),
                            args=[ast.Constant(0), node],
                            keywords=[],
                        ),
                    )


def ranked(files, allowed, context):
    words = set(re.findall("[a-z]+", context.lower()))
    candidates = []
    for name in sorted(allowed):
        if not name.endswith(".py"):
            continue
        try:
            tree = ast.parse(files[name])
        except (ValueError, SyntaxError):
            continue
        lines = files[name].splitlines()
        for node in ast.walk(tree):
            if getattr(node, "lineno", None) != getattr(node, "end_lineno", None):
                continue
            for reason, other in variants(node):
                line = lines[node.lineno - 1]
                if len(line) > 400:
                    continue
                raw = line.encode()
                text = ast.unparse(other)
                if isinstance(node, ast.BinOp) and isinstance(other, ast.BinOp):
                    text = "(" + text + ")"
                after = (
                    raw[: node.col_offset].decode()
                    + text
                    + raw[node.end_col_offset :].decode()
                )
                score = len(words.intersection(reason.split()))
                if reason=="one based indexing offset" and words.intersection({"index","numbering","offset"}):
                    score+=3
                if reason=="swap argument order" and words.intersection({"recursion","recursive","recurrence"}):
                    score+=3
                if reason == "lower bound at zero" and words.intersection(
                    {"negative", "nonnegative"}
                ):
                    score += 2
                if reason == "upper bound at zero" and words.intersection(
                    {"positive", "nonpositive"}
                ):
                    score += 2
                candidates.append(
                    (score, reason, dict(file=name, before=line, after=after))
                )
                if len(candidates) >= 150:
                    break
            if len(candidates) >= 150:
                break
        if len(candidates) >= 150:
            break
    return sorted(candidates, key=lambda c: -c[0])
