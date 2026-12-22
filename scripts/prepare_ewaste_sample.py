"""Prepare a small, documented single-object crop sample from E-Waste v1.

Source: Afrin and Azmi (2025), https://doi.org/10.17632/77383kmdnw.1,
CC BY 4.0. This tool does not download or redistribute the dataset.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile
from PIL import Image

EXPECTED_SHA256 = 'f73b30286225c208e98b34f81eb5ffef7baf79e883039d2087e8db53f6ee284e'
CLASSES = {5: 'metal', 10: 'paper', 11: 'plastic'}


def prepare(archive, root, manifest_path, split="train"):
    if split not in {"train", "valid", "test"}:
        raise ValueError("unsupported source split")
    archive, root, manifest_path = Path(archive).resolve(), Path(root).resolve(), Path(manifest_path).resolve()
    if archive == root or root in archive.parents or manifest_path == root or root in manifest_path.parents or manifest_path == archive:
        raise ValueError('archive, output and manifest must be separate')
    if root.exists() or manifest_path.exists():
        raise FileExistsError('output or manifest already exists')
    digest = hashlib.sha256()
    with archive.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    if digest.hexdigest() != EXPECTED_SHA256:
        raise ValueError('archive does not match the expected dataset version')
    selected, manifest = set(), []
    with zipfile.ZipFile(archive) as source:
        names = source.namelist()
        if len(set(names)) != len(names):
            raise ValueError('archive has duplicate member names')
        names = sorted(name for name in names if name.startswith(split + '/labels/') and name.endswith('.txt'))
        root.mkdir(parents=True, exist_ok=False)
        for name in names:
            info = source.getinfo(name)
            if info.file_size > 4096:
                continue
            lines = source.read(info).decode('utf-8').splitlines()
            if len(lines) != 1:
                continue
            fields = lines[0].split()
            if len(fields) != 5 or int(fields[0]) not in CLASSES:
                continue
            class_id = int(fields[0])
            stem = name.rsplit('/', 1)[1][:-4]
            if '_jpg.rf.' not in stem:
                continue
            group = stem.split('_jpg.rf.')[0]
            if not re.fullmatch(r'[A-Za-z0-9_-]+', group):
                raise ValueError('unsafe source filename')
            if group in selected:
                continue
            x, y, w, h = map(float, fields[1:])
            if not (0 <= x <= 1 and 0 <= y <= 1 and 0 < w <= 1 and 0 < h <= 1):
                raise ValueError('invalid annotation')
            image_name = split + '/images/' + stem + '.jpg'
            image_info = source.getinfo(image_name)
            if image_info.file_size > 5_000_000:
                raise ValueError('image exceeds size limit')
            with Image.open(io.BytesIO(source.read(image_info))) as image:
                image.load()
                width, height = image.size
                box = (max(0, int((x-w/2)*width)), max(0, int((y-h/2)*height)),
                       min(width, int((x+w/2)*width)), min(height, int((y+h/2)*height)))
                if box[2] <= box[0] or box[3] <= box[1]:
                    raise ValueError('empty crop')
                destination = root / CLASSES[class_id] / (group + '.png')
                destination.parent.mkdir(exist_ok=True)
                with destination.open('xb') as output:
                    image.convert('RGB').crop(box).save(output, format='PNG')
            selected.add(group)
            manifest.append({'source_image': image_name, 'source_label': name, 'group': group,
                             'class': CLASSES[class_id], 'box': box, 'crop': str(destination.relative_to(root)),
                             'sha256': hashlib.sha256(destination.read_bytes()).hexdigest()})
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open('x', encoding='utf-8') as output:
        json.dump(manifest, output, indent=2)
    return dict(Counter(item['class'] for item in manifest))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--split', choices=('train', 'valid', 'test'), default='train')
    args = parser.parse_args()
    print(json.dumps(prepare(args.archive, args.output, args.manifest, args.split), indent=2))

if __name__ == '__main__':
    main()
