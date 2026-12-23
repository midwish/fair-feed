# Fair Feed

What does a short-video app get wrong when it judges videos by its own algorithm's log?

This project uses [KuaiRand](https://kuairand.com), real data from Kuaishou, a short-video app like TikTok. For two weeks, some videos in people's feeds were swapped for random ones. That makes it possible to separate how good a video is from how well the algorithm chose its audience.

**Read the one-page [memo](memo.md) first.** It has the recommendation and the test plan.

![Chart: videos chosen by the algorithm's log do little better than average with random people](charts/top_videos.png)

## Findings

Main feed only: 1.35 million views from about 27,000 people.

| Question | Algorithm's log | Random views |
| --- | --- | --- |
| Long view rate, same 24,435 people | 35.5% | 8.6% |
| How the "top 10%" of videos do with random people (average is 14.1%) | 15.8% | 25.3% |
| 1-2 minute videos compared with 18-30 seconds | +22% | +12% |
| Model's predicted long view rate on random traffic (actual 9.0%) | 33.8% | 9.0% |

- The gap between the feeds is 27.0 points (95% range 26.6 to 27.3).
- About 22% of the algorithm's advantage is picking better videos. The other 78% is who sees them and when.
- Treating views as independent gives false alarms in 26% of A/A tests. Treating people as the unit gives 5%.
- Past behavior (CUPED) removes 25% of the noise.

## What each file does

| File | What it does |
| --- | --- |
| `get_data.py` | Downloads the data and loads it into DuckDB |
| `sql/` | All the queries, numbered in order |
| `analysis.py` | Compares the two feeds, the video rankings and the video lengths |
| `experiment.py` | A/A tests, noise reduction (CUPED), sample size, and a check with a planted change |
| `model.py` | Trains the same model on each log and tests both on later days |
| `memo.md` | One page for a product manager |

## Run it

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python get_data.py
python analysis.py
python experiment.py
python model.py
python -m pytest
```

The download is 47 MB. Everything after that takes under a minute.

## Choices worth knowing

- **Long view** is the data's own definition: at least 18 seconds, or the whole video if it is shorter. The length comparison only uses videos over 18 seconds, because the definition changes there. An earlier version mixed them and made the difference look bigger than it is.
- **Same people.** The main comparison only uses people who saw both feeds. Error bars resample people, not views.
- **Fair judging.** The random "top 10%" was chosen using half of the people and judged on the other half. Otherwise it would get credit for luck.
- **No peeking.** The model only uses data from before the test days. `video_features_statistic` is left out, because it covers the whole month.
- **Watch time** counts at most one full play per view, so replays do not dominate.

## Limits

- The random videos replaced feed slots at random. But the algorithm's log here only includes videos from the same set of about 7,600, so its slots are not a perfect mirror of the random ones. Read the 78% as "who, when and anything else that differs".
- Video rankings need at least 50 algorithm views, which leaves 1,071 videos. Results are similar at 30 and 100.
- Lengths were not assigned at random. Even in random views, longer videos may differ in topic or quality.
- It is one app in 2022, and the experiment is planned, not run.

## Credit

Gao et al., *KuaiRand: An Unbiased Sequential Recommendation Dataset with Randomly Exposed Videos*, CIKM 2022. [Data](https://zenodo.org/records/10439422) shared under CC BY-SA 4.0. The data is downloaded by the script and is not included here.
