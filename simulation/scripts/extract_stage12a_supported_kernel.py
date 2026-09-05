"""Mechanical extraction of the sealed ascent loop; no runtime code generation.

Keep the original equations/order intact while moving loop-persistent locals
onto an explicit object. The generated Python is checked in and equivalence
tested against the independently callable, unchanged source function.
"""
from __future__ import annotations

import ast
from copy import deepcopy
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src/odm_sim/integration_i2_supported_ascent_3d.py"
DESTINATION = ROOT / "src/odm_sim/stage12a_supported_kernel.py"


def generate() -> str:
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "simulate_case")
    record = next(n for n in fn.body if isinstance(n, ast.FunctionDef))
    loop = next(n for n in fn.body if isinstance(n, ast.For) and isinstance(n.target, ast.Name) and n.target.id == "index")
    before = fn.body[:fn.body.index(loop)]
    after = fn.body[fn.body.index(loop) + 1:]
    # All outer locals become visible storage. Comprehension/lambda bindings
    # remain lexical locals, including nested comprehensions.
    names = {"s", "case", "dt_s", "index"}

    class Collect(ast.NodeVisitor):
        def visit_Name(self, node):
            if isinstance(node.ctx, ast.Store): names.add(node.id)
        def visit_FunctionDef(self, node): pass
        def visit_Lambda(self, node): pass
        def visit_ListComp(self, node): pass
        visit_SetComp = visit_ListComp
        visit_DictComp = visit_ListComp
        visit_GeneratorExp = visit_ListComp

    for n in fn.body: Collect().visit(n)

    class Qualify(ast.NodeTransformer):
        def __init__(self, excluded=()): self.excluded = set(excluded)
        def visit_Name(self, node):
            if node.id == "record": return ast.copy_location(ast.Attribute(ast.Name("self", ast.Load()), "_record", node.ctx), node)
            if node.id in names and node.id not in self.excluded:
                return ast.copy_location(ast.Attribute(ast.Name("self", ast.Load()), node.id, node.ctx), node)
            return node
        def visit_Lambda(self, node):
            copy = deepcopy(node)
            copy.args.defaults = [Qualify(self.excluded).visit(n) for n in copy.args.defaults]
            copy.body = Qualify(self.excluded | {a.arg for a in node.args.args}).visit(copy.body)
            return copy
        def visit_ListComp(self, node):
            copy = deepcopy(node)
            excluded = set(self.excluded)
            for gen in copy.generators:
                gen.iter = Qualify(excluded).visit(gen.iter)
                excluded |= {n.id for n in ast.walk(gen.target) if isinstance(n, ast.Name)}
                gen.ifs = [Qualify(excluded).visit(n) for n in gen.ifs]
            if isinstance(copy, ast.DictComp):
                copy.key = Qualify(excluded).visit(copy.key)
                copy.value = Qualify(excluded).visit(copy.value)
            else: copy.elt = Qualify(excluded).visit(copy.elt)
            return copy
        visit_SetComp = visit_ListComp
        visit_DictComp = visit_ListComp
        visit_GeneratorExp = visit_ListComp

    class Stop(ast.NodeTransformer):
        def visit_For(self, node): return node  # preserve inner-loop breaks
        def visit_While(self, node): return node
        def visit_Break(self, node):
            return ast.parse("self.finished = True\nreturn").body

    def method(name, body, args=("self",), excluded=()):
        qualified = [Qualify(excluded).visit(deepcopy(n)) for n in body]
        method_fn = ast.FunctionDef(name=name, args=ast.arguments(posonlyargs=[], args=[ast.arg(arg=n) for n in args], kwonlyargs=[], kw_defaults=[], defaults=[]), body=qualified, decorator_list=[])
        return ast.unparse(ast.fix_missing_locations(method_fn))

    init = [n for n in before if n is not record]
    outer_names = names
    names = set()
    for n in init: Collect().visit(n)
    initial_names = names
    names = outer_names
    # Replace only the checkpoint loader; the caller supplies exactly the
    # reconstructed/settled Stage 10B state, not the pre-yoke checkpoint.
    for i, n in enumerate(init):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name) and n.value.func.id == "_load_checkpoint_runtime":
            init[i] = ast.parse("state, import_error = deepcopy(initial_state), 0.0").body[0]
    step_body = []
    for n in deepcopy(loop.body):
        changed = Stop().visit(n)
        step_body.extend(changed if isinstance(changed, list) else [changed])
    step_body += ast.parse("index += 1").body
    record_locals = {n.id for n in ast.walk(record) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)} | {a.arg for a in record.args.args}
    methods = [
        method("_initialize", init, ("self", "initial_state")),
        method("_record", record.body, ("self", "elapsed", "evaluation"), record_locals),
        method("_step", step_body),
        method("_finish", after),
    ]
    header = '''"""Generated Stage 12A-1 supported-motion kernel.

Mechanically extracted from the sealed I2-2C function. Do not edit equations
here: use the extraction script and the full-reference equivalence tests.
This exposes memory and single-tick stepping; it adds no new physics.
"""
from __future__ import annotations
from copy import deepcopy
from dataclasses import asdict
import math
from pathlib import Path
from typing import Any
from . import integration_i2_supported_ascent_3d as legacy
from . import integration_i2_supported_transition_3d as i22b
from . import stage08a_multibody_3d as body3d
from .stage05_control import _battery_state
from .integration_i2_supported_ascent_3d import (
    IntegrationI22CError, Result, _line_states, _context,
    initial_interlock_fault, _event, _full_support_tension, _clamp,
    _smoothstep, _sha, _checkpoint_integrity,
)
Vec3 = body3d.Vec3
'''
    header += f'EXTRACTED_SOURCE_SHA256 = "{hashlib.sha256(SOURCE.read_bytes()).hexdigest()}"\n'
    header += f'KERNEL_FIELDS = frozenset({sorted(names)!r})\n\n'
    header += f'INITIAL_FIELDS = frozenset({sorted(initial_names)!r})\n\n'
    return header + "class SupportedKernel:\n" + "\n\n".join("\n".join("    " + line if line else "" for line in part.splitlines()) for part in methods) + "\n"


if __name__ == "__main__":
    content = generate()
    if "--check" in sys.argv:
        if DESTINATION.read_text(encoding="utf-8") != content: raise SystemExit("generated kernel differs from extraction")
    else:
        DESTINATION.write_text(content, encoding="utf-8")
