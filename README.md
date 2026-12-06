# CS 4371 - Group Project 2

City: New York City

## Group Members

- Roma
- Megan
- Julianna Dino

## 1. What is in this project

| Task | What it does | Main code | Output files |
|---|---|---|---|
| 1 | Download, clean and summarise incident reports with Spark | `task1_downloader.py`, `raw_to_parquet.py`, `clean_incidents.py`, `summarise_incidents.py`, `categories.py`, `spark_session.py` | `neighbourhood_month.parquet`, `t1_summary.txt`, `t1_category_mapping.csv` |
| 2 | Monthly neighbourhood outlook, with an LLM summary that is number-checked | `task2_Neighbourhood.py`, `llm_handler.py`, `grounding.py`, and `assistant.py` | `t2_outlook_<month>.csv`, `t2_summary_<month>.md` |
| 3 | Compare LLM crime-level claims with the real data | `task3.py`, `llm_handler.py` | `t3_llm_answers.json`, `t3_comparison.csv`, `t3_metrics.txt` |
| 4 | Hotel search, cheapest option, nearby alternatives | `t4_hotels.py`, `xotelo.py`, `geo.py` | `t4_hotels.csv`, `t4_nearby.csv` |
| 5 | Natural-language assistant in a Streamlit web app | `assistant.py`, `app.py` | `t5_transcripts.md` |
| 6 | Best month to visit | `task6.py` | `t6_best_months.csv` |
| 7 | Evaluation of the whole system | `t7_run.py`, `t7_adapter.py`, `t7_testset.json` | `t7_evaluation.csv`, `t7_summary.md` |
| 8 | Places to visit and best neighbourhoods | `task8.py`, `geo.py`, `llm_handler.py`, `grounding.py` | `t8_attractions_<month>.csv`, `t8_neighbourhoods_<month>.csv`, `t8_summary_<month>.md` (March and July) |

The report (PDF, including the AI use appendix) and the `ai_transcripts` folder are in the
ZIP next to this file.

---

## 2. Requirements

- **Python 3.11** (we used a conda environment named `safestay`)
- **Java 17 or 21** (needed by Spark). Check with `java -version`.
- Python packages:

```bash
pip install pyspark requests pandas pyarrow streamlit
pip install google-genai
```

### Extra setup on Windows (Spark)

Spark needs two small helper files to read and write local files on Windows.

1. Create `C:\hadoop\bin`.
2. Put `winutils.exe` and `hadoop.dll` for Hadoop 3.3.x in it (we used the 3.3.5 files from the
   `cdarlint/winutils` repository on GitHub).

`spark_session.py` sets `HADOOP_HOME`, `PYSPARK_PYTHON` and `SPARK_LOCAL_IP=127.0.0.1` itself,
so no system-wide settings are needed. The `127.0.0.1` setting avoids a Spark error that
happens when the computer's name contains an underscore. On Mac or Linux, no extra setup is
needed.

Harmless messages you may see when Spark exits on Windows: `WARN Shell: Did not find
winutils.exe`, `ERROR: The process "..." not found`, and `SUCCESS: The process with PID ...
has been terminated`.

---

## 3. API keys (environment variables)

All keys are read from environment variables. No key is stored in the code, the cache or this
repository, and the app never asks for a key on screen. `.env.example` lists the names with
empty values.

| Variable | Used for | Where to get it (free) |
|---|---|---|
| `SOCRATA_APP_TOKEN` | Task 1 download (avoids throttling) | data.cityofnewyork.us: sign up, then Developer Settings, Create New App Token |
| `GROQ_API_KEY` | Main LLM (Tasks 2, 3, 5, 7, 8) | console.groq.com |
| `OPENROUTER_API_KEY` | Backup LLM, optional | openrouter.ai |
| `GEMINI_API_KEY` | Task 3 second model (Google Gemini Flash) | Google AI Studio |
| `SAFESTAY_CITY` | Optional, defaults to `New York` | – |

Set them in the same terminal window you run the code from (a variable set this way only lasts
for that window).

Windows PowerShell:

```powershell
$env:SOCRATA_APP_TOKEN="..."
$env:GROQ_API_KEY="..."
$env:GEMINI_API_KEY="..."
```

Mac or Linux:

```bash
export SOCRATA_APP_TOKEN=...
export GROQ_API_KEY=...
export GEMINI_API_KEY=...
```

Xotelo (hotel prices) and the Overpass API (OpenStreetMap) need no key.

---

## 4. Running the project

