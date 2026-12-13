# Acceptance test evidence
| Case | What was done | Outcome | Screenshot |
|---|---|---|---|
| AT-01 | Opened Item Details for Tea | Sold-out rows are flagged and demand is estimated, not taken as sales; automated test passes | evidence/at01.png |
| AT-02 | College event, then Event cancelled | Total preparation fell from 1019 to 817 units | evidence/cancel.png |
| AT-03 | Raised the shortage penalty slider | Quantities and cost trade-off update | evidence/at03.png |
Full automated log: evidence/pytest_log.txt
