"""Stream-copy four shots from the approved full DLAA film. No resampling or re-encode."""
from pathlib import Path
import json
import sys
from verify import HERE, QA, ROOT, sha, read

sys.path.insert(0, str(HERE / 'production'))
from context_clips import extract

if __name__ == '__main__':
    source = ROOT/'R10-full-look10-DLSS-4K60-HEVC.mp4'
    target = ROOT/'R10-look10-DLSS-highlights-4K60.mp4'
    digest = sha(source)
    assert read(HERE/'dlss/revision/delivery.json')['output_sha256'] == digest
    receipt = extract(source, target, 5072, 5776)
    receipt['master_sha256'] = digest
    (QA/'excerpt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(receipt)
