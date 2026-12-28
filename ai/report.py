"""Report mechanical checks only. Review wording and intent separately."""
import json
from pathlib import Path
from statistics import median

for name in ('Qwen3-1.7B', 'gemma-3-4b-it'):
    rows = json.loads(Path(__file__).with_name(name + '.json').read_text(encoding='utf8'))
    assert len(rows) == 9
    print(name, max(r['peak_mib'] for r in rows), 'MiB peak allocated')
    for lang in ('English', 'Hindi', 'Kannada'):
        group = [r for r in rows if r['language'] == lang]
        print(lang, median(r['seconds'] for r in group), 's median',
              sum(r['tokens'] == 64 for r in group), 'at token cap',
              sum(r['short'] for r in group), 'under 20 words')
