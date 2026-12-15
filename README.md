# Waybill Receiving Discrepancy Receipt

Independent portfolio prototype inspired by [Waybill’s procurement-to-stock workflow](https://www.ycombinator.com/companies/waybill). Not a Waybill integration or claim of a missing product capability. All data is fictional.

Run with Python 3.9+ and no packages:

```sh
python3 receipt.py demo.json
python3 -m unittest -v
```

A single synthetic PO expects 100 binder clips and 20 label packs. Two distinct clip receipts count 90, not 150: a retry of the first dock record is ignored. The 20 label packs match, and 5 unexpected rolls of tape require review. Result: HOLD.

Input: a PO ID, an object of expected quantities by SKU, and a list of receiving records with an ID, SKU and positive whole-unit quantity. Each ID refers to one immutable line event. Exact retries count once; conflicting versions of that ID are all excluded, and every affected SKU goes to REVIEW.

Exit codes: 0 all lines match, 1 valid input with an open line or discrepancy, 2 input error. This is a stateless preflight: no network, writes, stock updates, invoice approvals, substitutions, units of measure, or correction workflows. Resolve conflicts in the source ledger before making inventory changes.
