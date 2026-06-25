#!/usr/bin/env python3
"""
Convert sample_candidates.json (pretty-printed JSON array) to JSONL for testing.
"""
import json
import sys

input_path = sys.argv[1] if len(sys.argv) > 1 else "sample_candidates.json"
output_path = sys.argv[2] if len(sys.argv) > 2 else "sample_candidates.jsonl"

with open(input_path, "r") as f:
    candidates = json.load(f)

with open(output_path, "w") as f:
    for candidate in candidates:
        f.write(json.dumps(candidate) + "\n")

print(f"Converted {len(candidates)} candidates from {input_path} to {output_path}")
