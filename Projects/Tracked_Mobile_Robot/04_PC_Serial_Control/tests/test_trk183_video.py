"""Offline timing and mismatched input checks. No physical devices."""
import csv
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import pytest

PC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PC/'tools'))
import trk183_video as sync
from monitor_c46 import track183
from monitor_wifi183 import History, consume

ROOT = PC.parent/'assets/logs/sensor_design/2026-12-29_sensor_link_183'
DATA = ROOT/'video_sync'
TRIALS = ROOT/'pivot_video'


@pytest.fixture
def sample():
    spec = json.loads((DATA/'clips.json').read_text())[1]
    clock = json.loads((DATA/'timing.json').read_text())[spec['file']]
    trial = json.loads((TRIALS/spec['trial']).read_text())
    with (DATA/'signals.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['file'] == spec['file']]
    return spec, clock, trial, rows


def test_two_real_trials_usb_wifi_and_camera():
    history = History()
    with ZipFile(TRIALS/'capture.zip') as z:
        for line in z.open('wifi/wire.jsonl'):
            consume(history, json.loads(line))
        usb = z.read('usb/raw.bin').splitlines(keepends=True)
    saved = [r for r, _, _ in sync.replay(DATA, TRIALS)]
    assert saved == json.loads((DATA/'summary.json').read_text())
    assert [(r['on_pair'], r['off_pair'], r['difference_ms'],r['reason']) for r in saved] == [
        ([179, 180], [191, 192], 30.0, 'apply_late'), ([98, 99], [158, 159], 0.0, 'time')]
    for result in saved:
        trial = json.loads((TRIALS/result['trial']).read_text())
        key = f"{trial['esp_boot']}-{trial['stm_boot']}-{trial['base']}"
        assert history.trials[key] == trial
        tag = f"TRK183,base={trial['base']},".encode()
        assert [track183(s) for s in usb if s.startswith(tag)] == [trial['stm_result']]
        assert result['stop_distance_mm'] is result['optical_latency_ms'] is None


@pytest.mark.parametrize('fault', ['hash', 'boot', 'base', 'report', 'phase', 'one_axis',
                                   'missing_frame', 'weak_fit', 'power', 'dark', 'double',
                                   'asymmetric', 'nan', 'clock', 'wrong_duration', 'no_tail'])
def test_reject_inconsistent_inputs(sample, fault):
    spec, clock, trial, rows = sample
    end = trial['stm_result']
    if fault == 'hash':
        spec['sha256'] = '0'*64
    elif fault == 'boot':
        trial['stm_boot'] += 1
    elif fault == 'base':
        end['gd_base'] += 1
    elif fault == 'report':
        end['gd_reason'] = 'different'
    elif fault == 'phase':
        end['gd_phase'] = 4
    elif fault == 'one_axis':
        end['gd_last_r_pm'] = 0
    elif fault == 'missing_frame':
        rows.pop(35)
    elif fault == 'weak_fit':
        rows[60]['inliers'] = 1
    elif fault == 'power':
        rows[87]['power'] = 10
    elif fault == 'dark':
        for row in rows:
            row['red_a'] = 10
    elif fault == 'double':
        rows[55]['red_a'] = rows[55]['red_b'] = 0
    elif fault == 'asymmetric':
        rows[87]['red_a'] = 146
    elif fault == 'nan':
        rows[12]['power'] = 'nan'
    elif fault == 'clock':
        clock['presentation_gap_ticks']['40'] = 1
    elif fault == 'wrong_duration':
        for r in [end, *(e for e in trial['events'] if 'gd_reason' in e)]:
            r['gd_on'] -= 90
    elif fault == 'no_tail':
        for row in rows[87:]:
            row['red_a'] = row['red_b'] = 146
    with pytest.raises(ValueError):
        sync.align(*sample)


def test_simulated_faster_camera(sample):
    spec, clock, trial, rows = sample
    clock['timescale_hz'] = 2400
    clock['average_fps'] = 120
    for r in [trial['stm_result'], *(e for e in trial['events'] if 'gd_reason' in e)]:
        r['gd_on'] = r['gd_off'] - 500
    result, _ = sync.align(*sample)
    assert result['frame_ms'] == 8.33333 and result['indicator_ms'] == 500
    assert result['review_frames'] == [158,159]


def test_frame_map_depends_on_start_only():
    for result, _, rows in sync.replay(DATA, TRIALS):
        frames = list(sync.frame_times(result, rows))
        edge = result['off_pair'][1]
        last_bright = next(row for row in frames if row[1] == edge-1)
        assert last_bright[4] <= 0 <= last_bright[5]
        changed = dict(result, off_pair=[edge+1, edge+2], stm_off_ms=result['stm_off_ms']+5)
        remapped = list(sync.frame_times(changed, rows))
        assert [p[:4] for p in frames] == [p[:4] for p in remapped]
        assert frames[0][4] - remapped[0][4] == pytest.approx(5)