Run all commands from the project folder, with the environment active
(`conda activate safestay`).

### Task 1: incident data pipeline (Spark)

```powershell
python task1_downloader.py      # downloads 36 monthly queries into cache/incidents/ (needs SOCRATA_APP_TOKEN)
python raw_to_parquet.py        # writes data/raw_incidents.parquet
python clean_incidents.py       # cleans, writes data/clean_incidents.parquet and t1_summary.txt
python summarise_incidents.py   # classifies, writes neighbourhood_month.parquet and t1_category_mapping.csv
```

The download takes several minutes and can be restarted: pages already saved are skipped.
The offence-to-category mapping is in `categories.py`. The raw incident data is not included in
the ZIP.

### Task 2: monthly neighbourhood outlook

```powershell
python task2_Neighbourhood.py
```

Reads `neighbourhood_month.parquet` and uses `GROQ_API_KEY` (via `llm_handler.py` and
`grounding.py`) to produce `t2_outlook_<month>.csv` and `t2_summary_<month>.md` with automated
number verification. The assistant also computes the outlook for any month on demand.

### Task 3: LLM claims versus the data

```powershell
python task3.py
```

Needs `GROQ_API_KEY` and `GEMINI_API_KEY` (via the `google-genai` SDK). Queries both models
without data and with Task 1 monthly averages, caches replies in `cache/task3/`, and writes
`t3_llm_answers.json`, `t3_comparison.csv`, and `t3_metrics.txt`.

### Task 4: hotel search

```powershell
python t4_hotels.py --check-in 2027-03-12 --nights 2 --guests 2 --budget 250 --hotels 80
```

| Option | Meaning |
|---|---|
| `--check-in` | Future date, within about 11 months (hotel prices exist only for bookable dates) |
| `--nights`, `--guests`, `--budget` | Stay length, guests, maximum price per night in USD |
| `--hotels` | How many hotels to price (use 20 for a quick live demo) |
| `--nearby "name"` | Hotel (name fragment) for the nearby-alternatives list; repeat the option for more hotels |
| `--offline` | Use only saved responses, without calling the API |

It prints the cheapest hotel within budget and the cheapest one that is not in a top-5 precinct
for that month, and writes `t4_hotels.csv` and `t4_nearby.csv`. The precinct boundaries are read
from `cache/boundaries/precincts.geojson` (NYC Open Data, dataset `y76i-bdw7`; see the first
lines of `geo.py` for the download command).

If the hotel API is down, the system says so and uses the saved prices, labelled with their age.

### Task 5: the web app

```powershell
streamlit run app.py
```

It opens at http://localhost:8501 with two pages:

- **Chat:** type a request such as "I am going to New York for three nights from 12 March 2027
  with a budget of $250 a night." The assistant asks a follow-up when something is missing and
  declines requests about other cities or topics.
- **Map:** choose a month and a nightly budget to see hotels and attractions in different
  colours, with the top 10 places and top 5 neighbourhoods below. The map credits OpenStreetMap.

Every answer shows its sources and when hotel prices were retrieved (live, or cached with
their age). Run the app locally only. Do not deploy it, because it uses your API keys.

### Task 6: best month to visit

```powershell
python task6.py
```

Reads `city_temperature.csv` (from Homework 2 and 4, placed in the project folder) and
`neighbourhood_month.parquet`, ranks all 12 months using our temperature-and-incident scoring
rule, and writes `t6_best_months.csv`.

### Task 7: evaluation

```powershell
python t7_run.py
```

It sends the 24 requests in `t7_testset.json` to the assistant (needs `GROQ_API_KEY`) and writes
`t7_evaluation.csv` and `t7_summary.md`. The hand-written labels were fixed before the first
successful run. Delete `cache/llm/` first to measure time and call counts on a cold cache.

### Task 8: places to visit

```powershell
python task8.py
```

Queries the OpenStreetMap Overpass API once and saves the raw response with its timestamp to
`cache/task8/attractions.json`; subsequent runs reuse the cached file instead of calling
Overpass again. Combines attractions with Task 2 incident averages, Task 4 hotels, and `geo.py`
(ray-casting + haversine), generates number-checked LLM summaries (needs `GROQ_API_KEY`), and
writes `t8_attractions_<month>.csv`, `t8_neighbourhoods_<month>.csv`, and
`t8_summary_<month>.md`. Results are provided for **March and July**.

---

## 5. Caching and rate limits

Every API response is saved to disk with the time it was retrieved, and later runs reuse it.

