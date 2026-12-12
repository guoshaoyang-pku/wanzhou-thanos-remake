"""Stream-copy four shots from the approved full DLAA film. No resampling or re-encode."""
from pathlib import Path
import json
import sys
from verify import HERE, QA, ROOT, sha, read

sys.path.insert(0, str(HERE / 'production'))
from context_clips import extract

if __name__ == '__main__':
    source = ROOT/'R10-full-look11-DLSS-4K60-HEVC.mp4'
    target = ROOT/'R10-look11-DLSS-highlights-4K60.mp4'
    digest = sha(source)
    assert read(HERE/'dlss/delivery.json')['output_sha256'] == digest
    receipt = extract(source, target, 5072, 5776)
    receipt['master_sha256'] = digest
    (QA/'excerpt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(receipt)
    recoil = extract(source,ROOT/'R10-look11-DLSS-recoil-4K60.mp4',4318,4538)
    recoil['master_sha256'] = digest
    (QA/'recoil-excerpt.json').write_text(json.dumps(recoil, indent=2)+'\n')
    print(recoil)
    combo = extract(source,ROOT/'R10-look11-DLSS-combo-4K60.mp4',5210,5598)
    combo['master_sha256'] = digest
    (QA/'combo-excerpt.json').write_text(json.dumps(combo, indent=2)+'\n')
    print(combo)
