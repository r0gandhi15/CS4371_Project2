# Task 7 results

## 1. Field extraction (final turn of tests with labels)
- city: 89% (16/18)
- check_in: 100% (18/18)
- nights: 100% (18/18)
- guests: 100% (18/18)
- max_price_per_night: 100% (18/18)
- month: 94% (17/18)
- preferences: 67% (12/18)
- all 7 fields correct: 56% (10/18)

## 2. Number check (turns where the assistant answered)
- passed_first: 100% (7/7)
- passed_retry: 0% (0/7)
- table_only: 0% (0/7)
- not_applicable: 0% (0/7)

## 3. Follow-up / decline behaviour
- expected answer: correct 70% (7/10)
- expected ask_followup: correct 89% (8/9)
- expected decline: correct 83% (5/6)
- follow-up asked for the right missing field(s): 88% (7/8)
- overall correct action: 80% (20/25)
- replies containing risky words (check by hand): 0

## 4. Time and API calls per request
- all turns: time mean 0.5s, median 0.0s, max 2.9s; LLM calls mean 0.3; hotel-API network calls mean 0.0; Overpass calls mean 0.0
- answered turns: time mean 1.2s, median 0.9s, max 2.9s; LLM calls mean 0.6; hotel-API network calls mean 0.0; Overpass calls mean 0.0