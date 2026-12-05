"""Create and compare SHA-256 inventories of local, quiescent directory trees."""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from collections import defaultdict
from pathlib import Path, PurePosixPath


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        after = os.fstat(stream.fileno())
    def identity(info):
        return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns
    if identity(before) != identity(after) or identity(after) != identity(path.lstat()):
        raise ValueError(f"file changed during capture: {path}")
    return digest.hexdigest()


def inventory(root):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("root must be a directory, not a symlink")
    result = {}
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            mode = path.lstat().st_mode
            name = path.relative_to(root).as_posix()
            if stat.S_ISDIR(mode):
                pending.append(path)
            elif stat.S_ISREG(mode):
                result[name] = file_hash(path)
            elif stat.S_ISLNK(mode):
                result[name] = "link:" + os.readlink(path)
            else:
                raise ValueError(f"unsupported file type: {name}")
    return result


def read_manifest(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key: {key}")
            obj[key] = value
        return obj
    obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if (not isinstance(obj, dict) or type(obj.get("version")) is not int or obj["version"] != 1
            or not isinstance(obj.get("entries"), dict)):
        raise ValueError("expected a version 1 manifest with entries")
    for name, value in obj["entries"].items():
        p = PurePosixPath(name)
        if p.is_absolute() or ".." in p.parts or not p.parts or p.as_posix() != name:
            raise ValueError(f"invalid relative path: {name!r}")
        if not isinstance(value, str) or not (re.fullmatch("[a-f0-9]{64}", value) or value.startswith("link:")):
            raise ValueError(f"invalid fingerprint for {name}")
    return obj["entries"]


def diff(old, new):
    removed = set(old) - set(new)
    added = set(new) - set(old)
    by_old, by_new = defaultdict(list), defaultdict(list)
    for name in removed:
        by_old[old[name]].append(name)
    for name in added:
        by_new[new[name]].append(name)
    moves = []
    for digest in by_old.keys() & by_new.keys():
        if len(by_old[digest]) == len(by_new[digest]) == 1:
            source, dest = by_old[digest][0], by_new[digest][0]
            removed.remove(source)
            added.remove(dest)
            moves.append({"from": source, "to": dest})
    return {"added": sorted(added), "removed": sorted(removed),
            "changed": sorted(n for n in old.keys() & new.keys() if old[n] != new[n]),
            "possible_moves": sorted(moves, key=lambda move: move["from"])}


def save(path, entries):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as file:
        tmp = Path(file.name)
        try:
            json.dump({"version": 1, "entries": entries}, file, indent=2, sort_keys=True)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["capture", "compare"])
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        root = args.root.resolve()
        dest = args.manifest
        if dest.is_symlink() or (dest.parent.resolve() / dest.name).is_relative_to(root):
            raise ValueError("use a regular manifest path outside the scanned tree")
        if args.command == "capture":
            save(dest, inventory(args.root))
            return 0
        result = diff(read_manifest(dest), inventory(args.root))
        print(json.dumps(result, indent=2))
        return int(any(result.values()))
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
