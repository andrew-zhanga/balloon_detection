import csv
import hashlib
import math
import random
import re
import shutil
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from .prepare_labels import convert_dataset

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'balloons'
STAGING = ROOT / 'data' / 'staging'
OUTPUT = ROOT / 'data' / 'prepared'
SPLITS = ('train', 'valid', 'test')
IMAGE_SUFFIXES = {'.jpg', '.jpeg', '.png'}


def validate_label(path):
    count = 0
    for line_number, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        values = list(map(float, line.split()))
        class_id, x, y, width, height = values

        if len(values) != 5 or not all(math.isfinite(v) for v in values):
            raise ValueError(f'{path}:{line_number}: expected five finite values')
        
        if class_id != 0 or not (0 <= x <= 1 and 0 <= y <= 1):
            raise ValueError(f'{path}:{line_number}: invalid class or center')
        
        if not (0 < width <= 1 and 0 < height <= 1):
            raise ValueError(f'{path}:{line_number}: invalid box size')
        
        if min(x-width/2, y-height/2) < -1e-6 or max(x+width/2, y+height/2) > 1+1e-6:
            raise ValueError(f'{path}:{line_number}: box extends beyond the image')
        
        count += 1

    return count


def video_family(source_id):
    match = re.match(r'^(\d+_c\d+s\d+)_', source_id, re.IGNORECASE)
    if match:
        return match.group(1).lower()
    if re.match(r'^frame[_-]?\d+', source_id, re.IGNORECASE):
        return 'frame-numbered-unknown-recording'
    return ''


def build_pairs():
    pairs = []
    for original_split in SPLITS:

        image_dir = RAW / original_split / 'images'
        original_label_dir = RAW / original_split / 'labels'
        converted_label_dir = STAGING / original_split / 'labels'

        images = []
        for file in image_dir.iterdir():
            extension = file.suffix.lower()

            if extension in IMAGE_SUFFIXES:
                images.append(file)
        images = sorted(images)

        stems = [image.stem for image in images]
        
        original_stems = {p.stem for p in original_label_dir.glob('*.txt')}
        converted_stems = {p.stem for p in converted_label_dir.glob('*.txt')}

        if len(stems) != len(set(stems)):
            raise ValueError(f'Multiple images share a label stem in {image_dir}')
        if set(stems) != original_stems or original_stems != converted_stems:
            raise ValueError(f'Image/label filename mismatch in {original_split}')
        
        for image in images:
            label = converted_label_dir / (image.stem + '.txt')
            source_id = image.stem.split('.rf.')[0]
            pairs.append({
                'original_split': original_split,
                'image': image,
                'label': label,
                'source_id': source_id,
                'image_sha256': hashlib.sha256(image.read_bytes()).hexdigest(),
                'video_family': video_family(source_id),
                'boxes': validate_label(label),
            })

    return pairs

#union find
def group_pairs(pairs):
    parent = list(range(len(pairs)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}

    for i, pair in enumerate(pairs):
        keys = [('source', pair['source_id']), ('hash', pair['image_sha256'])]
        if pair['video_family']:
            keys.append(('video', pair['video_family']))
        for key in keys:
            if key in seen:
                parent[find(i)] = find(seen[key])
            else:
                seen[key] = i

    groups = defaultdict(list)
    for i, pair in enumerate(pairs):
        pair['group_id'] = f'group_{find(i):05d}'
        groups[pair['group_id']].append(pair)

    return list(groups.values())


def assign_splits(groups, seed = 42):
    groups = list(groups)
    random.Random(seed).shuffle(groups)
    total = 0
    for group in groups:
        total += len(group)
    counts = Counter()

    for group in groups:
        if counts["train"] < 0.8 * total:
            split = "train"
        elif counts["valid"] < 0.1 * total:
            split = "valid"
        else:
            split = "test"

        for pair in group:
            pair['split'] = split

        counts[split] += len(group)

    if (counts["train"] == 0 or counts["valid"] == 0 or counts["test"] == 0):
        raise ValueError("Not enough to populate all splits")

    return dict(counts)


def verify_no_overlap(pairs):
    for field in ('group_id', 'source_id', 'image_sha256', 'video_family'):
        assignments = defaultdict(set)

        for pair in pairs:
            if pair[field]:
                assignments[pair[field]].add(pair['split'])

        for splits in assignments.values():
            if len(splits) > 1:
                raise ValueError(f"Overlap in {field}")


def write_dataset(pairs, counts):
    with tempfile.TemporaryDirectory(prefix='.prepared-build-', dir=ROOT/'data') as temporary:
        build = Path(temporary)

        for split in SPLITS:
            (build / split / 'images').mkdir(parents=True)
            (build / split / 'labels').mkdir()
            
        data_records = []
        for index, pair in enumerate(pairs):
            stem = f'image_{index:05d}'
            image_rel = Path(pair['split']) / 'images' / (stem + pair['image'].suffix.lower())
            label_rel = Path(pair['split']) / 'labels' / (stem + '.txt')
            shutil.copy2(pair['image'], build/image_rel)
            shutil.copy2(pair['label'], build/label_rel)

            data_records.append({
                'split': pair['split'], 'group_id': pair['group_id'],
                'source_id': pair['source_id'], 'video_family': pair['video_family'],
                'image_sha256': pair['image_sha256'],
                'original_image': str(pair['image'].relative_to(ROOT)),
                'staged_label': str(pair['label'].relative_to(ROOT)),
                'prepared_image': str(image_rel), 'prepared_label': str(label_rel),
                'balloon_boxes': pair['boxes'],
            })

        with (build/'data_records.csv').open('w', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=list(data_records[0]))
            writer.writeheader()
            writer.writerows(data_records)
        (build/'data.yaml').write_text(
            f'path: {OUTPUT}\ntrain: train/images\nval: valid/images\ntest: test/images\nnc: 1\nnames:\n  0: balloon\n'
        )

        for split in SPLITS:
            image_stems = {p.stem for p in (build/split/'images').iterdir()}
            label_stems = {p.stem for p in (build/split/'labels').iterdir()}
            assert image_stems == label_stems and len(image_stems) == counts[split]
        shutil.copy2(RAW/'README.dataset.txt', build/'README.dataset.txt')
        shutil.copy2(RAW/'README.roboflow.txt', build/'README.roboflow.txt')
        build.rename(OUTPUT)

    print(f'Dataset saved to {OUTPUT}')


def main():
    if OUTPUT.exists():
        raise SystemExit(f'{OUTPUT} already exists')

    for split in SPLITS:
        convert_dataset(RAW/split/'labels', STAGING/split/'labels')

    pairs = build_pairs()
    groups = group_pairs(pairs)
    counts = assign_splits(groups)
    verify_no_overlap(pairs)
    write_dataset(pairs, counts)


if __name__ == '__main__':
    main()