import csv
import json
from collections import Counter

for name in ["e1_xgb", "calib_xgb"]:
    d = json.load(open(f"results/amazon/{name}.json"))
    print(name, "seeds", d["seeds"], "git", d["git_hash"][:8])
    for k, v in d["summary"].items():
        print(f"  {k}: {v['mean']:.4f} +/- {v['std']:.4f}")

rows = list(csv.DictReader(open("artifacts/amazon/scores.csv")))
print("rows", len(rows), dict(Counter((r["split"], r["band"]) for r in rows)))
