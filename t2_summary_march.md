# Monthly Neighbourhood Outlook — March (2022–2024)

_Source: Task 1 processed incident data (`neighbourhood_month.parquet`). LLM provider: groq (openai/gpt-oss-120b), retrieved 2026-12-05T23:56:02.166280+00:00._

## Traveler Summary

In March, the precincts with the highest reported incidents were Precinct 75 (month average 1449.0, persons average 571.0 (39.41 %), property average 573.67 (39.59 %)), Precinct 14 (month average 1175.0, persons average 302.33 (25.73 %), property average 666.33 (56.71 %)), Precinct 40 (month average 1130.67, persons average 458.33 (40.54 %), property average 430.0 (38.03 %)), Precinct 44 (month average 1114.33, persons average 458.33 (41.13 %), property average 444.67 (39.90 %)) and Precinct 43 (month average 1068.0, persons average 434.67 (40.70 %), property average 448.33 (41.98 %)). These areas together account for the largest share of city‑wide incidents, with city‑share percentages ranging from 2.37 % to 3.21 %.

The precincts showing the largest seasonal increase were Precinct 33 (seasonal ratio 1.13, month average 448.0, persons average 150.0 (33.48 %), property average 225.33 (50.30 %)), Precinct 71 (seasonal ratio 1.06, month average 559.0, persons average 225.33 (40.31 %), property average 228.33 (40.85 %)), Precinct 69 (seasonal ratio 1.06, month average 397.33, persons average 162.33 (40.86 %), property average 140.67 (35.40 %)), Precinct 42 (seasonal ratio 1.05, month average 872.67, persons average 417.0 (47.78 %), property average 311.67 (35.71 %)) and Precinct 9 (seasonal ratio 1.05, month average 515.67, persons average 157.0 (30.45 %), property average 311.67 (60.44 %)). The precincts with the fewest reported incidents were Precinct 116 (month average 2.0, persons average 1.33 (66.67 %), property average 0.67 (33.33 %)), Precinct 22 (month average 21.67, persons average 10.67 (49.23 %), property average 8.67 (40.00 %)), Precinct 76 (month average 219.67, persons average 69.67 (31.71 %), property average 103.67 (47.19 %)), Precinct 100 (month average 223.33, persons average 85.33 (38.21 %), property average 106.0 (47.46 %)) and Precinct 123 (month average 242.67, persons average 74.0 (30.49 %), property average 105.33 (43.41 %)).

## Selected Neighbourhoods (15 Rows)

| neighbourhood   |   month_avg |   all_months_avg |   city_share_pct |   seasonal_ratio |   persons_avg |   property_avg |   persons_pct |   property_pct | group                     |
|:----------------|------------:|-----------------:|-----------------:|-----------------:|--------------:|---------------:|--------------:|---------------:|:--------------------------|
| Precinct 75     |     1449    |          1439.47 |             3.21 |             1.01 |        571    |         573.67 |         39.41 |          39.59 | most_incidents            |
| Precinct 14     |     1175    |          1196.28 |             2.6  |             0.98 |        302.33 |         666.33 |         25.73 |          56.71 | most_incidents            |
| Precinct 40     |     1130.67 |          1139.69 |             2.5  |             0.99 |        458.33 |         430    |         40.54 |          38.03 | most_incidents            |
| Precinct 44     |     1114.33 |          1127.5  |             2.47 |             0.99 |        458.33 |         444.67 |         41.13 |          39.9  | most_incidents            |
| Precinct 43     |     1068    |          1057.67 |             2.37 |             1.01 |        434.67 |         448.33 |         40.7  |          41.98 | most_incidents            |
| Precinct 33     |      448    |           398    |             0.99 |             1.13 |        150    |         225.33 |         33.48 |          50.3  | largest_seasonal_increase |
| Precinct 71     |      559    |           526.33 |             1.24 |             1.06 |        225.33 |         228.33 |         40.31 |          40.85 | largest_seasonal_increase |
| Precinct 69     |      397.33 |           376.22 |             0.88 |             1.06 |        162.33 |         140.67 |         40.86 |          35.4  | largest_seasonal_increase |
| Precinct 42     |      872.67 |           827.28 |             1.93 |             1.05 |        417    |         311.67 |         47.78 |          35.71 | largest_seasonal_increase |
| Precinct 9      |      515.67 |           493.22 |             1.14 |             1.05 |        157    |         311.67 |         30.45 |          60.44 | largest_seasonal_increase |
| Precinct 116    |        2    |             9    |             0    |             0.22 |          1.33 |           0.67 |         66.67 |          33.33 | fewest_incidents          |
| Precinct 22     |       21.67 |            26.89 |             0.05 |             0.81 |         10.67 |           8.67 |         49.23 |          40    | fewest_incidents          |
| Precinct 76     |      219.67 |           226.06 |             0.49 |             0.97 |         69.67 |         103.67 |         31.71 |          47.19 | fewest_incidents          |
| Precinct 100    |      223.33 |           234.67 |             0.49 |             0.95 |         85.33 |         106    |         38.21 |          47.46 | fewest_incidents          |
| Precinct 123    |      242.67 |           237.72 |             0.54 |             1.02 |         74    |         105.33 |         30.49 |          43.41 | fewest_incidents          |
