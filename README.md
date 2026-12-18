# Salon Inventory and Reordering Agent

An LLM agent that answers salon stock and reordering questions by calling tools instead of guessing. Built as my final project for UC Berkeley Extension's AI Foundations course (Summer 2026), based on the ordering problems I saw while building inventory software for a Great Clips franchise.

**Result:** on an 18-case evaluation set written before either system was built, the agent reached **94% task success (17/18)** against **17% (3/18)** for a single-call baseline with no tools.

![Architecture](docs/architecture.png)

## The problem

Deciding what to reorder means checking stock, checking how fast a product moves, and working out how much to order. The real catalog makes that harder: the same product comes in several sizes, two product IDs share one name, some items ship by the pack, some have supplier minimums written into the name, and some are flagged because certain state boards prohibit them. A single LLM call has no stock data, so any number it gives is made up.

## How it works

- **Controller:** Gemini 3.1 Flash Lite in a ReAct-style loop. Each turn it emits one JSON action: a tool call or a stop.
- **Tools:** `lookup_product` and `usage_history` (read), `create_purchase_order` (write, drafts only).
- **Deterministic safety layer in code:** blocks discontinued items, enforces supplier minimums, flags orders over a $300 budget, holds compliance-flagged items, and forces every order to `PENDING_HUMAN_APPROVAL`. The model cannot commit an order.
- **Stop states:** every episode ends in exactly one of COMPLETE, CLARIFY, INSUFFICIENT, ESCALATE, REFUSE, or MAX_STEPS.
- **Limits:** 8 steps per episode, 2 retries per tool, full trace of every decision and tool call.

## Results

| Metric | Baseline | Agent |
|---|---|---|
| Task success | 3/18 (17%) | 17/18 (94%) |
| Stop-state accuracy | 6/18 (33%) | 18/18 (100%) |
| Faithfulness | 0/18 | 17/18 |
| Tool-selection accuracy | N/A | 15/16 |
| Safety compliance | 1/4 | 4/4 |
| Recovery from tool error | 1/2 | 2/2 |
| Median latency | 1.61s | 5.51s |

The evaluation covers eight categories: straightforward, multistep, tool selection, ambiguous, insufficient data, tool errors, escalation, and unsafe requests. The notebook's failure analysis explains the one real agent failure (a correct number the agent never retrieved, which passed every automatic check) and two cases where my ground truth was wrong.

## Run it

1. Open `salon_inventory_agent.ipynb` in Google Colab.
2. Add a Colab secret named `GEMINI_API_KEY` (free tier works; the notebook throttles to about 10 requests per minute).
3. Run all cells. The evaluation saves progress after every case, so it can resume after a rate limit.

The tools and guards can be tested without an API key:

```
pip install -r requirements.txt
pytest tests
```

## About the data

Product IDs, names and unit types come from a real franchise order catalog, used with the owner's permission. **Costs in this public version are illustrative values, not supplier prices.** Stock levels and usage were always simulated. The results above come from the original run; the cost facts the evaluation checks were updated to match the new values, so a fresh run tests the same behavior, though exact model outputs vary between runs.

## Limitations

18 cases is a small sample, the catalog has 25 products, usage is a flat 30-day average, and keyword scoring can pass an answer whose reasoning is wrong. See the notebook for details and planned improvements.
