#!/usr/bin/env bash
# Restore the staged demo state: corpus, config, empty index.
set -e
cd "$(dirname "$0")"
rm -rf corpus config && cp -r .seed/corpus corpus && cp -r .seed/config config
rm -rf index && mkdir index
rm -f RESULTS.md
echo "✓ reset — corpus and config restored, index cleared. Run: python -m pytest tests/test_core.py -q"
