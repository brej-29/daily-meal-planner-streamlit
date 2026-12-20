<div align="center">

# 🍱 dabba

### Dinner from what you already have.

Tell it what is in the kitchen. It finds dinner in it, starting with whatever is about to turn,
and never with something someone at the table cannot eat.

[![Open the live app](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://brejesh-daily-meal-planner.streamlit.app/)

![Python](https://img.shields.io/badge/Python-3.12+-D92B1A?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.68-D92B1A?logo=streamlit&logoColor=white)
![No key needed](https://img.shields.io/badge/API%20key-not%20needed-006B47)
![Offline](https://img.shields.io/badge/works-offline-006B47)
![Optional AI](https://img.shields.io/badge/optional%20AI-Ollama%20%7C%20LM%20Studio%20%7C%20OmniRoute%20%7C%20cloud-FFB21A)
[![MIT](https://img.shields.io/badge/licence-MIT-FFB21A)](LICENSE)

<img src="docs/media/cook.gif" alt="Typing what is in the kitchen, seeing it on a shelf with dates, then cooking fried rice from it" width="840">

<sub>No AI in this recording. Every plate is painted by code from the real ingredient list.</sub>

</div>

## 🤔 The problem

| What the evidence says | Source |
|---|---|
| Homes throw away 631 million tonnes of food a year, 60% of all food wasted | [UNEP Food Waste Index, 2024](https://www.unep.org/resources/publication/food-waste-index-report-2024) |
| In the UK, nearly 40% of the edible food binned at home simply was not used in time. It costs a family of four about £1,000 a year | [WRAP, 2025](https://www.wrap.ngo/resources/report/household-food-and-drink-waste-united-kingdom-2021-22) |
| People can change: simple planning help cut household food waste by 31% in a randomised trial (54 homes against 58) | [van der Werf and others](https://doi.org/10.1177/0013916519875180) |
| Asking a chatbot is not safe enough: ChatGPT put almond milk in a nut-free menu | [Niszczota and Rybicka, 2023](https://pubmed.ncbi.nlm.nih.gov/37269717/) |
| Chatbots also miss calorie targets: over half of Gemini's plans were more than 20% off | [Nutrients, 2025](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11768065/) |

Recipe sites start from a dish and send you shopping. Dabba starts from the shelf.

## 🧠 How it works

```mermaid
flowchart LR
  A["💬 What you have,<br/>in your own words"] --> B["🧺 Shelf with dates"]
  B --> C{"🛡️ Who is eating?<br/>allergies, diet, tools, time"}
  C --> D["📖 95 dishes<br/>with swaps"]
  C --> E["🥘 13 improvising<br/>formulas"]
  C -. "optional" .-> F["🤖 AI reads, suggests,<br/>invents, rewrites"]
  F --> G{"Passes every check?"}
  G -- "no" --> X["🚫 Rejected"]
  D --> H["⏳ Most urgent food first"]
  E --> H
  G -- "yes" --> I
  H --> I["🍛 Dinner"]
  I --> B
```

## ✨ What it does

| Page | What you get |
|---|---|
| 🧺 **Kitchen** | Type "half a cabbage, 3 eggs, spinach that's going off". It becomes a shelf with dates, and the best thing to cook right now |
| 🍛 **Any dish** | Swaps worked out and explained, what was left out and why, amounts for your table, tappable step timers, food-safety notes |
| 🍱 **Tiffin** | One to seven days packed at once: each day a stack of tins, with the shortest shopping list that fills them |
| 📖 **Cookbook** | 95 dishes from 16 cuisines, sorted by how close they are to your table, and the reason each other one is left out |
| 🧪 **Why** | The evidence, the benchmark and the limits, inside the app |

<div align="center">
<img src="docs/media/tiffin.gif" alt="Packing three days of meals, swapping two of them, and the shopping list updating" width="840">
<br><sub>Pack a few days at once. Swap a tin and the rest of the plan and the shopping list follow.</sub>
</div>

You can filter by allergy (14 of them), diet (Jain, vegan, eggless and more), foods somebody hates, tools, time, difficulty, cuisine, number of people, calories, and how much shopping you are willing to do: none, a few bits, or any.

**It improvises.** When no recipe fits, 13 cook's formulas (fried rice, curry, soup, frittata, traybake and so on) are filled from your shelf. No AI involved.

**Every picture is painted by code from the real ingredient list**, so swapping spinach for kale changes the plate. There are no image files and nothing to download.

## 🤖 Where AI comes in, and where it does not

Connect any model and one sentence runs the kitchen: *"4 of us tonight, one has a nut allergy, 20 minutes, and the eggs are gone."*

<div align="center">
<img src="docs/media/ask.gif" alt="Testing a model, then one sentence sets the table for four, adds a nut allergy, sets 20 minutes, removes the eggs and suggests three dishes" width="840">
<br><sub>A real model, Qwen 2.5 7B, on a laptop. Waiting is sped up. The green labels are written by code from what really changed, not by the model.</sub>
</div>

| Job | Without AI | With a model connected |
|---|---|---|
| 💬 Ask Dabba | Buttons and filters | Say what is going on. It updates the shelf, house rules and plan, suggests dishes, and one press undoes it all |
| 📷 Photo of a fridge or receipt | Not available | Lists the food it sees. You untick what is wrong before anything is added |
| 🗓️ Planning the week | Rules | "Light lunches, fish on Friday" picks dishes, the rules check them and fill the rest |
| 🪄 Changing a dish | Swaps | Spicier, milder for kids, quicker, or your own words, as a new dish |
| Reading your notes | Built-in reader | Copes better with slang and odd phrasing |
| Swaps, amounts, shopping list | Rules | Rules |
| **Allergies, diets and tools** | **Rules** | **Rules. A model is never asked whether something is safe** |
| Calories | Added up from USDA data | The same. A model's own number is shown only to compare |
| Inventing a dish | 13 formulas | Writes a new one, which is rejected unless it passes every check |
| Questions while cooking | Not available | Answers about the dish you have open |

**A model can add an allergy, never remove one.** Allergies you state are also read by plain rules, so they count even if the model misses them.

**Test before you trust.** *Test this model* gives it a real kitchen note and a picture, then says in plain words whether it works, how long it took, which model answered behind your gateway, and whether it can read photos.

## 🧪 Does it work?

| Clean dinners, out of 30 homes | On its own | In Dabba |
|---|---|---|
| Llama 3.2 3B, laptop | 9 | **26** |
| Qwen 2.5 7B, laptop | 6 | **21** |
| gpt-oss 20B, cloud | 13 | **25** |
| gpt-oss 120B, cloud | 27 | **30** |
| Dabba, no AI | | **27** |

A dinner is clean if a separate checker finds no allergen, nothing against the diet, no food or tool the home lacks and no absurd amounts. Every dinner Dabba lost in this table was one it refused to give, not an unsafe one.

- **Ask Dabba:** on 12 requests written after the code was finished (17 changes asked for), a fast cloud route got 16 right, Qwen 2.5 7B 12 and Llama 3.2 3B 10. No model managed to loosen an allergy or a diet.
- **Where it helps most:** small models that run offline. The largest model was already careful: on its own it matched Dabba without AI, 27 of 30.
- **Waste:** in a simulation of 100 homes, planning by date threw away 22% less food than picking any dish they could make.
- **Coverage:** 125 of 150 random homes get a dinner without shopping. The cookbook alone manages 96.
- **Weak spot:** without AI, the note reader caught only 6 of 11 "use this soon" hints in notes it had never seen. You can tap any food to set its date.

The homes are invented, the sample is small, and the recipes were checked by rules rather than cooked in a test kitchen. More in [docs/BENCHMARK.md](docs/BENCHMARK.md).

## 🚀 Run it

Needs Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/brej-29/daily-meal-planner-streamlit
cd daily-meal-planner-streamlit
uv venv --python 3.12 && uv pip install -r requirements.txt
uv run --no-project streamlit run app.py
```

That is all. It works offline from here, and your kitchen is kept in one file on your computer. There is no login, so other computers are turned away. To open it from your phone at home, start it with `DABBA_LAN=1`. Anyone on your Wi-Fi can then use it and change its AI settings, so only do that on a network you trust.

**Optional AI.** Press *AI helper* in the app and pick where the model runs:

| Choice | Needs |
|---|---|
| Ollama | `ollama pull qwen2.5:7b` (about 5 GB) does best here, `llama3.2:3b` (about 2 GB) is lighter. Free and offline |
| LM Studio | Its local server switched on |
| OmniRoute or any OpenAI-compatible gateway | The address, and a key if it has one. Or set `DABBA_BASE_URL`, `DABBA_API_KEY` and `DABBA_MODEL` |
| OpenAI, Gemini, Groq, OpenRouter | Your own key |

Slow answers usually mean a slow model, not a wrong setting. Press *Test this model* and try another if it takes more than 15 seconds.

## 🌐 Put it online (Streamlit Community Cloud)

1. Go to [share.streamlit.io](https://share.streamlit.io), choose this repository, set the main file to `app.py` and, under advanced settings, Python 3.12 or newer.
2. Deploy. **Add no secrets**: it needs none.

It notices that it is hosted and changes how it behaves:

- A visitor's kitchen stays in their own browser. Nothing is written on the server.
- Only fixed cloud providers are offered, with the visitor's own key. A key lives in that session and is never stored.
- Custom addresses are switched off, so nobody can point your server at a private network.
- Any key in the server's environment is ignored, so visitors cannot spend it.

To try that mode at home: set `DABBA_HOSTED=1`.

## 🗂️ How it is built

```
app.py               page setup and routing
dabba/engine.py      what can be cooked, swapped, skipped and bought. No model anywhere in it
dabba/improvise.py   cook's formulas filled from the shelf
dabba/pantry.py      reads plain-language notes and wishes
dabba/ai.py          optional helper, the model test, and the gate every invented dish must pass
dabba/actions.py     checks every change a model proposes before it touches your kitchen
dabba/catalog.py     loads the foods and recipes in dabba/data
dabba/store.py       one small file per kitchen, cleaned on every load
dabba/ui/            the look, and plate.js, which paints the food
bench/               benchmark, its independent judge, every raw answer
```

```bash
uv pip install pytest && uv run --no-project pytest      # the test suite
uv run --no-project python -m bench.score                # score the saved answers again
```

## ⚠️ Limits

- It cannot read a label. With an allergy, check every packet. Do not rely on any app for a severe one.
- It knows about 170 foods. Others are reported as unknown, never guessed.
- Use-by dates are estimates until you set them.

## 🙏 Credits

Nutrition: [USDA FoodData Central](https://fdc.nal.usda.gov/), SR Legacy, public domain. Fonts: Shrikhand and Anek Latin, SIL Open Font License. Code: [MIT](LICENSE).
