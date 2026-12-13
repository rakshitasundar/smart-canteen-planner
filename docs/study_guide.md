# Study guide: explain your project
**One line:** it predicts demand for each dish and suggests how much to cook, to cut waste without running out too often.

1. **Why split by date?** In real life we predict the future from the past. A random split lets the model see the future.
2. **What is the baseline?** The average of the last four same weekdays. ML must beat it to be worth using.
3. **What is censoring?** If an item sells out, sales are only the minimum demand. We estimate the larger of units sold plus 10% (an assumption) and the usual level.
4. **Why Ridge, when Random Forest scored better on the test weeks?** We chose using training data only. Choosing by test score would be unfairly optimistic.
5. **How is the quantity chosen?** shortage cost / (shortage cost + waste cost), limited by shelf life.
6. **Why are stock-outs still frequent (32%)?** Cooking enough to avoid them would waste more under our cost values. A higher penalty lowers stock-outs and raises waste.
7. **Does it reduce waste?** Only slightly in simulation (2,203 to 2,017 units). The bigger gain is fewer missed sales.
8. **Why these penalties and shelf-life limits?** They are planning assumptions, to be agreed with the mentor. They are not food-safety rules.
9. **What is MAE?** The average size of the error in plates: 10.4 for the model, 14.5 for the baseline (synthetic test data).
10. **Biggest limitation?** The data is synthetic, so real results may be worse.

## Practise live changes (CP-5)
- Cost Simulator: raise the shortage penalty and say what happens to waste and shortage.
- Cost Simulator: set shelf life to 1 hour and explain the change.
- Run `python -m pytest -q` and explain two tests in `tests/test_requirements.py`.
