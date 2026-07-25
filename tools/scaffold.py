#!/usr/bin/env python3
"""Deterministic, registry-driven local repository scaffolding."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def sha512_bytes(value: bytes) -> str:
    return hashlib.sha512(value).hexdigest()


def safe_relative(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"{field} must remain inside the repository: {value}")
    return path.as_posix().rstrip("/")


def load_registry(path: Path) -> dict[str, Any]:
    try:
        registry = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to load registry {path}: {exc}") from exc

    if not isinstance(registry, dict):
        raise ValueError("modules.json must contain an object")
    modules = registry.get("modules")
    defaults = registry.get("defaults")
    if not isinstance(modules, dict) or not isinstance(defaults, list):
        raise ValueError("modules.json must define object 'modules' and list 'defaults'")
    if "core" not in modules:
        raise ValueError("modules.json must define mandatory 'core' module")
    if len(defaults) != len(set(defaults)):
        raise ValueError("defaults must not contain duplicate modules")

    for name, module in modules.items():
        if not isinstance(name, str) or not name:
            raise ValueError("module names must be non-empty strings")
        if not isinstance(module, dict):
            raise ValueError(f"module {name!r} must be an object")
        dirs = module.get("dirs", [])
        files = module.get("files", {})
        if not isinstance(dirs, list) or not isinstance(files, dict):
            raise ValueError(f"module {name!r} has invalid dirs/files definitions")
        normalized_dirs = {safe_relative(item, f"{name}.dirs") for item in dirs}
        normalized_files = {safe_relative(item, f"{name}.files") for item in files}
        collision = normalized_dirs & normalized_files
        if collision:
            raise ValueError(f"module {name!r} declares paths as both file and directory: {sorted(collision)}")
        if any(not isinstance(content, str) for content in files.values()):
            raise ValueError(f"module {name!r} file contents must be strings")

    unknown_defaults = sorted(set(defaults) - set(modules))
    if unknown_defaults:
        raise ValueError(f"Unknown modules in defaults: {unknown_defaults}")
    return registry


def selected_modules(registry: dict[str, Any], selected: list[str] | None) -> list[str]:
    requested = registry["defaults"] if selected is None else selected
    result = ["core", *[name for name in requested if name != "core"]]
    if len(result) != len(set(result)):
        raise ValueError("selected modules must not contain duplicates")
    unknown = sorted(set(result) - set(registry["modules"]))
    if unknown:
        raise ValueError(f"Unknown modules: {unknown}")
    return result


def scaffold(repo: Path, selected: list[str] | None = None) -> dict[str, Any]:
    repo = repo.resolve()
    registry_path = repo / "modules.json"
    registry = load_registry(registry_path)
    modules = selected_modules(registry, selected)

    dirs: set[str] = set()
    files: dict[str, str] = {}
    for name in modules:
        module = registry["modules"][name]
        dirs.update(safe_relative(item, f"{name}.dirs") for item in module.get("dirs", []))
        for rel, content in module.get("files", {}).items():
            rel = safe_relative(rel, f"{name}.files")
            if rel in files and files[rel] != content:
                raise ValueError(f"conflicting file definitions for {rel}")
            files[rel] = content

    if dirs & set(files):
        raise ValueError(f"paths declared as both file and directory: {sorted(dirs & set(files))}")

    for rel in sorted(dirs):
        (repo / rel).mkdir(parents=True, exist_ok=True)
    for rel, content in sorted(files.items()):
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content.rstrip("\n") + "\n", encoding="utf-8", newline="\n")

    missing = [rel for rel in sorted(dirs) if not (repo / rel).is_dir()]
    missing += [rel for rel in sorted(files) if not (repo / rel).is_file()]
    if missing:
        raise RuntimeError(f"Scaffold validation failed; missing paths: {missing}")

    manifest = {
        "repository": repo.name,
        "validation": "PASSED",
        "modules": modules,
        "registry_sha512": sha512_bytes(registry_path.read_bytes()),
        "files": {
            rel: {"sha512": sha512_bytes((repo / rel).read_bytes())}
            for rel in sorted(files)
        },
    }
    manifest_path = repo / "release-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--module", action="append", dest="modules")
    args = parser.parse_args()
    print(json.dumps(scaffold(args.repo, args.modules), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
