"""Pure rename logic for Revit family (.rfa) filenames."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


DASH_CHARS = (" ", "-", "\u2013", "\u2014")  # space, hyphen, en-dash, em-dash
GTAA_PATTERN = re.compile(r"GTAA", re.IGNORECASE)
UNDERSCORE_RUN = re.compile(r"_+")


@dataclass
class RenameItem:
    source: Path
    proposed_name: str
    status: str = "ready"  # ready | unchanged | conflict | error | renamed
    note: str = ""

    @property
    def old_name(self) -> str:
        return self.source.name

    @property
    def target_name(self) -> str:
        return self.proposed_name

    @property
    def target_path(self) -> Path:
        return self.source.with_name(self.target_name)


def normalize_stem(stem: str) -> str:
    """Strip GTAA, replace spaces/dashes with underscores, collapse repeats."""
    cleaned = GTAA_PATTERN.sub("", stem)
    for ch in DASH_CHARS:
        cleaned = cleaned.replace(ch, "_")
    cleaned = UNDERSCORE_RUN.sub("_", cleaned)
    return cleaned.strip("_")


def normalize_filename(filename: str) -> str:
    path = Path(filename)
    if path.suffix.lower() != ".rfa":
        raise ValueError(f"Expected .rfa file, got: {filename}")
    new_stem = normalize_stem(path.stem)
    if not new_stem:
        new_stem = "unnamed_family"
    return f"{new_stem}{path.suffix}"


def scan_folder(folder: Path, recursive: bool = False) -> list[Path]:
    if not folder.exists():
        raise FileNotFoundError(f"Folder does not exist: {folder}")
    if not folder.is_dir():
        raise NotADirectoryError(f"Not a directory: {folder}")

    if recursive:
        files = sorted(folder.rglob("*.rfa"))
    else:
        files = sorted(folder.glob("*.rfa"))
    return [f for f in files if f.is_file()]


def build_preview(files: list[Path]) -> list[RenameItem]:
    items: list[RenameItem] = []
    for source in files:
        proposed = normalize_filename(source.name)
        item = RenameItem(source=source, proposed_name=proposed)
        if proposed == source.name:
            item.status = "unchanged"
            item.note = "Already normalized"
        items.append(item)

    _mark_conflicts(items)
    return items


def _mark_conflicts(items: list[RenameItem]) -> None:
    """Flag collisions: multiple sources → same target, or target already exists."""
    by_target: dict[tuple[Path, str], list[RenameItem]] = {}
    for item in items:
        if item.status == "unchanged":
            continue
        key = (item.source.parent.resolve(), item.target_name.lower())
        by_target.setdefault(key, []).append(item)

    for (parent, _target_lower), group in by_target.items():
        target_name = group[0].target_name
        target_path = parent / target_name

        if len(group) > 1:
            for item in group:
                item.status = "conflict"
                item.note = f"Multiple files map to {target_name}"
            continue

        item = group[0]
        if target_path.exists():
            try:
                same_file = target_path.resolve() == item.source.resolve()
            except OSError:
                same_file = False
            if not same_file and item.source.name.lower() != target_name.lower():
                item.status = "conflict"
                item.note = f"Target already exists: {target_name}"


@dataclass
class ApplyResult:
    renamed: list[RenameItem] = field(default_factory=list)
    skipped: list[RenameItem] = field(default_factory=list)
    errors: list[RenameItem] = field(default_factory=list)
    log: list[str] = field(default_factory=list)


def apply_renames(items: list[RenameItem]) -> ApplyResult:
    result = ApplyResult()
    for item in items:
        if item.status != "ready":
            result.skipped.append(item)
            result.log.append(f"SKIP {item.old_name}: {item.note or item.status}")
            continue
        if item.target_name == item.old_name:
            item.status = "unchanged"
            result.skipped.append(item)
            result.log.append(f"SKIP {item.old_name}: unchanged")
            continue

        try:
            target = item.target_path
            if target.exists() and target.resolve() != item.source.resolve():
                item.status = "conflict"
                item.note = f"Target already exists: {item.target_name}"
                result.skipped.append(item)
                result.log.append(f"SKIP {item.old_name}: {item.note}")
                continue

            item.source.rename(target)
            item.status = "renamed"
            result.renamed.append(item)
            result.log.append(f"OK   {item.old_name} -> {item.target_name}")
        except OSError as exc:
            item.status = "error"
            item.note = str(exc)
            result.errors.append(item)
            result.log.append(f"ERR  {item.old_name}: {exc}")

    return result


def items_to_dicts(items: list[RenameItem]) -> list[dict]:
    return [
        {
            "old_name": item.old_name,
            "proposed_name": item.proposed_name,
            "status": item.status,
            "note": item.note,
            "path": str(item.source),
        }
        for item in items
    ]
