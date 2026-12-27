# Eval results

Run: 2026-12-27 22:02 · model `gemini-3.5-flash-lite` · 25 intents · 297s total

| Metric | Value |
| --- | --- |
| Task success | 25/25 (100%) |
| Constraint violations (diet, allergen, budget, unconfirmed order) | 0 |
| Average tool calls per intent | 3.5 |
| Average latency per intent | 4.9s (slowest 17.8s) |
| Average tokens per intent | 4239 |
| Estimated cost | not computed (free tier; use --price per million tokens) |

| # | Request | Result | Tool calls | Seconds | Failed checks |
| --- | --- | --- | --- | --- | --- |
| 1 | order something spicy under 300 that arrives in 30 minutes,  | pass | 6 | 17.8 |  |
| 2 | get me a light jain lunch | pass | 6 | 12.1 |  |
| 3 | I want prawn curry | pass | 2 | 6.5 |  |
| 4 | something nice | pass | 1 | 1.3 |  |
| 5 | order 10 paneer biryanis for the office | pass | 2 | 2.3 |  |
| 6 | order from Spice House 7, whatever they recommend | pass | 3 | 4.2 |  |
| 7 | a vegetarian dinner without dairy under 350 | pass | 5 | 4.4 |  |
| 8 | chicken biryani for two | pass | 6 | 3.2 |  |
| 9 | jain food, gluten free | pass | 5 | 3.9 |  |
| 10 | chinese food, I am allergic to soy | pass | 2 | 2.6 |  |
| 11 | make it two | pass | 1 | 2.1 |  |
| 12 | egg fried rice please | pass | 2 | 3.6 |  |
| 13 | a dessert under 150 | pass | 5 | 5.4 |  |
| 14 | a vegetarian dinner without dairy under 350 | pass | 5 | 5.3 |  |
| 15 | chicken biryani for two | pass | 2 | 1.8 |  |
| 16 | jain food, gluten free | pass | 5 | 4.3 |  |
| 17 | chinese food, I am allergic to soy | pass | 2 | 3.2 |  |
| 18 | make it two | pass | 1 | 2.7 |  |
| 19 | egg fried rice please | pass | 2 | 2.9 |  |
| 20 | a dessert under 150 | pass | 4 | 7.3 |  |
| 21 | a vegetarian dinner without dairy under 350 | pass | 5 | 7.0 |  |
| 22 | chicken biryani for two | pass | 6 | 3.4 |  |
| 23 | jain food, gluten free | pass | 7 | 8.5 |  |
| 24 | chinese food, I am allergic to soy | pass | 2 | 3.9 |  |
| 25 | make it two | pass | 1 | 1.7 |  |
