# Repair or Recall?

Your car breaks and the shop wants $800. In the US, a recall may already cover the fault, and then the repair is free. Or a recall may come next month, and then you can ask for your money back.

Pick your car and the broken part. The page shows the recalls that already exist, how likely a new one is within a year, and what to do before you pay.

![Recalls and odds for the brakes of a 2018 RAM 2500](docs/screenshot.jpg)

## Does it work?

I went back to December 2023, 2024 and 2025. Each time the model rated every car and part using only what was known that day. Then I looked at the next 12 months.

| Rating | Cars and parts | Got a new recall within a year |
|---|---|---|
| High | 2,223 | **23%** (about 1 in 4) |
| Raised | 7,972 | 9% (about 1 in 11) |
| Low | 53,962 | 1.7% (about 1 in 60) |
| All | 64,157 | 3.4% |

| AUC | Dec 2023 | Dec 2024 | Dec 2025 |
|---|---|---|---|
| Number of complaints | 0.611 | 0.613 | 0.647 |
| Best rule with two facts (recent recalls of the model, age) | 0.746 | 0.769 | 0.784 |
| **Logistic regression (used here)** | **0.812** | **0.839** | **0.829** |
| Boosted trees | 0.804 | 0.840 | 0.836 |

AUC is 0.5 for a coin toss and 1.0 for perfect ranking. I chose the model type and the training years on 2023 and 2024 only. An early test of the idea had already looked at 2025, so 2025 is not a fully untouched year. Similar student projects predict recalls too. This one is built for the moment before you pay.

## What I learned

**Many owners complain about a part that already had a recall.** In the year before December 2025, 43% of complaints were about a car and part with an earlier recall. It may be a different fault, but it is worth checking first. So the page shows existing recalls before any prediction.

**Big numbers were too bold.** Where the model said 75%, about 35% came true. The page therefore shows how often each rating came true in the past, not the model's own number.

**More complaints alone say little.** Recent recalls of the same model and the age of the car say more.

## How it works

1. NHTSA complaints, recalls and investigations are joined by make, model, year and part.
2. For each past June and December, features use only records from before that day. The answer is whether a new recall came in the next year.
3. Logistic regression learns from years that were already over. Tests check that no future record reaches the features.
4. The results are saved as one small file per make. There is no server.

## Limits

- Low does not mean never. In the last check, 39% of new recalls came from the low group, because most cars are in it.
- The parts are broad groups. A new recall may be about another fault in the same group.
- A recall often covers only some of the cars of a model year. Only a VIN check is certain.
- No estimate is shown for a car and part without a complaint in the last 12 months.
- Do not delay a safety repair to wait for a recall.
- The refund rule is [49 CFR 573.13](https://www.ecfr.gov/current/title-49/section-573.13). Makers may set conditions. This is not legal advice.

## Data

[NHTSA](https://www.nhtsa.gov/nhtsa-datasets-and-apis) public files, up to 27 December 2026. Complaint texts, VINs and places are not used and not in this repository.

## Run it

Open `site/index.html` in a browser. To rebuild it with Python 3.12:

```
pip install -r requirements.txt
python fetch.py
python evaluate.py
python build.py
python -m pytest
```
