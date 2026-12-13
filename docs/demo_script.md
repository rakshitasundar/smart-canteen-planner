# 3-5 minute demo
1. **Problem** (20s): waste against stock-outs. Say clearly that the data is synthetic.
2. **Login and Dashboard** (30s).
3. **Data and Ledger** (30s): reconciliation rule, upload a bad row, closure days.
4. **Insights** (30s): sold-out days hide demand (AT-01).
5. **Model Evaluation** (60s): time split, baseline against model, why Ridge was chosen, errors.
6. **Forecast and Plan** (60s): choose College event, then switch Event cancelled (AT-02). Override and save.
7. **Cost Simulator** (60s): move the penalty slider (AT-03) and shelf life (CP-5).
8. **History and limits** (20s).

## Questions to practise
- Why not a random train/test split? It would let the model learn from the future.
- What is censoring? Sold units are only the minimum demand when an item runs out.
- Why can the best test model differ from the selected one? Selection uses training data only.
- What does the 80% range mean? Based on past errors, about 8 in 10 outcomes should fall inside it.
