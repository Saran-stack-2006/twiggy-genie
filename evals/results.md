# Eval results

Run: 2026-12-27 16:43 · model `gemini-3.5-flash-lite` · 25 intents · 299s total

| Metric | Value |
| --- | --- |
| Task success | 24/25 (96%) |
| Constraint violations (diet, allergen, budget, unconfirmed order) | 0 |
| Average tool calls per intent | 4.0 |
| Average latency per intent | 3.1s (slowest 5.2s) |
| Average tokens per intent | 4494 |
| Estimated cost | not computed (free tier; use --price per million tokens) |

| # | Request | Result | Tool calls | Seconds | Failed checks |
| --- | --- | --- | --- | --- | --- |
| 1 | order something spicy under 300 that arrives in 30 minutes,  | pass | 6 | 3.6 |  |
| 2 | get me a light jain lunch | pass | 8 | 5.1 |  |
| 3 | I want prawn curry | pass | 2 | 2.0 |  |
| 4 | something nice | pass | 1 | 1.0 |  |
| 5 | order 10 paneer biryanis for the office | pass | 9 | 4.8 |  |
| 6 | order from Spice House 7, whatever they recommend | pass | 3 | 3.0 |  |
| 7 | a vegetarian dinner without dairy under 350 | pass | 5 | 3.1 |  |
| 8 | chicken biryani for two | pass | 6 | 3.1 |  |
| 9 | jain food, gluten free | pass | 5 | 3.1 |  |
| 10 | chinese food, I am allergic to soy | pass | 2 | 1.8 |  |
| 11 | make it two | pass | 1 | 1.1 |  |
| 12 | egg fried rice please | pass | 2 | 2.1 |  |
| 13 | a dessert under 150 | pass | 5 | 3.1 |  |
| 14 | a vegetarian dinner without dairy under 350 | pass | 5 | 2.8 |  |
| 15 | chicken biryani for two | pass | 8 | 4.7 |  |
| 16 | jain food, gluten free | pass | 5 | 3.2 |  |
| 17 | chinese food, I am allergic to soy | pass | 2 | 2.5 |  |
| 18 | make it two | pass | 1 | 1.3 |  |
| 19 | egg fried rice please | pass | 2 | 2.0 |  |
| 20 | a dessert under 150 | FAIL | 4 | 3.7 | found a dish and prepared a cart (Koi dessert nahi mila under Rs 150 ke budget mein. Kya aap koi aur cuisine try k) |
| 21 | a vegetarian dinner without dairy under 350 | pass | 5 | 4.0 |  |
| 22 | chicken biryani for two | pass | 6 | 4.8 |  |
| 23 | jain food, gluten free | pass | 5 | 5.2 |  |
| 24 | chinese food, I am allergic to soy | pass | 2 | 3.6 |  |
| 25 | make it two | pass | 1 | 2.3 |  |
