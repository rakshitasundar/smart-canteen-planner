# Data and source manifest
| File | Source | Status |
|---|---|---|
| data/canteen_log_synthetic.csv | generate_data.py, seed 505 | SYNTHETIC, 1 Jun to 30 Nov 2026, 8 items |
| data/items.csv | Example assumptions | Replace with mentor-assigned items and costs |
| data/hidden_true_demand.csv | generate_data.py | Simulation check only, never used for training |
| data/observed_spot_counts.csv | To be recorded by the student | TODO: 2 days (export from Spot Counts page) |

**Permission statement:** the synthetic data was generated for this project and describes no real person or canteen.
TODO: state who permitted your spot counts.

**Generator assumptions:** closed Sundays and listed holidays; weekday, exam, event and rain effects; random noise;
the simulated manager prepares a recent average plus a 4 to 30% buffer. The model's success on this data partly
reflects that the generator has clear patterns. Real performance may be worse.
Raw files are never edited by the app.
