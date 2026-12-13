# T1: Use case (one page)
**Problem:** how much of each menu item should a campus canteen prepare to reduce waste without frequent stock-outs?
**Decision user:** canteen manager. **Other stakeholders:** kitchen staff, students, college administration.
**Input:** daily item log, item cost sheet, planned date, day type, event, weather.
**Target:** demand (units) per item for the next service. Sold-out days are censored.
**Output:** forecast, 80% range, preparation quantity, kitchen note.
**Success measures:** MAE/WAPE lower than the rolling baseline; simulated waste + lost-sales cost lower.
**Exclusions:** food-safety judgements, automatic ordering, customer personal data.
