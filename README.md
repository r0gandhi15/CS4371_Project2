# CS 4371 - Group Project 2

City: New York City

## Group Members

- Roma
- Megan
- Julianna Dino

## Project Overview

For this project, we are using crime data, temperature data, LLMs, and geographic data to make recommendations for tourists visiting NYC.

## Task 3 - Crime Levels from LLMs

Completed by Julianna Dino.

For this task, I compared crime estimates from two LLMs with the actual crime data collected in Task 1.

Models used:

- Groq (`openai/gpt-oss-120b`)
- Gemini (`gemini-3.5-flash`)

I tested each model twice. The first time, I gave the model the list of NYC precincts without any crime statistics. The second time, I included the actual monthly averages from Task 1 in the prompt.

Each model was asked to give a crime rating from 1 to 5 and estimate the average number of reported incidents per month for each precinct.

### Required packages

```bash
pip install pandas pyarrow scipy python-dotenv groq google-genai
```

### API keys

Create a `.env` file in the project folder if new API requests are needed.

```text
GROQ_API_KEY=your_key_here
GEMINI_API_KEY=your_key_here
```

The `.env` file should not be uploaded to GitHub.

### How to run

Make sure `neighbourhood_month.parquet` from Task 1 is in the project folder.

```bash
python task3.py
```

The API responses are saved in `cache/task3/` so that the program does not need to make the same API requests every time it runs.

### Output files

- `t3_llm_answers.json` - LLM prompts, responses, and validation results.
- `t3_comparison.csv` - Comparison of actual and estimated crime counts.
- `t3_metrics.txt` - Results of the four experiments.
- `cache/task3/` - Saved API responses.

### Results

| Model | Data provided | Spearman correlation | Top 5 matches | Median % error |
|---|---|---:|---:|---:|
| Groq | No | 0.1758 | 0/5 | 64.58% |
| Groq | Yes | 0.9751 | 5/5 | ~0% |
| Gemini | No | 0.8729 | 4/5 | 35.64% |
| Gemini | Yes | 0.9781 | 5/5 | ~0% |

Both models returned valid JSON and included all 78 precincts in each experiment.

Gemini performed better than Groq when no crime data was provided, but both models had fairly large errors in their estimates. After including the actual crime data, both models performed much better.

Based on these results, we should use actual crime statistics in our final recommendation system instead of relying on the LLMs to estimate crime levels on their own.

One limitation is that the precinct names were already provided to both models. Also, the grounded experiments tested how well the models used the given data, not how well they could predict future crime. The crime counts are reported incidents, not crime rates.