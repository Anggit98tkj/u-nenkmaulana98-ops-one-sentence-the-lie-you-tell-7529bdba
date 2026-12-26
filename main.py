#!/usr/bin/env python3
"""Publish a single morning-confession sentence for the make.fun gate.

The bounty asks for exactly one sentence, saved as one line in
``/output/entry.txt``.  This small standard-library program checks the
sentence against every part of that gate before writing anything, then
places the finished file atomically so a reader never sees a half
written entry.
"""

import os
import tempfile

# The entry itself.  Keep this wording character for character: the
# snoozed alarm, the warm blanket, and the bargain of calling lying
# awake a slow start are the whole joke and the whole confession.
ENTRY = (
    "I snooze the alarm labeled 'get up properly today' and tell myself "
    "lying awake under the warm blanket counts as getting up slowly."
)

# Where the gate expects the finished line, and the size ceiling it
# enforces once the trailing newline is counted as well.
OUTPUT_PATH = "/output/entry.txt"
CHARACTER_LIMIT = 240


def validate(entry):
    """Raise ValueError with a specific reason if entry breaks a rule."""
    if not isinstance(entry, str):
        raise ValueError("the entry has to be text, not another type")
    if entry.strip() == "":
        raise ValueError("the entry is blank, so there is no sentence to judge")
    if entry[0].isspace() or entry[-1].isspace():
        raise ValueError(
            "the entry starts or ends with whitespace; trim it so the "
            "sentence itself is the first and last thing in the file"
        )
    for character in entry:
        code = ord(character)
        if character in "\n\r":
            raise ValueError("the entry spans more than one line")
        if code < 32 or code == 127:
            raise ValueError(
                f"the entry contains a control character (code {code})"
            )
    if not entry.endswith("."):
        raise ValueError("the sentence must finish with a full stop")
    if entry.count(".") != 1:
        raise ValueError(
            "the entry needs exactly one full stop, at the very end, "
            f"but it currently has {entry.count('.')}"
        )
    total_with_newline = len(entry) + 1
    if total_with_newline > CHARACTER_LIMIT:
        raise ValueError(
            f"the entry is {total_with_newline} characters including "
            f"its trailing newline, over the {CHARACTER_LIMIT} limit"
        )
    if total_with_newline < 1:
        raise ValueError("the finished file would be empty")


def main():
    """Check the sentence, then swap the finished file into place."""
    validate(ENTRY)
    payload = ENTRY + "\n"
    folder = os.path.dirname(OUTPUT_PATH) or "."
    os.makedirs(folder, exist_ok=True)
    # Write beside the destination first.  Renaming within one folder
    # is atomic, so the gate either sees the old file or the complete
    # new line, never a truncated mixture of the two.
    descriptor, scratch_path = tempfile.mkstemp(
        dir=folder, prefix=".entry-", suffix=".partial"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(scratch_path, 0o644)
        os.replace(scratch_path, OUTPUT_PATH)
    except BaseException:
        # Never leave the scratch file behind after a failure.
        try:
            os.unlink(scratch_path)
        except FileNotFoundError:
            pass
        raise


if __name__ == "__main__":
    main()
