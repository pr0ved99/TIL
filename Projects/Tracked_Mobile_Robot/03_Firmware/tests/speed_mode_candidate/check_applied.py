"""Replay the applied SENSOR-LINK-70 sources on the host, without a board or a Downloads copy."""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import candidate70 as c


def matched_files(root, manifest):
    files = {}
    for entry in (c.OUT / manifest).read_text().splitlines():
        digest, name = entry.split("  ", 1)
        path = Path(name)
        assert (root / path).resolve().is_relative_to(root)
        assert sha256((root / path).read_bytes()).hexdigest() == digest, name
        files[path] = (root / path).read_text()
    return files


def check(root):
    applied = matched_files(c.ROOT, 'outputs.sha256')
    assert len(applied) == 6
    old = root / 'old'
    # Only reverse the archived diff inside a temporary copy. The real tree
    # and the user's Git index are never patched or restored by this check.
    for folder in (c.STM_DIR / 'Src', c.STM_DIR / 'Inc', c.ESP_FILE.parent):
        shutil.copytree(c.ROOT / folder, old / folder,
                        ignore=shutil.ignore_patterns('wifi_link_config.h'))
    subprocess.run(['git', 'apply', '--reverse', '-p1', c.OUT / 'review.diff'],
                   cwd=old, check=True)
    assert len(matched_files(old, 'inputs.sha256')) == 4

    def original_pair(work):
        with patch.object(c.verify, 'CORE', old / c.STM_DIR), \
             patch.object(c.verify, 'ESP', old / c.ESP_FILE):
            return c.verify.build(work)

    with patch.object(c.prior, 'baseline', original_pair):
        work, html = c.rebuild(root, applied)
    out = root / 'reports'
    c.check70.exercise(work, out)
    c.browser70.check(work, html, out)
    rows = c.phase70.phase_test(work, root / c.STM_DIR, out / 'phase.csv')
    assert len(rows) == 42 and all(r['verdict'] == 'PASS' and r['updates'] == 7 for r in rows)
    for name in ('modes', 'changes', 'faults', 'browser', 'phase', 'restart'):
        key = name + '.csv'
        assert (out / key).read_bytes() == (c.OUT / key).read_bytes(), name
    assert applied == matched_files(c.ROOT, 'outputs.sha256')
    print('Applied source hashes 6/6. Timing cases 42/42. Matching archived CSVs 6/6.')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    with TemporaryDirectory(prefix='tmr70-applied-') as folder:
        check(Path(folder))
