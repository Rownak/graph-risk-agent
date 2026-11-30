"""Live check: one review-band user (calls Bedrock), one clear user (no LLM), one unknown ID."""

import csv

from user_graph_fraud_review_agent.cli import main

rows = list(csv.DictReader(open("artifacts/amazon/scores.csv")))
review = next(r["user_id"] for r in rows if r["band"] == "review" and r["split"] == "val")
clear = next(r["user_id"] for r in rows if r["band"] == "clear")
for uid in [review, clear, "10"]:
    print(f"--- score-case {uid}")
    print("exit code:", main([uid]))
