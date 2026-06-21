import argparse
import os
import sqlite3
from pathlib import Path

from apple_notes_parser import AppleNotesParser


def main():
    argparser = argparse.ArgumentParser()
    argparser.add_argument(
        "iphone_backup_dir",
        help="Path to the backup directory of your iPhone. Usually iTunes puts it in %HOME%/Apple/MobileSync/Backup/xxx where xxx is the directory with most recent modification time.",
    )
    argparser.add_argument(
        "target_dir", help="The directory where to store the exported notes."
    )
    args = argparser.parse_args()

    export_ios_notes(Path(args.iphone_backup_dir), Path(args.target_dir))


def export_ios_notes(iphone_backup_dir: Path, target_dir: Path) -> None:
    if not iphone_backup_dir.is_dir():
        raise ValueError(
            f"The iPhone backup directory is not a directory: {iphone_backup_dir}"
        )

    # Open manifest.db to check where the NoteStore database is located.
    manifest_db_path = iphone_backup_dir / "manifest.db"
    if not manifest_db_path.is_file():
        raise Exception(f"Can't locate manifest.db at {manifest_db_path}")
    manifest_db = sqlite3.connect(manifest_db_path)

    # Query the NoteStore.sqlite file
    matching_files = list(
        manifest_db.cursor().execute(
            "SELECT fileID, relativePath FROM files where relativePath LIKE 'NoteStore.sqlite';"
        )
    )
    if not matching_files:
        raise Exception("Can't locate NoteStore.sqlite")
    if len(matching_files) > 1:
        print(
            f"Warning: Found {len(matching_files)} NoteStore.sqlite, will use the first one."
        )

    note_store_id: str = matching_files[0][0]
    note_store_path = iphone_backup_dir / note_store_id[:2] / note_store_id
    if not note_store_path.is_file():
        raise Exception(
            f"Failed to locate NoteStore.sqlite at the hashed file {note_store_path}"
        )

    notes_parser = AppleNotesParser(str(note_store_path))
    notes_parser.load_data()

    for note in notes_parser.notes:
        note_path = target_dir / (note.title or str(note.note_id)).replace("/", "%")
        note_path.parent.mkdir(parents=True, exist_ok=True)
        with open(note_path, mode="w") as f:
            if note.content:
                f.write(note.content)
        if note.modification_date:
            mtime = note.modification_date.timestamp()
            os.utime(note_path, (mtime, mtime))


if __name__ == "__main__":
    main()
