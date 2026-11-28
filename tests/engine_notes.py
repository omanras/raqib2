"""ADR-0005 C-2: the engine's own text at the pin, read for every note its host watch can make - on every system
it names, since the text is read whole and not run on one - as the texts that can stand in each note. A test's
helper alone: the endpoint's side imports nothing of the engine."""

import ast

from raqib import discover, host, watch


def source_of(module):
    with open(module.__file__, encoding="utf-8") as handle:
        return handle.read()


def constants(tree):
    """The module's own texts: NAME = "text" at its top."""
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            try:
                value = ast.literal_eval(node.value)
            except (ValueError, SyntaxError, TypeError):
                continue
            for target in node.targets:
                if isinstance(target, ast.Name) and isinstance(value, str):
                    out[target.id] = value
    return out


def functions(tree):
    """Each node of the module with the function it stands in (or None)."""
    owner = {}

    def visit(node, func):
        for child in ast.iter_child_nodes(node):
            inner = child if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) else func
            owner[child] = inner
            visit(child, inner)
    visit(tree, None)
    return owner


def bodies(tree, name):
    return [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == name]


DISCOVER = ast.parse(source_of(discover))
WATCH = ast.parse(source_of(watch))
HOST = ast.parse(source_of(host))
HOST_OWNER = functions(HOST)


def appended(iterated, consts, depth):
    """The texts a loop over a list of the module's takes: what is appended anywhere to a list of that key."""
    said = ast.unparse(iterated)
    key = said[said.find("["):].rstrip(")") if "[" in said else None
    found = []
    for node in ast.walk(HOST) if key else ():
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "append"
                and ast.unparse(node.func.value).endswith(key) and node.args):
            found += texts(node.args[0], HOST_OWNER.get(node), consts, depth + 1)
    return found


def texts(node, func, consts, depth=0):
    """Every text that can stand in the expression node in the function func: its literals, the module's texts it
    names, what its local names were given in func, and the texts of the engine's own makers of a note it calls."""
    found = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            found.append(sub.value)
        elif isinstance(sub, ast.Name) and sub.id in consts:
            found.append(consts[sub.id])
        elif isinstance(sub, ast.Call) and ast.unparse(sub.func) == "discover.logged_note":
            for body in bodies(DISCOVER, "logged_note"):
                found += texts(body, body, constants(DISCOVER), depth + 1)
        if isinstance(sub, (ast.Name, ast.Subscript, ast.Attribute)) and func is not None and depth < 3:
            said = ast.unparse(sub)
            for given in ast.walk(func):
                if isinstance(given, ast.Assign) and any(ast.unparse(t) == said for t in given.targets):
                    found += texts(given.value, func, consts, depth + 1)
                elif isinstance(given, ast.For) and ast.unparse(given.target) == said:
                    found += appended(given.iter, consts, depth)
    return found


def note_sites():
    """[(where, texts)]: each place the host watch makes or replaces a note, and the note the run's notes end with
    (watch.lost_note: the words a terminal lost)."""
    tree = HOST
    consts, owner, sites = constants(tree), HOST_OWNER, []
    for node in ast.walk(tree):
        made = None
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            said = ast.unparse(node.func)
            if said == "self.notes.append" and node.args:
                made = node.args[0]
            elif said == "self._note_once" and len(node.args) == 2:
                made = node.args[1]
        elif isinstance(node, ast.Assign) and any(ast.unparse(t).startswith("self.notes[") for t in node.targets):
            made = node.value
        func = owner.get(node)
        if made is None or (func is not None and func.name == "_note_once"):
            continue
        sites.append(("raqib/host.py:%d" % node.lineno, texts(made, func, consts)))
    for body in bodies(WATCH, "note"):
        sites.append(("raqib/watch.py:%d" % body.lineno, texts(body, body, constants(WATCH))))
    return sites
