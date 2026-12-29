# Learn from finished episodes

## When to post

Run `python studio.py times` before proposing a release. It needs no accounts, models or network access. The same guidance appears in learning/NEXT.md and the review dashboard after running status.

The channel initially targets English-speaking viewers in India. Treat **6:30 PM and 9:30 PM IST** as evening tests. Alternate them on comparable topics and weekdays. Try **1 PM IST** separately if the calendar calls for a lunchtime comparison. IST is UTC+05:30. These starting times are hypotheses. Check YouTube Studio audience activity and Instagram Insights for this channel when available, and check for existing scheduled posts. If no data is available, tell Aaron which test you propose and why.

The report uses observed published_at timestamps with a UTC offset. Record the actual release time, not the upload time. Provide the matching 12-character production revision, platform, format, age and performance metric in metrics.csv. Each checkout sees its own history only. The report ignores missing metrics, unverified revisions and times more than 30 minutes from a test slot. It compares Shorts engaged views and Reels reach within each format and snapshot age. It takes the median per day, then the median across days. A slot needs three distinct dates, and two slots must qualify before it identifies a leader. This is a small-sample guardrail. Topic, holidays and promotion can still change the result.

The 28-day calendar is a separate test of posting frequency. Follow it only when running that experiment. The time report also works for a single post per day. No script automatically changes an approved release time.

## Episode memory

Run `python studio.py status` before choosing a topic. Inspect learning/NEXT.md, episodes/library.json and the review dashboard. Use `python studio.py ideas` to read the queue and `python studio.py new 002-topic --idea 1` to carry a selected question into a draft. Check the number just before creating it.

Write a falsifiable hypothesis in the plan. For example, ask whether viewers stay through the second replay when a crucial detail is highlighted. Save a follow-up that uses what they have just learned. Record an uncertainty that could change the explanation. In a build, state what was measured and what is still a simulation.

After publication, use the generated metrics.csv with one row per episode, platform and age. Keep 24h and 7d snapshots separate. Use YouTube Shorts or Instagram Reels exactly. Enter the reviewed short revision, format, age and only observed numbers. Leave missing data empty. Record percentages as points and first_dip_seconds from a real retention curve. The dashboard maps a dip back to archived words for the specified revision. Keep engaged views, reach, sends and shares in their own columns. Cumulative revenue and expenses in INR should never be summed across ages.

An optional learning/comments.csv uses this header.

~~~csv
episode,platform,topic,kind,count,summary,question
~~~

Group similar comments, omit names and remove private details. Use a positive count and choose question, confusion, request, praise or correction for kind. Check corrections first. Keep one row per episode, platform, topic and kind. The question column can seed a future draft.

Run status again. Compare like topics at the same age on the same platform. Pick one change to test next time. Small samples are inconclusive. The generated IST calendar is an experiment proposal only. No background job reads accounts, posts content or collects statistics. These records stay local to the checkout.
