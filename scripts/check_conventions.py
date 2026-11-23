"""The design rules ruff and complexipy cannot check (.claude/rules/design/). Prints one line per finding, exits 1 on any."""

import ast
import sys
from collections.abc import Iterator
from pathlib import Path

type Finding = tuple[int, str]
type Function = ast.FunctionDef | ast.AsyncFunctionDef

_COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
_MUTABLE_COLLECTIONS = frozenset({"list", "dict", "set"})
_VALIDATOR_PREFIXES = ("validate_", "require_", "_validate_", "_require_")

_EXCEPTION_FACTORY = "exception-factory: a function that only raises, or returns an exception, hides the raise; raise inline (design/simplicity.md)"
_COMPREHENSION_SHAPE = "comprehension-shape: at most one for and one if, nothing nested; write a for loop (design/control-flow.md)"
_MUTABLE_DATACLASS = "mutable-dataclass: a dataclass is frozen=True (design/immutability.md)"
_MUTABLE_FIELD = "mutable-dataclass: a dataclass field is a tuple, never a list, dict or set (design/immutability.md)"
_VALIDATOR_RETURNS = "validator-returns-value: validate_*/require_* return None or raise (design/least-astonishment.md)"


def find_findings(tree: ast.Module) -> Iterator[Finding]:
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            yield from check_function(node)
        if isinstance(node, _COMPREHENSIONS):
            yield from check_comprehension(node)
        if isinstance(node, ast.ClassDef):
            yield from check_dataclass(node)


def check_function(function: Function) -> Iterator[Finding]:
    if _is_exception_factory(function):
        yield function.lineno, _EXCEPTION_FACTORY
    if function.name.startswith(_VALIDATOR_PREFIXES) and not _is_none(function.returns):
        yield function.lineno, _VALIDATOR_RETURNS


def check_comprehension(comprehension: ast.ListComp | ast.SetComp | ast.DictComp | ast.GeneratorExp) -> Iterator[Finding]:
    conditions = sum(len(generator.ifs) for generator in comprehension.generators)
    nested = any(isinstance(child, _COMPREHENSIONS) for child in ast.walk(comprehension) if child is not comprehension)
    if len(comprehension.generators) > 1 or conditions > 1 or nested:
        yield comprehension.lineno, _COMPREHENSION_SHAPE


def check_dataclass(cls: ast.ClassDef) -> Iterator[Finding]:
    decorator = next((decorator for decorator in cls.decorator_list if _get_name(_get_callee(decorator)) == "dataclass"), None)
    if decorator is None:
        return
    if not _is_frozen(decorator):
        yield cls.lineno, _MUTABLE_DATACLASS
    for statement in cls.body:
        if isinstance(statement, ast.AnnAssign) and _names_mutable_collection(statement.annotation):
            yield statement.lineno, _MUTABLE_FIELD


def _is_exception_factory(function: Function) -> bool:
    body = _get_body_without_docstring(function)
    only_raises = len(body) == 1 and isinstance(body[0], ast.Raise) and not _is_not_implemented(body[0])
    return only_raises or _get_name(function.returns).endswith(("Error", "Exception"))


def _get_body_without_docstring(function: Function) -> list[ast.stmt]:
    first = function.body[0]
    has_docstring = isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str)
    return function.body[1:] if has_docstring else function.body


def _is_not_implemented(statement: ast.Raise) -> bool:
    return statement.exc is not None and _get_name(_get_callee(statement.exc)) == "NotImplementedError"


def _is_none(annotation: ast.expr | None) -> bool:
    return isinstance(annotation, ast.Constant) and annotation.value is None


def _is_frozen(decorator: ast.expr) -> bool:
    keywords = decorator.keywords if isinstance(decorator, ast.Call) else []
    return any(keyword.arg == "frozen" and isinstance(keyword.value, ast.Constant) and keyword.value.value is True for keyword in keywords)


def _names_mutable_collection(annotation: ast.expr) -> bool:
    return any(isinstance(node, ast.Name) and node.id in _MUTABLE_COLLECTIONS for node in ast.walk(annotation))


def _get_callee(node: ast.expr) -> ast.expr:
    return node.func if isinstance(node, ast.Call) else node


def _get_name(node: ast.expr | None) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


def main(paths: list[str]) -> int:
    failed = False
    for path in paths:
        tree = ast.parse(Path(path).read_text(encoding="utf-8"), filename=path)
        for line, message in find_findings(tree):
            print(f"{path}:{line}: {message}")
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
