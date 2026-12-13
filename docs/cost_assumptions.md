# Cost assumption sheet
- Overage cost per unit = unit_cost. Leftovers are never carried to the next service.
- Underage cost per unit = (price - unit_cost) + shortage_penalty.
- Service level = underage / (underage + overage), capped by shelf life:
  up to 1 h: 70%, up to 2 h: 75%, up to 4 h: 85%, longer: 90%.
- The caps and penalties are planning assumptions chosen for this project, not food-safety standards.
  Penalties were raised from a first draft because it sold out on about 43% of item-days.
- Item values are in data/items.csv. Agree them with your mentor.

## Change log
- Sold-out estimate now adds at least 10% above units sold (AT-01). Earlier runs could equal sales. All results were re-measured; see experiment_log.csv.
