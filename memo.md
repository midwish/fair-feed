# Memo: keep a small random slice of the feed, and use it to judge videos

**Recommendation:** Do not use the algorithm's own log to decide which videos or formats are "good". Keep about 1% of the feed random and use that slice for those decisions. Test the change with an A/B test before rolling it out.

**Why:** The log mixes two things: how good a video is, and how well the algorithm chose its audience. In the main feed, 35.5% of algorithm-picked views became long views, against 8.6% for random picks shown to the same people. About 78% of the total gap comes from who saw the videos and when. Only about 22% comes from picking better videos.

![Chart: long view rate for random videos, the algorithm's videos shown to random people, and the algorithm's videos shown to its chosen audience](charts/advantage.png)

**What goes wrong if we use the log anyway**

- **Wrong winners.** Only 13% of the log's top videos are also top videos with a random audience. When shown at random, the log's top 10% reached 15.8% long views, barely above the 14.1% average. A top 10% chosen from random views reached 25.3%.
- **Wrong format advice.** The log says 1-2 minute videos beat 18-30 second videos by 22%. Random views say 12%, the same as 30-60 second videos.
- **Wrong predictions for new audiences.** A model trained on the log expected 34% long views on random traffic. The real rate was 9%.

**What it costs:** A 1% random slice would lose about 0.76% of long views. Random videos were also disliked more often (1.1 against 0.8 per 1,000 views).

**When the log is the right tool:** For predicting the normal feed. A model trained on the log was better there (AUC 0.705 against 0.673). This is about judging videos and formats, not about replacing the ranking model.

## The test to run first

- **Change:** Use random-slice scores to choose which new videos get an early boost. Today's method stays as the control.
- **Unit:** People, not views. Counting views as independent gave false alarms 26% of the time in A/A tests, when 5% is expected. Counting people gave 5%.
- **Success metric:** Long view rate per person.
- **Guardrails:** Dislikes, follows, and total watch time.
- **Size:** About 18,300 people per group to see a 2% relative change, using past behavior to cut noise (CUPED). Without that, 24,600.
- **Decision rule, set before the test:** Ship if long views rise and no guardrail gets clearly worse. If the result is unclear, do not ship.

## What this data cannot tell us

- **Retention.** The log only covers a set of about 7,600 videos, so we cannot see full sessions or whether people came back.
- **Niche videos.** A random audience measures broad appeal. A video that a small group loves can score low here and still be worth showing to that group.
- **Your app.** This is Kuaishou in April and May 2022, not TikTok today.
