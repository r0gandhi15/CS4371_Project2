# Task 3 - Crime levels from LLMs
# Julianna Dino

import os
import json
import math
from pathlib import Path
import pandas as pd
from scipy.stats import spearmanr
from dotenv import load_dotenv
from groq import Groq
from google import genai
load_dotenv()
CITY = 'New York'
DATA_PATH = Path('neighbourhood_month.parquet')
GROQ_MODEL = 'openai/gpt-oss-120b'
GEMINI_MODEL = 'gemini-3.5-flash'
CACHE_DIR = Path('cache/task3')
CACHE_DIR.mkdir(parents=True, exist_ok=True)

def load_ground_truth():
    df = pd.read_parquet(DATA_PATH)
    required = {'neighbourhood', 'year', 'month', 'total'}
    if not required.issubset(df.columns):
        raise ValueError('Required data columns are missing.')
    actual = df.groupby('neighbourhood', as_index=False)['total'].mean().rename(columns={'total': 'actual_monthly_average'})
    return actual

def build_prompt(actual, grounded=False):

    neighbourhoods = "\n".join(
        actual["neighbourhood"].tolist()
    )

    prompt = f"""
You are analysing reported crime incidents in {CITY}.

For each police precinct listed below, estimate its
average monthly reported incidents during 2022-2024.

For every precinct, provide:
1. neighbourhood: the exact precinct name
2. rating: an integer from 1 to 5
   (1 = fewest reported incidents,
    5 = most reported incidents)
3. estimated_monthly_incidents: a non-negative number

Ratings should be relative to the other listed precincts.

Return only valid JSON using this structure:

{{
    "predictions": [
        {{
            "neighbourhood": "Precinct 1",
            "rating": 3,
            "estimated_monthly_incidents": 500
        }}
    ]
}}

Include every listed precinct exactly once.
Do not invent additional precincts.
Do not include Markdown or explanatory text.

Neighbourhoods:
{neighbourhoods}
"""

    if grounded:
        csv_data = actual.to_csv(
            index=False,
            float_format="%.6f"
        )

        prompt += f"""

Use the following observed monthly averages
as the factual basis for your answers.

Actual crime data (CSV):
{csv_data}
"""

    return prompt

def query_llm(provider, prompt, grounded=False):
    condition = 'grounded' if grounded else 'ungrounded'
    if provider == 'groq':
        model = GROQ_MODEL
    elif provider == 'gemini':
        model = GEMINI_MODEL
    else:
        raise ValueError('Unknown LLM provider.')
    cache_file = CACHE_DIR / f'{provider}_{condition}.json'
    # Reuse responses only if the prompt and model match.
    if cache_file.exists():
        cached = json.loads(cache_file.read_text(encoding='utf-8'))
        if cached.get('prompt') == prompt and cached.get('model') == model:
            print(f'Using cached response: {cache_file}')
            return cached['response']
    print(f'Querying {provider}: {condition}...')
    if provider == 'groq':
        client = Groq(api_key=os.getenv('GROQ_API_KEY'))
        result = client.chat.completions.create(model=model, messages=[{'role': 'user', 'content': prompt}], temperature=0, max_completion_tokens=16000)
        response = result.choices[0].message.content
    elif provider == 'gemini':
        client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))
        result = client.models.generate_content(model=model, contents=prompt, config={'temperature': 0, 'max_output_tokens': 16000, 'response_mime_type': 'application/json'})
        response = result.text
    if not response or not response.strip():
        raise ValueError('The LLM returned an empty response.')
    record = {'provider': provider, 'model': model, 'condition': condition, 'prompt': prompt, 'response': response}
    cache_file.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'Response saved to {cache_file}')
    return response

def validate_response(response, actual):
    expected = set(actual['neighbourhood'])
    diagnostics = {'valid_json': True, 'valid_structure': True, 'missing': [], 'invented': [], 'duplicates': [], 'invalid_entries': [], 'valid_predictions': 0}
    columns = ['neighbourhood', 'rating', 'estimated_monthly_incidents']
    try:
        parsed = json.loads(response)
    except json.JSONDecodeError:
        diagnostics['valid_json'] = False
        diagnostics['missing'] = sorted(expected)
        return (pd.DataFrame(columns=columns), diagnostics)
    if not isinstance(parsed, dict) or not isinstance(parsed.get('predictions'), list):
        diagnostics['valid_structure'] = False
        diagnostics['missing'] = sorted(expected)
        return (pd.DataFrame(columns=columns), diagnostics)
    predictions = parsed['predictions']
    seen = set()
    valid_rows = []
    for entry in predictions:
        if not isinstance(entry, dict):
            diagnostics['invalid_entries'].append(entry)
            continue
        name = entry.get('neighbourhood')
        rating = entry.get('rating')
        estimate = entry.get('estimated_monthly_incidents')
        if not isinstance(name, str):
            diagnostics['invalid_entries'].append(entry)
            continue
        if name not in expected:
            diagnostics['invented'].append(name)
            continue
        if name in seen:
            diagnostics['duplicates'].append(name)
            continue
        seen.add(name)
        valid_rating = type(rating) is int and 1 <= rating <= 5
        valid_estimate = type(estimate) in (int, float) and math.isfinite(estimate) and (estimate >= 0)
        if not valid_rating or not valid_estimate:
            diagnostics['invalid_entries'].append(entry)
            continue
        valid_rows.append({'neighbourhood': name, 'rating': rating, 'estimated_monthly_incidents': estimate})
    diagnostics['missing'] = sorted(expected - seen)
    validated = pd.DataFrame(valid_rows, columns=columns)
    diagnostics['valid_predictions'] = len(validated)
    return (validated, diagnostics)

