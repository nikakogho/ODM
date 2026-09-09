"""Reproducibly route the sealed kernel through instance-owned physics ports."""
import ast
from copy import deepcopy
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/odm_sim"
DEST = SRC / "stage12a2_owned_kernel.py"


def generate():
    files = {"reference": SRC/"stage12a_supported_kernel.py", "transition": SRC/"integration_i2_supported_transition_3d.py", "ascent": SRC/"integration_i2_supported_ascent_3d.py", "hold": SRC/"integration_i2_braced_hold_3d.py"}
    trees = {k: ast.parse(p.read_text(encoding="utf-8")) for k,p in files.items()}
    imports = [n for n in trees["reference"].body if isinstance(n,(ast.Import,ast.ImportFrom))]
    imports += ast.parse("from . import integration_i2_supported_transition_3d as transition\nfrom . import integration_i2_supported_ascent_3d as ascent\nfrom . import integration_i2_braced_hold_3d as hold").body
    routes = {"_evaluate":"evaluate", "_rk4_step":"rk4_step", "_mechanical_energy":"mechanical_energy", "_cable_residuals":"cable_residuals", "_axis_update":"axis_update", "_line_states":"line_states", "_full_support_tension":"full_support_tension", "initial_interlock_fault":"initial_interlock_fault", "_battery_state":"battery_state"}
    class Route(ast.NodeTransformer):
        def __init__(self, owner, namespace=None, local=()): self.owner,self.namespace,self.local=owner,namespace,set(local)
        def visit_Call(self, node):
            node = self.generic_visit(node)
            if isinstance(node.func,ast.Attribute) and ast.unparse(node.func) in ("a5b._line_state", "transition.a5b._line_state", "hold.a5b._line_state", "ascent.a5b._line_state"):
                node.func = ast.parse(self.owner+".line_state",mode="eval").body
            return node
        def visit_Attribute(self,node):
            text = ast.unparse(node)
            for prefix in ("i22b.","transition.","ascent.","hold."):
                if text.startswith(prefix) and text[len(prefix):] in routes:
                    return ast.copy_location(ast.parse(self.owner+"."+routes[text[len(prefix):]],mode="eval").body,node)
            return self.generic_visit(node)
        def visit_Name(self,node):
            if node.id in self.local or node.id == "self": return node
            if node.id in routes: return ast.copy_location(ast.parse(self.owner+"."+routes[node.id],mode="eval").body,node)
            if self.namespace and node.id in {"a5b","body3d","i21","_pack","_shift","_unpack_projectile","_contact_wrenches","Evaluation","_context"}:
                return ast.copy_location(ast.parse(self.namespace+"."+node.id,mode="eval").body,node)
            return node
    cls = deepcopy(next(n for n in trees["reference"].body if isinstance(n,ast.ClassDef)))
    cls.name = "OwnedKernel"
    cls = Route("self.physics").visit(cls)
    class CurrentPort(ast.NodeTransformer):
        def visit_If(self,node):
            node=self.generic_visit(node)
            if ast.unparse(node.test)=="abs(self.axis.phase_command_a) > 1e-09":
                override=ast.parse("if self.physics.mode == 'consistent':\n self.axis.phase_command_a = self.physics.current_command(self.output_torque, self.axis, self.base.i21.a5b.drive)").body[0]
                return [node,override]
            return node
    cls=CurrentPort().visit(cls)
    # An explicit opt-in controller port; the default returns the original
    # scalar verbatim, retaining the sealed reference's arithmetic.
    class AllocationPort(ast.NodeTransformer):
        def visit_Assign(self,node):
            if len(node.targets)==1 and ast.unparse(node.targets[0])=='self.bounded_request' and ast.unparse(node.value).startswith('min(self.requested_tension,'):
                node.value.args[0]=ast.parse('self.physics.requested_line_tension(self, self.side)',mode='eval').body
            return self.generic_visit(node)
    cls=AllocationPort().visit(cls)
    # The port reports event-resolved mean speed; the legacy mode returns the
    # original trapezoidal value for exact off-switch equivalence.
    for node in ast.walk(cls):
        if isinstance(node,ast.Assign) and len(node.targets)==1 and ast.unparse(node.targets[0])=="self.average_omega":
            node.value = ast.parse("self.diag['mean_omega_rad_per_s']", mode="eval").body
    methods=[]
    for namespace,name,target in (("transition","_evaluate","evaluate"),("transition","_rk4_step","rk4_step"),("transition","_cable_residuals","cable_residuals"),("ascent","_line_states","line_states"),("ascent","_full_support_tension","full_support_tension"),("ascent","initial_interlock_fault","initial_interlock_fault"),("hold","_mechanical_energy","_body_energy")):
        fn=deepcopy(next(n for n in trees[namespace].body if isinstance(n,ast.FunctionDef) and n.name==name))
        fn.name=target
        local={n.id for n in ast.walk(fn) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store)} | {a.arg for a in fn.args.args}
        fn.args.args.insert(0,ast.arg(arg="self"))
        fn=Route("self",namespace,local).visit(fn)
        methods.append(fn)
    methods.extend(ast.parse('def requested_line_tension(self, world, side):\n return world.requested_tension').body)
    physics=ast.ClassDef(name="OwnedPhysicsKernel",bases=[],keywords=[],body=methods,decorator_list=[])
    header='"""Generated owned force routing. Regenerate with extract_stage12a2_ports.py."""\n'
    header+='\n'.join(ast.unparse(n) for n in imports)+'\nVec3 = body3d.Vec3\n'
    header+=f"SOURCE_HASHES = { {k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in files.items()}!r}\n\n"
    return header+ast.unparse(ast.fix_missing_locations(physics))+"\n\n"+ast.unparse(ast.fix_missing_locations(cls))+"\n"


if __name__=="__main__":
    value=generate()
    if "--check" in sys.argv:
        if DEST.read_text(encoding="utf-8")!=value: raise SystemExit("owned kernel differs from extraction")
    else: DEST.write_text(value,encoding="utf-8")
