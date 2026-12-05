# Monthly Neighbourhood Outlook — April (2022–2024)

_Source: Task 1 processed incident data (`neighbourhood_month.parquet`). LLM provider: groq (openai/gpt-oss-120b), retrieved 2026-12-05T23:11:43.080413+00:00._

## Traveler Summary

In April, the precincts with the highest reported incident averages are Precinct 75 with a month‑average of 1419.33 incidents (562.0 persons and 562.0 property incidents, each 39.6 % of the total), Precinct 14 with 1159.0 incidents (291.33 persons 25.14 % and 716.33 property 61.81 %), and Precinct 44 with 1113.0 incidents (448.33 persons 40.28 % and 468.67 property 42.11 %). At the opposite end, the fewest reported incidents occur in Precinct 116 with a month‑average of 1.0 incident (0.33 persons 33.33 % and 0.33 property 33.33 %), followed by Precinct 22 with 28.0 incidents (14.33 persons 51.19 % and 11.0 property 39.29 %).  

The largest seasonal increase in April is seen in Precinct 26, where the seasonal ratio rises to 1.11, with a month‑average of 291.67 incidents (103.0 persons 35.31 % and 141.0 property 48.34 %). Other precincts showing notable seasonal growth include Precinct 69 (ratio 1.06, 400.33 incidents, 169.0 persons 42.21 % and 142.67 property 35.64 %) and Precinct 33 (ratio 1.04, 412.0 incidents, 137.0 persons 33.25 % and 212.0 property 51.46 %). These figures give travelers a sense of where reported incidents are more or fewer in April, along with the split between persons‑related and property‑related reports.

## Selected Neighbourhoods (15 Rows)

| neighbourhood   |   month_avg |   all_months_avg |   city_share_pct |   seasonal_ratio |   persons_avg |   property_avg |   persons_pct |   property_pct | group                     |
|:----------------|------------:|-----------------:|-----------------:|-----------------:|--------------:|---------------:|--------------:|---------------:|:--------------------------|
| Precinct 75     |     1419.33 |          1439.47 |             3.21 |             0.99 |        562    |         562    |         39.6  |          39.6  | most_incidents            |
| Precinct 14     |     1159    |          1196.28 |             2.62 |             0.97 |        291.33 |         716.33 |         25.14 |          61.81 | most_incidents            |
| Precinct 44     |     1113    |          1127.5  |             2.52 |             0.99 |        448.33 |         468.67 |         40.28 |          42.11 | most_incidents            |
| Precinct 40     |     1058    |          1139.69 |             2.39 |             0.93 |        457    |         394.67 |         43.19 |          37.3  | most_incidents            |
| Precinct 43     |      984    |          1057.67 |             2.23 |             0.93 |        408    |         419.33 |         41.46 |          42.62 | most_incidents            |
| Precinct 26     |      291.67 |           263.11 |             0.66 |             1.11 |        103    |         141    |         35.31 |          48.34 | largest_seasonal_increase |
| Precinct 69     |      400.33 |           376.22 |             0.91 |             1.06 |        169    |         142.67 |         42.21 |          35.64 | largest_seasonal_increase |
| Precinct 33     |      412    |           398    |             0.93 |             1.04 |        137    |         212    |         33.25 |          51.46 | largest_seasonal_increase |
| Precinct 22     |       28    |            26.89 |             0.06 |             1.04 |         14.33 |          11    |         51.19 |          39.29 | largest_seasonal_increase |
| Precinct 20     |      344.67 |           335.83 |             0.78 |             1.03 |         99.33 |         223    |         28.82 |          64.7  | largest_seasonal_increase |
| Precinct 116    |        1    |             9    |             0    |             0.11 |          0.33 |           0.33 |         33.33 |          33.33 | fewest_incidents          |
| Precinct 22     |       28    |            26.89 |             0.06 |             1.04 |         14.33 |          11    |         51.19 |          39.29 | fewest_incidents          |
| Precinct 100    |      219.33 |           234.67 |             0.5  |             0.93 |         86    |          98    |         39.21 |          44.68 | fewest_incidents          |
| Precinct 76     |      220.67 |           226.06 |             0.5  |             0.98 |         60.67 |         104    |         27.49 |          47.13 | fewest_incidents          |
| Precinct 123    |      236.67 |           237.72 |             0.54 |             1    |         81    |         101.67 |         34.23 |          42.96 | fewest_incidents          |
