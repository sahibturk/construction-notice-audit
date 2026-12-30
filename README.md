# Construction Notice Evidence Audit

A supervisor acknowledged extra work on 4 December. The contract named the owner as the notice recipient. By 10 December, the register shows a delivery reference and 8,000 in incurred costs, but no evidence of delivery to the owner.

This offline Python tool helps project controls teams decide which changes to escalate, which delivery records to retrieve and which costs still need approval. It checks notice evidence separately from commercial coverage.

## Run the synthetic example

Python 3.11–3.13 with the standard library.

```sh
git clone https://github.com/sahibturk/construction-notice-audit.git
cd construction-notice-audit
python audit.py sample.csv --as-of 2026-12-10
python -m unittest -v
```

Compare queue.csv with [the expected output](example.csv). The [five sample changes](sample.csv) reproduce the same snapshot on every run.

| Change | Review outcome | Uncovered cost |
|---|---|---:|
| C03 | Overdue, different recipient | 8,000 |
| C04 | Due today, missing proof reference | 3,000 |
| C05 | Six days left, no delivery logged | 2,000 |
| C02 | Documented one day late | 7,000 |
| C01 | Documented on the deadline | 0 |

The sample has 37,000 incurred and 17,000 approved. The uncovered total is 20,000 currency units. Each change contributes the positive part of incurred minus approved. Excess approval on one change cannot offset another.

## Bring a register

Export one snapshot in a single currency using the exact UTF-8 CSV header in sample.csv. Keep confidential records in the ignored private/ directory. Run **python audit.py private/register.csv --as-of 2026-12-10 -o private/review.csv** with your snapshot date. The command replaces the specified output.

- **change_id** must be unique ignoring case. Start with a letter or digit and use letters, digits, underscores, dots or hyphens.
- **trigger** is the contract-defined start date in YYYY-MM-DD. **notice_days** counts whole calendar days after it. Delivery on the due date qualifies. Negative days_left means the deadline has passed.
- **required_recipient** is the contractual role. **delivered_to** must match after trimming and ignoring case. **delivered_on** must fall between trigger and snapshot. **proof_ref** points to a delivery record. Leave missing evidence blank.
- **incurred** and **approved** are cumulative nonnegative amounts at the snapshot, with up to two decimals. Use zero for confirmed zero only. Supply historical balances when reviewing past dates.

The queue puts overdue evidence gaps first, followed by open gaps, late notices and timely records. Duplicate IDs and malformed amounts stop the run.

## Scope

[Procore's change order overview](https://www.procore.com/library/how-construction-change-orders-work) gives context for the documentation and approval workflow. Contract terms and sample amounts here are fictional. A reviewer must inspect the referenced document, notice wording, required service method and any extensions. The model assumes a single recipient and delivery record per change. It does not handle business days, determine entitlement or estimate actual losses. Code and synthetic examples are covered by the MIT license.
