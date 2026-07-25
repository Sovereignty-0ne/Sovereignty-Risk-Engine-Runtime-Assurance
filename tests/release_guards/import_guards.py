import ast
from pathlib import Path

ROOT = Path(__file__).parents[2]


def imports(path: Path):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    values = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): values.extend(item.name for item in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module: values.append(node.module)
    return values


def test_guard_file_is_local_only():
    assert not any(name.startswith(('boto', 'google.cloud', 'azure')) for name in imports(Path(__file__)))