def calculate_metrics(actual, validated, diagnostics):
    comparison = actual.merge(validated, on='neighbourhood', how='left')
    matched = comparison.dropna(subset=['rating', 'estimated_monthly_incidents']).copy()
    correlation = None
    if len(matched) >= 2 and matched['rating'].nunique() > 1 and (matched['actual_monthly_average'].nunique() > 1):
        rho, p_value = spearmanr(matched['rating'], matched['actual_monthly_average'])
        correlation = float(rho)
    actual_top5 = actual.sort_values(['actual_monthly_average', 'neighbourhood'], ascending=[False, True]).head(5)['neighbourhood'].tolist()
    predicted_top5 = matched.sort_values(['estimated_monthly_incidents', 'neighbourhood'], ascending=[False, True]).head(5)['neighbourhood'].tolist()
    overlap = len(set(actual_top5) & set(predicted_top5))
    comparison['absolute_error'] = (comparison['estimated_monthly_incidents'] - comparison['actual_monthly_average']).abs()
    # Exclude zero actual counts from percentage errors.
    denominator = comparison['actual_monthly_average'].where(comparison['actual_monthly_average'] > 0)
    comparison['absolute_percentage_error'] = comparison['absolute_error'] / denominator * 100
    errors = comparison['absolute_percentage_error'].dropna()
    median_percentage_error = float(errors.median()) if not errors.empty else None
    metrics = {'spearman_correlation': correlation, 'top5_overlap': overlap, 'top5_overlap_percent': overlap / 5 * 100, 'actual_top5': actual_top5, 'predicted_top5': predicted_top5, 'median_absolute_percentage_error': median_percentage_error, 'percentage_error_sample_size': len(errors), 'expected_neighbourhoods': len(actual), 'valid_predictions': len(matched), 'coverage_percent': len(matched) / len(actual) * 100, 'missing_count': len(diagnostics['missing']), 'invented_count': len(diagnostics['invented']), 'duplicate_count': len(diagnostics['duplicates']), 'invalid_count': len(diagnostics['invalid_entries']), 'valid_json': diagnostics['valid_json'], 'valid_structure': diagnostics['valid_structure']}
    return (comparison, metrics)

def run_experiment(provider, grounded, actual):
    condition = 'grounded' if grounded else 'ungrounded'
    model = GROQ_MODEL if provider == 'groq' else GEMINI_MODEL
    print('\n' + '=' * 60)
    print(f'Experiment: {provider} - {condition}')
    print('=' * 60)
    prompt = build_prompt(actual, grounded=grounded)
    response = query_llm(provider=provider, prompt=prompt, grounded=grounded)
    validated, diagnostics = validate_response(response, actual)
    comparison, metrics = calculate_metrics(actual, validated, diagnostics)
    comparison.insert(0, 'provider', provider)
    comparison.insert(1, 'model', model)
    comparison.insert(2, 'condition', condition)
    result = {'provider': provider, 'model': model, 'condition': condition, 'prompt': prompt, 'raw_response': response, 'validated_predictions': validated.to_dict(orient='records'), 'diagnostics': diagnostics, 'metrics': metrics}
    print(json.dumps(metrics, indent=2))
    return (result, comparison)

def save_outputs(results, comparisons):
    Path('t3_llm_answers.json').write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding='utf-8')
    combined = pd.concat(comparisons, ignore_index=True)
    combined.to_csv('t3_comparison.csv', index=False)
    lines = ['TASK 3: LLM CRIME ESTIMATION', 'City: New York', 'Period: January 2022 - December 2024', 'Ground truth: Task 1 reported crime data', '']
    for result in results:
        lines.append('=' * 60)
        lines.append(f"Provider: {result['provider']}")
        lines.append(f"Model: {result['model']}")
        lines.append(f"Condition: {result['condition']}")
        lines.append('-' * 60)
        for key, value in result['metrics'].items():
            lines.append(f'{key}: {value}')
        lines.append('')
        lines.append('Validation diagnostics:')
        for key, value in result['diagnostics'].items():
            lines.append(f'{key}: {value}')
        lines.append('')
    Path('t3_metrics.txt').write_text('\n'.join(lines), encoding='utf-8')
    print('\nOutput files successfully saved:')
    print('  t3_llm_answers.json')
    print('  t3_comparison.csv')
    print('  t3_metrics.txt')
    print('Total comparison rows:', len(combined))
if __name__ == '__main__':
    actual = load_ground_truth()
    print('Ground truth successfully loaded.')
    print('Number of neighbourhoods:', len(actual))
    experiments = [('groq', False), ('groq', True), ('gemini', False), ('gemini', True)]
    results = []
    comparisons = []
    for provider, grounded in experiments:
        result, comparison = run_experiment(provider, grounded, actual)
        results.append(result)
        comparisons.append(comparison)
    save_outputs(results, comparisons)
    print('\nAll four experiments completed!')
