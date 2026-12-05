# Task 7 results

## 1. Field extraction (final turn of tests with labels)
- city: 56% (10/18)
- check_in: 83% (15/18)
- nights: 83% (15/18)
- guests: 83% (15/18)
- max_price_per_night: 83% (15/18)
- month: 67% (12/18)
- preferences: 67% (12/18)
- all 7 fields correct: 44% (8/18)

## 2. Number check (turns where the assistant answered)
- passed_first: 100% (3/3)
- passed_retry: 0% (0/3)
- table_only: 0% (0/3)
- not_applicable: 0% (0/3)

## 3. Follow-up / decline behaviour
- expected answer: correct 30% (3/10)
- expected ask_followup: correct 78% (7/9)
- expected decline: correct 83% (5/6)
- follow-up asked for the right missing field(s): 86% (6/7)
- overall correct action: 60% (15/25)
- replies containing risky words (check by hand): 0

## 4. Time and API calls per request
- all turns: time mean 1.1s, median 1.0s, max 4.0s; LLM calls mean 1.2; hotel-API network calls mean 0.0; Overpass calls mean 0.0
- answered turns: time mean 2.7s, median 2.2s, max 4.0s; LLM calls mean 2.0; hotel-API network calls mean 0.0; Overpass calls mean 0.0