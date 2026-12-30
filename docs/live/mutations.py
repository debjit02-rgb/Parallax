"""Small, explainable Python expression mutations for local GGUF retries."""

import ast
import copy
import re


def variants(node):
    if isinstance(node,ast.IfExp):
        # Preserve the default branch when a condition indexes an empty sequence.
        for lookup in ast.walk(node.test):
            if (isinstance(lookup,ast.Subscript) and isinstance(lookup.value,ast.Name)
                    and isinstance(lookup.slice,ast.Constant) and lookup.slice.value==0):
                other=copy.copy(node)
                other.test=ast.BoolOp(op=ast.And(),values=[lookup.value,node.test])
                yield "empty sequence guard",other
    if isinstance(node,ast.Call) and len(node.args)==1:
        inner=node.args[0]
        if isinstance(inner,ast.Call) and len(inner.args)>1:
            # Optional positional argument bound to the wrong call in a pipeline.
            for i,arg in enumerate(inner.args[1:],1):
                if not isinstance(arg,ast.Name):continue
                other=copy.deepcopy(node)
                other.args.append(other.args[0].args.pop(i))
                yield "forward argument to outer call",other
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
        for fn in ast.walk(tree):
            if not isinstance(fn,ast.FunctionDef):continue
            params=[a.arg for a in fn.args.args]
            body=[s for s in fn.body if not (isinstance(s,ast.Expr) and isinstance(s.value,ast.Constant))]
            # For transformations returning a parameter, explore a no-op on absent input.
            if ('none' in words and body and isinstance(body[0],ast.Assign)
                    and isinstance(body[-1],ast.Return) and isinstance(body[-1].value,ast.Name)
                    and body[-1].value.id in params):
                line=lines[body[0].lineno-1]
                for param in params[:6]:
                    if param!=body[-1].value.id:
                        after=f'if {param} is None: return {body[-1].value.id}\n'+line.strip()
                        candidates.append((5,'absent parameter guard',dict(file=name,before=line,after=after)))
            zero={n.targets[0].id for n in fn.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and isinstance(n.value,ast.Constant) and n.value.value==0}
            for stmt in ast.walk(fn):
                if not isinstance(stmt,(ast.Assign,ast.Return)) or stmt.lineno!=stmt.end_lineno:continue
                val=stmt.value
                if val is None:continue
                def propose(reason,text,score):
                    line=lines[stmt.lineno-1]
                    raw=line.encode()
                    after=raw[:val.col_offset].decode()+text+raw[val.end_col_offset:].decode()
                    candidates.append((score,reason,dict(file=name,before=line,after=after)))
                if isinstance(stmt,ast.Assign) and isinstance(stmt.targets[0],ast.Name):
                    key=stmt.targets[0].id
                    if key in zero and isinstance(val,ast.BinOp) and isinstance(val.op,ast.Add) and key not in {x.id for x in ast.walk(val) if isinstance(x,ast.Name)}:
                        propose('preserve running maximum',f'max({key}, {ast.unparse(val)})',4)
                # Recursive calls over a half-open interval must make progress.
                # Change only a moved endpoint. Do not swap bounds or touch the
                # comparison that defines equality.
                if (isinstance(val,ast.Call) and isinstance(val.func,ast.Name)
                        and val.func.id==fn.name and len(val.args)==2 and len(fn.args.args)==2
                        and not val.keywords and all(isinstance(a,ast.Name) for a in val.args)):
                    params=[a.arg for a in fn.args.args]
                    for pos,op in enumerate((ast.Add,ast.Sub)):
                        arg=val.args[pos]
                        if arg.id not in params and val.args[1-pos].id==params[1-pos]:
                            other=copy.copy(val)
                            other.args=list(val.args)
                            other.args[pos]=ast.BinOp(left=arg,op=op(),right=ast.Constant(1))
                            propose('advance recursive interval endpoint',ast.unparse(other),6-pos)
                if isinstance(val,ast.ListComp) and len(val.generators)==1 and isinstance(val.generators[0].iter,ast.Name):
                    seq=val.generators[0].iter.id
                    propose('preserve untransformed elements',seq+' + '+ast.unparse(val),3)
                    propose('append untransformed elements',ast.unparse(val)+' + '+seq,2)
                if isinstance(val,ast.Constant) and val.value is True:
                    for key in sorted(zero):
                        if any(isinstance(n,ast.AugAssign) and isinstance(n.target,ast.Name) and n.target.id==key for n in ast.walk(fn)):
                            propose('check final accumulator',key+' == 0',4)
                if len(candidates)>=100:break
            if len(candidates)>=100:break
        # Edit only the endpoint expression. The containing slice can span lines.
        endpoints={expr for sl in ast.walk(tree) if isinstance(sl,ast.Slice)
                   for bound in (sl.lower,sl.upper) if bound is not None
                   for expr in ast.walk(bound) if isinstance(expr,ast.BinOp)
                   and isinstance(expr.op,(ast.Add,ast.Sub))
                   and isinstance(expr.right,ast.Constant) and expr.right.value==1}
        for node in ast.walk(tree):
            if getattr(node, "lineno", None) != getattr(node, "end_lineno", None):
                continue
            edits=list(variants(node))
            if node in endpoints:edits.insert(0,('slice endpoint offset',node.left))
            for reason, other in edits:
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
                if reason in ('slice endpoint offset','forward argument to outer call','empty sequence guard'):
                    score+=5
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
