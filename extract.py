"""Only extract files and directories into an empty lab-owned directory."""
import sys
import tarfile
from pathlib import Path, PurePosixPath

target = Path(sys.argv[2])
if target.is_symlink() or not target.is_dir() or any(target.iterdir()):
    sys.exit("Destination must be a new empty directory")
try:
    with tarfile.open(sys.argv[1], "r:gz") as archive:
        entries = archive.getmembers()
        for member in entries:
            path = PurePosixPath(member.name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError("Unsafe path")
            if not (member.isfile() or member.isdir()):
                raise ValueError("Only ordinary files and directories are supported")
        if not any(m.isfile() for m in entries):
            raise ValueError("Empty backup")
        archive.extractall(target, members=entries, filter="data")
except (ValueError, OSError, EOFError, tarfile.TarError) as err:
    sys.exit("Extraction rejected: " + str(err))
