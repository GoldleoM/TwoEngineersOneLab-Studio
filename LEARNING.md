# Learn from finished episodes

Run `python studio.py status` before choosing a topic. Inspect learning/NEXT.md, episodes/library.json and the review dashboard. Use `python studio.py ideas` to read the queue and `python studio.py new 002-topic --idea 1` to carry a selected question into a draft. Check the number just before creating it.

Write a falsifiable hypothesis in the plan. For example, ask whether viewers stay through the second replay when a crucial detail is highlighted. Save a follow-up that uses what they have just learned. Record an uncertainty that could change the explanation. In a build, state what was measured and what is still a simulation.

After publication, use the generated metrics.csv with one row per episode, platform and age. Keep 24h and 7d snapshots separate. Use YouTube Shorts or Instagram Reels exactly. Enter the reviewed short revision, format, age and only observed numbers. Leave missing data empty. Record percentages as points and first_dip_seconds from a real retention curve. The dashboard maps a dip back to archived words for the specified revision. Keep engaged views, reach, sends and shares in their own columns. Cumulative revenue and expenses in INR should never be summed across ages.

An optional learning/comments.csv uses this header.

~~~csv
episode,platform,topic,kind,count,summary,question
~~~

Group similar comments, omit names and remove private details. Use a positive count and choose question, confusion, request, praise or correction for kind. Check corrections first. Keep one row per episode, platform, topic and kind. The question column can seed a future draft.

Run status again. Compare like topics at the same age on the same platform. Pick one change to test next time. Small samples are inconclusive. The generated IST calendar is an experiment proposal only. No background job reads accounts, posts content or collects statistics. These records stay local to the checkout.
