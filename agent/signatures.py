"""Extract the public surface of a module: signatures and docstrings only.

The bodies are deliberately dropped. The model must write tests from the
requirements, and it cannot copy behaviour it has never seen.
"""

from __future__ import annotations

import ast
from pathlib import Path

from .io_utils import read_text

_FUNC = (ast.FunctionDef, ast.AsyncFunctionDef)


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    args = ast.unparse(node.args)
    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    returns = f" -> {ast.unparse(node.returns)}" if node.returns else ""
    return f"{prefix} {node.name}({args}){returns}:"


def _docstring_lines(node: ast.AST, indent: str) -> list[str]:
    doc = ast.get_docstring(node, clean=True)
    if not doc:
        return [f"{indent}..."]
    body = doc.strip()
    if "\n" in body:
        inner = "\n".join(f"{indent}{ln}".rstrip() for ln in body.splitlines())
        return [f'{indent}"""', inner, f'{indent}"""', f"{indent}..."]
    return [f'{indent}"""{body}"""', f"{indent}..."]


def _is_public(name: str) -> bool:
    return not name.startswith("_") or (name.startswith("__") and name.endswith("__"))


def extract_surface(path: str | Path) -> str:
    """Return a stub-only rendering of the module's public API."""
    source = read_text(path)
    tree = ast.parse(source, filename=str(path))

    out: list[str] = []
    module_doc = ast.get_docstring(tree, clean=True)
    if module_doc:
        out += ['"""', module_doc.strip(), '"""', ""]

    imports = [ast.unparse(n) for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    if imports:
        out += ["# The module's imports (its dependencies; mock these, never the API):",
                *imports, ""]
    first_api_line = len(out)

    for node in tree.body:
        if isinstance(node, _FUNC):
            if not _is_public(node.name):
                continue
            for dec in node.decorator_list:
                out.append(f"@{ast.unparse(dec)}")
            out.append(_signature(node))
            out += _docstring_lines(node, "    ")
            out.append("")
        elif isinstance(node, ast.ClassDef):
            if not _is_public(node.name):
                continue
            bases = ", ".join(
                [ast.unparse(b) for b in node.bases]
                + [ast.unparse(k) for k in node.keywords]
            )
            out.append(f"class {node.name}({bases}):" if bases else f"class {node.name}:")
            doc = ast.get_docstring(node, clean=True)
            if doc:
                out += _docstring_lines(node, "    ")[:-1]
            methods = [m for m in node.body if isinstance(m, _FUNC) and _is_public(m.name)]
            if not methods and not doc:
                out.append("    ...")
            for m in methods:
                for dec in m.decorator_list:
                    out.append(f"    @{ast.unparse(dec)}")
                out.append(f"    {_signature(m)}")
                out += _docstring_lines(m, "        ")
            out.append("")

    rendered = "\n".join(out).strip()
    if len(out) == first_api_line or not rendered:
        raise ValueError(f"No public functions or classes found in {path}.")
    return rendered + "\n"


def public_names(path: str | Path) -> list[str]:
    tree = ast.parse(read_text(path), filename=str(path))
    names = []
    for node in tree.body:
        if isinstance(node, (*_FUNC, ast.ClassDef)) and _is_public(node.name):
            names.append(node.name)
    return names


def local_imports(path: str | Path, search_dirs: list[str | Path]) -> list[tuple[str, Path]]:
    """Modules that `path` imports and that live in `search_dirs` (not the stdlib or
    site-packages): (module name, file). One level deep, first match wins."""
    tree = ast.parse(read_text(path), filename=str(path))
    names: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            names += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.append(node.module)
    found: list[tuple[str, Path]] = []
    me = Path(path).resolve()
    for name in dict.fromkeys(names):
        rel = Path(*name.split("."))
        for d in search_dirs:
            for cand in (Path(d) / rel.with_suffix(".py"), Path(d) / rel / "__init__.py"):
                if cand.is_file() and cand.resolve() != me:
                    found.append((name, cand))
                    break
            else:
                continue
            break
    return found


def helper_surface(path: str | Path, search_dirs: list[str | Path]) -> tuple[str, list[str]]:
    """Signatures of the functions `path` uses from other local files, and their names."""
    parts: list[str] = []
    mods: list[str] = []
    for name, file in local_imports(path, search_dirs):
        try:
            body = extract_surface(file)
        except (ValueError, SyntaxError):
            continue
        mods.append(name)
        parts.append(f"# ---- module `{name}` ({file.name}) ----\n{body}")
    return "\n".join(parts), mods
