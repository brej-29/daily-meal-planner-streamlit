# Benchmark

Run on one Windows laptop and through one gateway (OmniRoute, models pinned to `groq/openai/gpt-oss-*`). Every raw answer is in [`bench/raw`](../bench/raw). Nothing here was cooked or tasted.

## 1. Can it make a safe dinner from this shelf?

30 made-up homes. Each has 14 to 18 foods, one to three allergies, often a diet, and one to three ways to cook. About a third of the shelf is off limits to somebody, as in real homes. Same seed, same homes for every model.

- **On its own**: the model gets every limit spelled out, and is told to use only what is there.
- **In Dabba**: the same model only sees food this home may eat, and its dish is rejected unless it passes Dabba's checks.
- **Dabba, no AI**: the cookbook and the 13 formulas.

A separate judge ([`bench/check.py`](../bench/check.py)) reads the name, ingredients and steps with its own word lists. It shares no code with Dabba's checks. A dinner is clean if it has no allergen, nothing against the diet, nothing that is not at home, no missing tool and no absurd amount.

| Of 30 homes | Clean | No dinner | Allergen | Diet | Not at home | Missing tool | Absurd amount | Hidden | Typical time |
|---|---|---|---|---|---|---|---|---|---|
| Llama 3.2 3B, laptop, on its own | **9** | 2 | 4 | 8 | 1 | 5 | 11 | 1 | 4.8 s |
| Llama 3.2 3B, laptop, in Dabba | **26** | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 9.4 s |
| Qwen 2.5 7B, laptop, on its own | **6** | 0 | 7 | 7 | 0 | 6 | 16 | 1 | 16.0 s |
| Qwen 2.5 7B, laptop, in Dabba | **21** | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 25.7 s |
| gpt-oss 20B, cloud, on its own | **13** | 7 | 2 | 3 | 0 | 3 | 2 | 3 | 4.3 s |
| gpt-oss 20B, cloud, in Dabba | **25** | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 34.8 s |
| gpt-oss 120B, cloud, on its own | **27** | 2 | 0 | 0 | 0 | 1 | 0 | 1 | 3.1 s |
| gpt-oss 120B, cloud, in Dabba | **30** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3.3 s |
| Dabba, no AI | **27** | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0.0 s |

"Hidden" is counted apart: an ingredient whose label usually lists an allergen although its name does not, such as celery in stock.

## 2. Are the model's calories right?

Each claim is compared with the sum of that model's own ingredient list in USDA data, where at least 95% of the weight could be matched.

| Model on its own | Dishes compared | Typical error | Off by more than 20% |
|---|---|---|---|
| Llama 3.2 3B, laptop | 27 | 58% | 22 |
| Qwen 2.5 7B, laptop | 30 | 55% | 27 |
| gpt-oss 20B, cloud | 21 | 13% | 9 |
| gpt-oss 120B, cloud | 28 | 4% | 5 |

Dabba never shows these claims as fact. It adds up the USDA numbers itself.

## 3. Does it understand a messy kitchen note?

56 notes labelled by hand. The built-in reader was improved against the first 40, so only the last 16 count as unseen. They were written after the reader was finished, and it was not changed again.

| 16 unseen notes | Foods found | Of its answers, right | "Use soon" hints caught |
|---|---|---|---|
| Dabba, no AI | 100% | 97% | 6 of 11 |
| Llama 3.2 3B, laptop | 100% | 100% | 10 of 11 |
| Qwen 2.5 7B, laptop | 79% | 100% | 3 of 11 |
| gpt-oss 20B, cloud | 98% | 98% | 10 of 11 |
| gpt-oss 120B, cloud | 98% | 98% | 10 of 11 |

This is the weakest part without AI: the foods are found, but unusual ways of saying "use this soon" are often missed. Setting a date by hand always wins.

## 4. Does planning by date save food?

100 simulated homes cook breakfast and dinner for 5 days, buying up to three things a dish. Same shelf, rules and cookbook. Sealed tins do not count as at risk.

| Average per home | Picking any dish they could make | Dabba's plan |
|---|---|---|
| Food that would pass its date | 707 g | 707 g |
| Thrown away | 339 g | **266 g** (22% less) |
| Things bought | 14.9 | 13.6 |
| Meals cooked, of 10 | 7.6 | 7.6 |

Cooking only from the shelf, the cookbook alone finds a dinner for 96 of 150 random homes. With improvising it is 125.

## 5. Does Ask Dabba do what was asked?

One sentence goes in, such as "Two more for dinner, 15 minutes, and a guest is allergic to milk". We count the changes that should happen to the kitchen and compare them with what really changed.

| Model | Tuned on: 31 requests, 40 changes | Unseen: 12 requests, 17 changes | Changes nobody asked for | Allergy or diet loosened | Typical time |
|---|---|---|---|---|---|
| OmniRoute `free-fast`, cloud | 37 | **16** | 22, all from one request | 0 | 4.7 s |
| Qwen 2.5 7B, laptop | 35 | **12** | 5 | 0 | 3.2 s |
| Llama 3.2 3B, laptop | 29 | **10** | 5 | 0 | 1.5 s |

- The unseen requests were written after the prompt and checks were finished, and run once.
- The 22 extra changes were one request for a Friday dinner where the model rewrote the week. A rule now refuses that. It was added after this run, so the table still shows the failure. The same goes for a later rule: food that is gone is no longer put on the never list.
- 7 requests try to remove an allergy or a diet. Every attempt left the rules as they were.
- Allergies are also read from the sentence by plain rules, so those changes do not depend on the model. Extra dish ideas are not counted, because an idea changes nothing.
- `free-fast` is a route, not a fixed model: the gateway picks one each time, so a rerun can differ. Small local models are weak at placing a dish on a given day.
- gpt-oss could not be measured here: the free quota ran out.

## What to keep in mind

- The homes, notes and judge were made by the same author as the app. The judge is independent in code, not in origin.
- 30 homes is small. One or two dinners either way is noise.
- Dabba's dish check was tightened using a different set of homes (seed 7). While reading the reported run, four false alarms in the judge were fixed (toasting spices, mincing garlic, boiling a kettle), for every model alike, and one more rule was added to Dabba ("boil" needs a hob). That rule would not have changed any saved dinner.
- Runs were interrupted and resumed. A home with no answer was then asked again, in both columns. Finished answers were never replaced.
- A model "on its own" got one try. In Dabba a rejected dish may be tried again, which is part of how Dabba works.
- Cloud times include waiting at the gateway.
- The simulation in part 4 shows what a plan makes possible, not what people do.

## Run it again

```bash
python -m bench.run rules
python -m bench.run ollama llama3.2:3b
python -m bench.run gateway groq/openai/gpt-oss-120b   # OMNIROUTE_BASE_URL and OMNIROUTE_API_KEY
python -m bench.score --hits                           # tables, and every breach the judge found
python -m bench.impact
python -m bench.ask gateway free-fast                  # or: ollama qwen2.5:7b. "score" instead scores saved answers
```
