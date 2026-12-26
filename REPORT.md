# Zippto Night Owl: report

**Bottom line:** at today's volumes night orders lose about Rs 21.5 each (day orders earn about Rs 97). The free-delivery experiment raised night orders, but the lift faded to zero by week 8 and it lowered profit per user.

## 1. The 12 answers
Queries: `02_questions.sql` (question number = order of the queries). Q12 also in `03_experiment.py`.

| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders after cleaning | 316,981 |
| 2 | Net GMV by city since launch (ranked) | 1 Bengaluru Rs 32,123,772; 2 Mumbai Rs 29,164,027; 3 Gurugram Rs 17,017,373; 4 Hyderabad Rs 16,815,853 |
| 3 | Night share of orders | 16.89% |
| 4 | AOV night / day | Rs 475.08 / Rs 575.30 |
| 5 | On-time % night / day | 80.31% / 66.58% |
| 6 | Contribution margin per order night / day | -Rs 21.52 / +Rs 97.17 |
| 7 | City with most negative night margin | Hyderabad (-Rs 52.14); Gurugram -50.65, Mumbai -9.41, Bengaluru -1.77 |
| 8 | Night repeat rate | 85.72% (8,968 night customers) |
| 9 | Refund rate night / day | 2.72% / 1.81% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw rows with UTC timestamps | 102,224 |
| 12 | Night orders per assigned user, free / control, lift | 0.7467 / 0.6501, +14.85% |

## 2. Data quality (M1)
| Issue | Raw rows affected | Fix | Before -> after |
|---|---|---|---|
| Duplicate orders (same order_id, 1,133 exact copies, rest differ only by timestamp format / city spelling) | 3,702 | Standardise time and city first, then keep one row per order_id | 340,249 -> 336,547 |
| City spellings (13 variants: Bombay, mumbai, BLR, bengaluru with trailing space, Gurgaon, Hyd ...) | 102,359 | Map to 4 cities | 13 -> 4 |
| Mixed UTC / IST (`legacy_pos` is UTC, `app` is IST) | 102,224 | Add 5h30m to UTC rows. Matters for the 00:00-04:00 window | - |
| Test orders (`is_test`, customer C_TEST_QA, gmv 1.0) | 917 raw (900 after dedup) | Exclude | - |
| Refunds as negative rows (`-R` ids, status REFUNDED) | 10,128 raw (10,005 after dedup) | Strip `-R`, join to original order, treat as refund amount | all 10,005 matched a delivered order |
| Cancelled orders | 8,793 raw | Exclude (delivered only) | - |
Final: 316,981 delivered orders. A plain `DROP DUPLICATES` would only catch 1,133 of the 3,702.