| Folder | Contents |
|---|---|
| `cache/incidents/` | Socrata pages (JSON) and `.meta.json` files with the retrieval time and URL |
| `cache/xotelo/` | Hotel list and rate responses |
| `cache/boundaries/` | Precinct boundaries (GeoJSON) |
| `cache/llm/` | LLM requests and replies |
| `cache/task3/` | Task 3 Groq and Gemini grounded/ungrounded JSON responses |
| `cache/task8/` | OpenStreetMap Overpass API response (`attractions.json`) |

Calls to the same service are at least one second apart. If a free service blocks us (for
example Groq returns HTTP 429), wait a minute and rerun: successful calls are cached and only
the failed ones are repeated.

---

## 6. Folder layout

```
app.py                    Streamlit web app (Task 5)
assistant.py              request parsing, task routing, number check, LLM client
llm_handler.py            shared LLM client with cache and throttling
grounding.py              automated number-grounding verification
spark_session.py          shared Spark setup (Windows fixes)
task1_downloader.py       Task 1 ingest
raw_to_parquet.py         Task 1 raw Parquet
clean_incidents.py        Task 1 cleaning
summarise_incidents.py    Task 1 classify and summarise
categories.py             offence-to-category mapping
task2_Neighbourhood.py    Task 2 monthly neighbourhood outlook
task3.py                  Task 3 LLM vs. real data comparison
t4_hotels.py              Task 4 main program
xotelo.py                 hotel API client with cache, throttle, fallback
geo.py                    haversine and ray-casting point-in-polygon
task6.py                  Task 6 best month to visit
t7_run.py, t7_adapter.py, t7_testset.json     Task 7 evaluation
task8.py                  Task 8 attractions and best neighbourhoods
city_temperature.csv      temperature dataset from Homework 2 and 4
cache/                    saved API responses
t1_* t2_* ... t8_*        output files for each task
report.pdf                report with AI use appendix
ai_transcripts/           full AI chat transcripts (one PDF per chat)
.env.example              environment variable names, empty values
```

---

## 7. Notes for the TAs (live demo)

- Clone the code, add the `cache/` folder and your API keys, then run `streamlit run app.py`.
- Hotel prices in `t4_hotels.csv` were retrieved on **2 December 2026** for check-in
  **12 March 2027** (2 nights, 2 guests). A search for other dates calls the live API and may
  take about a minute for 80 hotels (use `--hotels 20` for a faster demo). The same request
  repeated is answered from the cache.
- The places-to-visit data (Task 8) exists for **March and July**. For another month the
  assistant does not have its own results.
- If a service is down, run the same steps from the cache. Cached prices are labelled with
  their age.

---

## 8. Data sources and terms of use

| Data | Source |
|---|---|
| Incident reports | NYC Open Data, NYPD Complaint Data Historic (`qgea-i56i`), Socrata API |
| Precinct boundaries | NYC Open Data, Police Precincts (`y76i-bdw7`) |
| Hotel list and prices | Xotelo (free, no key; data originates from TripAdvisor) |
| Places | OpenStreetMap contributors (ODbL), through the Overpass API |
| Temperatures | `city_temperature.csv` from Homework 2 and Homework 4 |
| LLMs | Groq (`openai/gpt-oss-120b`), Google Gemini (Flash model via `google-genai`) |

Map data is (c) OpenStreetMap contributors. The data is used for coursework only. Demographic
fields in the incident data (suspect and victim race, sex, age) are never downloaded or used.

---

## 9. Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: pyspark` | Activate the right environment (`conda activate safestay`) and run `pip install pyspark` |
| `Invalid Spark URL ... spark://HeartbeatReceiver@<name>` | Use `spark_session.py` (it sets the driver address to `127.0.0.1`) |
| `UnsatisfiedLinkError ... NativeIO$Windows.access0` | Put `winutils.exe` and `hadoop.dll` in `C:\hadoop\bin` |
| Socrata `Read timed out` | Use `task1_downloader.py`: it downloads one month at a time and retries |
| `Invalid API Key` (HTTP 401) | Set the key again in the same terminal window; keys start with `gsk_` for Groq |
| HTTP 429 from Groq | Wait a minute and rerun; cached calls are not repeated |
| `FileNotFoundError: No Task 8 attractions CSV found` | Keep all output files in the same folder as `assistant.py` |
| `check-in date is invalid` from Xotelo | Use a future date within about 11 months |

---

## 10. AI use

AI assistants were used while building the project. They are listed in the report's AI use
appendix, and the full chat transcripts are in `ai_transcripts/`.
