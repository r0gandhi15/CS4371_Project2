# Monthly Neighbourhood Outlook — June (2022–2024)

_Source: Task 1 processed incident data (`neighbourhood_month.parquet`). LLM provider: groq (openai/gpt-oss-120b), retrieved 2026-12-05T23:12:49.438843+00:00._

## Traveler Summary

In June, the precincts with the highest reported incident averages include Precinct 75 (month avg 1505.67; persons avg 640.0 (42.51 %), property avg 557.67 (37.04 %)), Precinct 14 (1218.0; persons 325.0 (26.68 %), property 732.0 (60.1 %)), Precinct 44 (1160.67; persons 520.0 (44.8 %), property 438.0 (37.74 %)), Precinct 40 (1160.33; persons 483.0 (41.63 %), property 434.0 (37.4 %)) and Precinct 43 (1086.33; persons 453.33 (41.73 %), property 470.33 (43.3 %)). Among precincts showing the largest seasonal increase, Precinct 22 leads with a seasonal ratio 1.3 (month avg 35.0; persons 20.33 (58.1 %), property 10.0 (28.57 %)), followed by Precinct 6 (1.21; 629.0; persons 152.33 (24.22 %), property 426.33 (67.78 %)), Precinct 100 (1.21; 283.33; persons 123.33 (43.53 %), property 119.67 (42.24 %)), Precinct 7 (1.12; 520.33; persons 152.67 (29.34 %), property 305.33 (58.68 %)) and Precinct 78 (1.12; 426.67; persons 126.33 (29.61 %), property 251.0 (58.83 %)).

The precincts with the fewest reported incidents in June are Precinct 116 (month avg 2.33; seasonal ratio 0.26; persons 0.67 (28.57 %), property 1.0 (42.86 %)), Precinct 22 (35.0; 1.3; persons 20.33 (58.1 %), property 10.0 (28.57 %)), Precinct 76 (229.0; 1.01; persons 71.0 (31.0 %), property 111.67 (48.76 %)), Precinct 123 (250.33; 1.05; persons 94.67 (37.82 %), property 103.67 (41.41 %)) and Precinct 26 (255.67; 0.97; persons 97.67 (38.2 %), property 117.33 (45.89 %)).

## Selected Neighbourhoods (15 Rows)

| neighbourhood   |   month_avg |   all_months_avg |   city_share_pct |   seasonal_ratio |   persons_avg |   property_avg |   persons_pct |   property_pct | group                     |
|:----------------|------------:|-----------------:|-----------------:|-----------------:|--------------:|---------------:|--------------:|---------------:|:--------------------------|
| Precinct 75     |     1505.67 |          1439.47 |             3.12 |             1.05 |        640    |         557.67 |         42.51 |          37.04 | most_incidents            |
| Precinct 14     |     1218    |          1196.28 |             2.53 |             1.02 |        325    |         732    |         26.68 |          60.1  | most_incidents            |
| Precinct 44     |     1160.67 |          1127.5  |             2.41 |             1.03 |        520    |         438    |         44.8  |          37.74 | most_incidents            |
| Precinct 40     |     1160.33 |          1139.69 |             2.41 |             1.02 |        483    |         434    |         41.63 |          37.4  | most_incidents            |
| Precinct 43     |     1086.33 |          1057.67 |             2.25 |             1.03 |        453.33 |         470.33 |         41.73 |          43.3  | most_incidents            |
| Precinct 22     |       35    |            26.89 |             0.07 |             1.3  |         20.33 |          10    |         58.1  |          28.57 | largest_seasonal_increase |
| Precinct 6      |      629    |           521.75 |             1.3  |             1.21 |        152.33 |         426.33 |         24.22 |          67.78 | largest_seasonal_increase |
| Precinct 100    |      283.33 |           234.67 |             0.59 |             1.21 |        123.33 |         119.67 |         43.53 |          42.24 | largest_seasonal_increase |
| Precinct 7      |      520.33 |           464.92 |             1.08 |             1.12 |        152.67 |         305.33 |         29.34 |          58.68 | largest_seasonal_increase |
| Precinct 78     |      426.67 |           380.22 |             0.88 |             1.12 |        126.33 |         251    |         29.61 |          58.83 | largest_seasonal_increase |
| Precinct 116    |        2.33 |             9    |             0    |             0.26 |          0.67 |           1    |         28.57 |          42.86 | fewest_incidents          |
| Precinct 22     |       35    |            26.89 |             0.07 |             1.3  |         20.33 |          10    |         58.1  |          28.57 | fewest_incidents          |
| Precinct 76     |      229    |           226.06 |             0.47 |             1.01 |         71    |         111.67 |         31    |          48.76 | fewest_incidents          |
| Precinct 123    |      250.33 |           237.72 |             0.52 |             1.05 |         94.67 |         103.67 |         37.82 |          41.41 | fewest_incidents          |
| Precinct 26     |      255.67 |           263.11 |             0.53 |             0.97 |         97.67 |         117.33 |         38.2  |          45.89 | fewest_incidents          |
