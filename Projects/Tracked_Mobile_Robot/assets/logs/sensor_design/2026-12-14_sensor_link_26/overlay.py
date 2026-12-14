"""Synthetic exclusion for SENSOR-LINK-26 only. No surveyed cliff position."""
from pathlib import Path
import numpy as np
from PIL import Image
import yaml

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent/'2026-12-14_sensor_link_19/run02/grid/room.yaml'
ROOM = HERE/'planning_only/room.yaml'
BLOCK_ROWS = 20  # Test the bottom 1 m of the grid as a no-go strip, across all x.
SOURCE_META = yaml.safe_load(SOURCE.read_text())
ORIGINAL = np.asarray(Image.open(SOURCE.parent/SOURCE_META['image']))[::-1].copy()
EXPECTED = ORIGINAL.copy()
EXPECTED[:BLOCK_ROWS, :] = 0
META = dict(SOURCE_META, image='room.pgm')

if __name__ == '__main__':
    ROOM.parent.mkdir(exist_ok=True)
    Image.fromarray(EXPECTED[::-1]).save(ROOM.parent/META['image'])
    ROOM.write_text('# PC planning test only. Shoe cabinet edge NOT surveyed.\n' +
                    yaml.safe_dump(META, sort_keys=False))
