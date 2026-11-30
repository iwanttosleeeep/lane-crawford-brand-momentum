"""Independent eight-image OCR rerun with D's declared preprocessing; numeric evidence only."""
import hashlib
import argparse
import importlib.metadata
import json
import platform
import re
import unicodedata
from pathlib import Path

import easyocr
import cv2
import numpy as np
import pandas as pd
import torch
from PIL import Image


def normalise(value):
    decomposed = unicodedata.normalize('NFKD', value).casefold()
    plain = ''.join(c for c in decomposed if not unicodedata.combining(c))
    return ' '.join(re.findall('[a-z0-9]+', plain))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--images-root', type=Path, required=True)
    parser.add_argument('--cache', type=Path, default=Path('.model-cache/review-easyocr'))
    parser.add_argument('--output', type=Path, default=Path('reviews/C_reviews_D_ocr_checks.json'))
    args = parser.parse_args()
    torch.set_num_threads(8)
    root = args.images_root
    source = Path('outputs/images')
    sample = pd.read_csv(source / 'sample_manifest.csv').set_index('image_id')
    saved = pd.read_parquet(source / 'ocr_features.parquet').set_index('image_id')
    names = pd.read_csv('brands.csv').set_index('slug')['brand_name'].to_dict()
    run = json.loads((source / 'ocr_run.json').read_text())
    cache = args.cache
    for model in ['detector', 'recognizer']:
        path = cache / run[model]['file']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == run[model]['sha256']
    reader = easyocr.Reader(['en'], gpu=False, model_storage_directory=str(cache),
                            user_network_directory=str(cache), download_enabled=False, verbose=False)
    joined = sample.join(saved)
    chosen = [joined.loc[joined.ocr_has_text == 0].index[0]]
    for slug in ['aesop', 'bang-olufsen', 'jo-malone-london', 'nothing', 'oura', 'jellycat', 'fortnum-mason']:
        candidates = joined.loc[joined.slug == slug]
        mentions = candidates.loc[candidates.ocr_has_brand_mention == 1]
        chosen.append(mentions.index[0] if len(mentions) else candidates.ocr_n_regions.idxmax())
    assert len(set(chosen)) == 8
    rows = []
    for image_id in chosen:
        with Image.open(root / image_id) as image:
            rgb = np.asarray(image.convert('RGB')).copy()
        # Use the separately documented RGB detector and RGB2GRAY recognizer inputs.
        # Public readtext(ndarray) assumes BGR and would use different grey pixels.
        horizontal, free = reader.detect(rgb, **run['detect'])
        grey = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        regions = reader.recognize(grey, horizontal_list=horizontal[0], free_list=free[0],
                                   **run['recognize'])
        kept = [(box, text, confidence) for box, text, confidence in regions
                if confidence >= 0.30 and any(character.isalnum() for character in text)]
        phrase = normalise(' '.join(text for _, text, _ in kept))
        slug = sample.at[image_id, 'slug']
        brand = normalise(names[slug])
        total_area = 0.0
        for box, _, _ in kept:
            polygon = np.asarray(box, dtype=float)
            total_area += abs(np.dot(polygon[:, 0], np.roll(polygon[:, 1], -1))
                              - np.dot(polygon[:, 1], np.roll(polygon[:, 0], -1))) / 2
        fresh = dict(ocr_has_text=int(bool(kept)), ocr_n_regions=len(kept),
                     ocr_n_chars=sum(len(re.sub(r'\s+', '', text)) for _, text, _ in kept),
                     ocr_has_brand_mention=int(bool(brand) and f' {brand} ' in f' {phrase} '),
                     ocr_n_regions_all=len(regions),
                     ocr_text_area_share=min(1.0, total_area / (rgb.shape[0] * rgb.shape[1])))
        difference = {key: float(fresh[key] - saved.at[image_id, key]) for key in fresh}
        exact_integer_match = all(difference[key] == 0 for key in fresh if key != 'ocr_text_area_share')
        rows.append(dict(image_id=image_id, slug=slug, saved={key: float(saved.at[image_id, key]) for key in fresh},
                         recomputed=fresh, differences=difference, integer_features_match=exact_integer_match,
                         all_features_match_at_1e_6=all(abs(value) < 1e-6 for value in difference.values())))
        print(image_id, 'integer match', exact_integer_match, flush=True)
    report = dict(method='Independent Reader.detect(RGB) plus Reader.recognize(RGB2GRAY), no imports from D implementation',
                  python=platform.python_version(),
                  versions={name: importlib.metadata.version(name) for name in
                            ['easyocr', 'torch', 'torchvision', 'opencv-python-headless', 'numpy', 'Pillow']},
                  weights_match_D_sha256=True, images_checked=len(rows),
                  integer_features_matching=sum(row['integer_features_match'] for row in rows),
                  all_features_matching_at_1e_6=sum(row['all_features_match_at_1e_6'] for row in rows),
                  max_absolute_feature_difference=max(abs(value) for row in rows for value in row['differences'].values()),
                  records=rows)
    args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: value for key, value in report.items() if key != 'records'}, indent=2))


if __name__ == '__main__':
    main()
