"""Conservative lexical import resolution; no execution or interprocedural proof.

Only one unconditional import with no competing binding is trusted per scope.
Ambiguous names are suppressed, including calls before a later reassignment.
"""
import ast
from dataclasses import dataclass, field


def dotted_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = dotted_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else ""
    return ""


@dataclass
class Scope:
    kind: str
    parent: "Scope | None"
    bindings: dict = field(default_factory=dict)
    wildcard: bool = False

    def bind(self, name, value=None):
        self.bindings[name] = None if name in self.bindings else value

    def resolve(self, name, line, column, tainted):
        if name in tainted or self.wildcard:
            return None
        if name in self.bindings:
            value = self.bindings[name]
            if value and (value[1], value[2]) <= (line, column):
                return value[0]
            return None
        # Ancestor imports may run after a function definition but before a
        # later invocation. Reachability and call timing remain unproven.
        if self.parent:
            position = (float("inf"), 0) if self.kind in {"function", "lambda"} else (line, column)
            return self.parent.resolve(name, *position, tainted)
        return None


class Resolver(ast.NodeVisitor):
    def __init__(self):
        self.scope = Scope("module", None)
        self.conditional = 0
        self.calls = []
        self.tainted = set()

    def statements(self, nodes):
        for node in nodes:
            self.visit(node)

    def child(self, kind, nodes, arguments=()):
        parent, condition = self.scope, self.conditional
        lexical = parent
        if kind in {"function", "lambda", "comprehension"}:
            while lexical and lexical.kind == "class":
                lexical = lexical.parent
        self.scope, self.conditional = Scope(kind, lexical), 0
        for name in arguments:
            self.scope.bind(name)
        self.statements(nodes)
        self.scope, self.conditional = parent, condition

    def visit_Import(self, node):
        for item in node.names:
            name = item.asname or item.name.split(".")[0]
            canonical = item.name if item.asname else item.name.split(".")[0]
            self.scope.bind(name, None if self.conditional else (canonical, node.lineno, node.col_offset))

    def visit_ImportFrom(self, node):
        for item in node.names:
            if item.name == "*":
                self.scope.wildcard = True
                continue
            value = None
            if node.module and node.level == 0 and not self.conditional:
                value = (f"{node.module}.{item.name}", node.lineno, node.col_offset)
            self.scope.bind(item.asname or item.name, value)

    def visit_Name(self, node):
        if isinstance(node.ctx, (ast.Store, ast.Del)):
            self.scope.bind(node.id)

    def visit_Attribute(self, node):
        if isinstance(node.ctx, (ast.Store, ast.Del)):
            self.tainted.add(dotted_name(node).split(".")[0])
        self.generic_visit(node)

    def visit_Global(self, node):
        # Even another function's rebinding can change a module import later.
        self.tainted.update(node.names)
        for name in node.names:
            self.scope.bind(name)

    visit_Nonlocal = visit_Global

    def visit_NamedExpr(self, node):
        # Assignment expressions inside comprehensions can bind an outer name.
        self.tainted.add(node.target.id)
        self.generic_visit(node)

    def visit_Call(self, node):
        self.calls.append((node, self.scope))
        self.generic_visit(node)

    @staticmethod
    def arguments(args):
        return [*args.posonlyargs, *args.args, *args.kwonlyargs,
                *([args.vararg] if args.vararg else []),
                *([args.kwarg] if args.kwarg else [])]

    def signature(self, node):
        self.statements([*node.args.defaults, *[x for x in node.args.kw_defaults if x]])
        for arg in self.arguments(node.args):
            if arg.annotation:
                self.visit(arg.annotation)

    def visit_FunctionDef(self, node):
        self.scope.bind(node.name)
        self.statements(getattr(node, "type_params", ()))
        self.statements(node.decorator_list)
        self.signature(node)
        if node.returns:
            self.visit(node.returns)
        self.child("function", node.body, [a.arg for a in self.arguments(node.args)])

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node):
        self.signature(node)
        self.child("lambda", [node.body], [a.arg for a in self.arguments(node.args)])

    def visit_ClassDef(self, node):
        self.scope.bind(node.name)
        self.statements(getattr(node, "type_params", ()))
        self.statements([*node.decorator_list, *node.bases, *node.keywords])
        self.child("class", node.body)

    def comprehension(self, node):
        # The first iterable is evaluated outside the implicit scope.
        first, *rest = node.generators
        self.visit(first.iter)
        nodes = [first.target, *first.ifs]
        for generator in rest:
            nodes.extend([generator.iter, generator.target, *generator.ifs])
        nodes.extend([node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt])
        self.child("comprehension", nodes)

    visit_ListComp = comprehension
    visit_SetComp = comprehension
    visit_DictComp = comprehension
    visit_GeneratorExp = comprehension

    def visit_ExceptHandler(self, node):
        if node.name:
            self.scope.bind(node.name)
        self.generic_visit(node)

    def visit_MatchAs(self, node):
        if node.name:
            self.scope.bind(node.name)
        self.generic_visit(node)

    def visit_MatchStar(self, node):
        if node.name:
            self.scope.bind(node.name)

    def visit_MatchMapping(self, node):
        if node.rest:
            self.scope.bind(node.rest)
        self.generic_visit(node)

    def conditional_block(self, node):
        self.conditional += 1
        self.generic_visit(node)
        self.conditional -= 1

    visit_If = conditional_block
    visit_For = conditional_block
    visit_AsyncFor = conditional_block
    visit_While = conditional_block
    visit_With = conditional_block
    visit_AsyncWith = conditional_block
    visit_Try = conditional_block
    visit_TryStar = conditional_block
    visit_Match = conditional_block

    def visit_TypeVar(self, node):
        self.tainted.add(node.name)
        self.generic_visit(node)

    visit_ParamSpec = visit_TypeVar
    visit_TypeVarTuple = visit_TypeVar


def resolved_calls(tree):
    resolver = Resolver()
    resolver.visit(tree)
    for node, scope in resolver.calls:
        name = dotted_name(node.func)
        root, dot, rest = name.partition(".")
        imported = scope.resolve(root, node.lineno, node.col_offset, resolver.tainted)
        if imported:
            yield node, imported + (dot + rest if dot else "")