## 3. Unit economics (M2)
Margin per order since launch, Rs (store cost = Rs 2,300 per night-enabled store per night, 56 nights, spread over that store's night orders so empty store-nights are included):

| Hour band | Orders | AOV | Goods margin (22%) | Delivery fee | Rider + packaging | Night store cost | **Margin / order** |
|---|---|---|---|---|---|---|---|
| 00-04 (night) | 29,343 | 475 | 102.1 | 11.6 | -65.0 | -70.2 | **-21.5** |
| 04-08 | 4,329 | 577 | 124.4 | 15.0 | -41.0 | 0 | 98.4 |
| 08-12 | 26,216 | 573 | 123.5 | 15.0 | -41.0 | 0 | 97.5 |
| 12-16 | 30,504 | 580 | 124.9 | 15.0 | -41.0 | 0 | 98.9 |
| 16-20 | 43,957 | 573 | 123.5 | 15.0 | -41.0 | 0 | 97.5 |
| 20-24 | 39,377 | 576 | 124.2 | 15.0 | -44.0 | 0 | 95.2 |

Night by city: Bengaluru -1.8, Mumbai -9.4, Gurugram -50.7, Hyderabad -52.1.
**Are night orders margin-positive? No.** Before store cost a night order earns Rs 48.7, but store cost adds Rs 70.2 per order. Break-even is about 47 orders per store-night (2,300 / 48.7); actual is about 33.
Sensitivity: if refunds are also deducted, night margin is -Rs 34.4 and day Rs 86.8; the conclusion does not change.

## 4. Experiment (M4)
Free delivery vs control, 21,098 vs 20,902 users, since launch. Code: `03_experiment.py`.
- **Randomisation:** group sizes p=0.34, city mix p=0.49, pre-launch orders per user 3.41 vs 3.41 (p=0.83). One flag: mean signup date differs (p=0.009); probably chance among several checks but should be noted.
- **Night orders per user:** 0.747 vs 0.650, +14.9% (95% CI of lift 10.1% to 19.7%, p<0.001).
- **Conversion** (>=1 night order): 21.5% vs 21.2%, +0.35 pts, CI -0.4 to +1.1 pts, p=0.38 (no real change).
- **Frequency among night buyers:** 3.47 vs 3.07 (+13%, p<0.001). **AOV:** Rs 475.5 vs 474.5 (p=0.71). **Day orders per user:** 3.45 vs 3.42 (p=0.28, no cannibalisation).
- **Margin:** night order margin before store cost Rs 37.3 vs Rs 62.0 (the Rs 25 night fee is waived). After store cost, profit per assigned user is about -Rs 24.6 vs -Rs 5.4 (store cost split by order share, so approximate).
- **Novelty:** weekly lift 37%, 27%, 12%, 14%, 10%, 13%, 7%, 0%. Trend is about -4 pts per week (p=0.002). The lift is mostly a launch-period effect.
- **Could the result be wrong?** Only 8 weeks; one test of users who were already active; the weekly trend suggests the average lift overstates the long-run effect; margin split is an assumption.

## 5. CFO memo (1 page)
**To: CFO. Re: Night Owl (00:00-04:00)**

**Decision:** Do not roll out free night delivery. Keep nights only where they are near break-even (Bengaluru, then Mumbai) and pause or cut Gurugram and Hyderabad nights until volume improves.

**Evidence**
1. Night orders lose Rs 21.5 each against +Rs 97.2 for day. The loss comes from fixed store cost: break-even is about 47 orders per store-night, and stores average about 33.
2. By city, Hyderabad (-52) and Gurugram (-51) are the problem. Bengaluru is about -2.
3. Free delivery lifted night orders 14.9%, but the lift fell from 37% in week 1 to 0% in week 8, new night customers did not increase (conversion p=0.38), and profit per user fell (about -24.6 vs -5.4). Growth's "habit" claim is not supported.

**Risks:** only 8 weeks of data; store cost is allocated by assumption; refunds were left out of margin (including them makes nights worse); signup dates differ slightly between groups; a longer test could show a habit that this one cannot.

**Next step:** rerun a fee-discount test in Bengaluru for 6 weeks, and test closing or merging low-volume store-nights.

## 6. AI judgment (M7)
I used Claude to speed up the work: it wrote the first versions of the cleaning SQL, the 12-question queries, the experiment script and the Streamlit dashboard. I made the decisions and checked the output.

**How I checked it**
- Row counts before and after cleaning (340,249 raw rows to 336,547 after removing 3,702 duplicates; 316,981 delivered, non-test orders).
- Every one of the 10,005 refund rows matched a delivered order.
- Night margin (-21.52) came out the same in two different scripts, and the dashboard shows the same number as the SQL.
- I re-ran every script on my own laptop; the numbers matched the report (for example 0.7467 vs 0.6501 night orders per user).

**Where AI was wrong or needed correction**
1. The first version of the experiment script had a file path from the AI's own environment hard-coded in it. On my laptop it crashed with a FileNotFoundError. I caught it by running it myself, and it was fixed.
2. A simple "drop duplicate rows" step finds only 1,133 duplicates. The real number is 3,702, because many copies differ only in timestamp format (UTC vs IST) or city spelling. The right order is to standardise time and city first, then de-duplicate by order_id.
3. The cost sheet's margin formula leaves refunds out. I kept it that way for the 12 answers but show the effect of deducting refunds as a sensitivity (night margin -Rs 34.4 instead of -Rs 21.5), because the choice changes the numbers.

## 7. Bonus analyses
Code: `05_bonus.py`.

**Do night users also order more during the day?** No evidence of it. I compared day orders per week before launch (weeks 1-8) and after (weeks 9-16) for 7,775 customers who ordered at night and 28,469 who did not (only customers active before launch). Night users: 0.498 to 0.473 per week. Others: 0.493 to 0.473. Difference-in-differences: -0.005 day orders per week, 95% CI -0.014 to +0.003, p=0.22. Night ordering is not adding day orders, and it is not taking them away either. Caveat: customers choose to order at night, so this is not an experiment; the before/after design only removes differences that were already there.

**4-week night demand forecast (launch weeks 9-12).** Weekly night orders fell from 3,946 in week 1 and flattened at about 3,540-3,640 from week 4. The launch bump has faded, so I forecast the average of the last 4 weeks.

| City | Forecast orders per week | Range of last 4 weeks |
|---|---|---|
| Bengaluru | 1,211 | 1,174 - 1,230 |
| Mumbai | 1,104 | 1,062 - 1,137 |
| Gurugram | 642 | 619 - 662 |
| Hyderabad | 613 | 585 - 629 |
| Total | 3,570 (14,280 over 4 weeks) | 3,538 - 3,637 |

A straight-line trend gives a lower 3,358 per week, so the real number could be lower. A backtest (predicting week 8 from weeks 4-7) was off by 2.9% on average across cities. At this volume and -Rs 21.5 per order, the night business loses about Rs 77,000 per week. The forecast assumes no change in fees, stores or promotions; it is simple on purpose because there are only 8 weeks of data.
