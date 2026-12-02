"""What-if run: lift the reference-age limit for the ceiling check only.

NPPA's newest published consolidated ceiling list is dated 30 Sep 2020, so the product
(correctly) shows "review" for every ceiling flag on a 2026 bill. This script asks:
how well would the ceiling check do if the list were current? It patches the limit in
memory for this run only; the product code and the committed results are untouched.

    python -m eval.sensitivity_ceiling --set full --out eval/results/ceiling_what_if.md
"""

from pipeline.rules import ceiling_price

ceiling_price.MAX_REFERENCE_AGE_DAYS = 10**6

from eval.run_eval import main

if __name__ == "__main__":
    main()
