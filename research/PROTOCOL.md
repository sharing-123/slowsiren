# Uneven slowing of the ambulance response to recognised cardiac arrest, 2019 to 2026
Protocol version 1.0, 27 December 2026. Language of record: English.

## Question
Among 911 calls recognised as cardiac arrest at call entry, how much did the first-unit response lengthen between 2019 and 2026, in which stage did the time accumulate, and did other cities change in the same way?

## Data and what had been seen before this protocol was frozen
| Source | Period | Status |
|---|---|---|
| New York City EMS Incident Dispatch Data (76xm-jjuj) | 2012 to 30 Sep 2026 | Seen. A pilot chose this topic from these data, and the primary estimate below had been computed before freezing |
| San Francisco Fire Calls for Service (nuek-vuh3) | 2015 to 2026 | Seen in part (priority E, yearly medians and shares) |
| Cincinnati Fire Incidents CAD (vnsz-a3wp) | 1 Jan 2015 to 24 Aug 2023 | Seen |
| Cincinnati, same source | 25 Aug 2023 onward | LOCKED. Only call codes and monthly counts were read, no time stamps |
| Los Angeles LAFD Response Metrics Raw Data (n44u-wxe4) | 2019 to 2026 | LOCKED. Only schema, row counts and two identifier rows were read |
| New York City, 1 Oct 2026 onward | not yet published on 27 Dec 2026 | Unavailable. A prediction is recorded below |
The New York and San Francisco analyses and Cincinnati up to August 2023 are therefore not preregistered. Only L1 and L2 are confirmatory.

## Definitions
- New York: initial and final call type ARREST, valid incident response indicator Y, reopen indicator not Y. Clock: incident creation to first unit on scene. Restricting to calls that began as ARREST removes the clock change that affects upgraded calls.
- Cincinnati: Medical Priority Dispatch determinants 9E (any suffix) or 9D1, matched inside the code text because the label format changed in autumn 2023 ("9E1" became "ARREST - 9E1 NOT BREATHING"). Clock: incident creation to arrival of the primary unit.
- San Francisco: medical incidents with original priority E. Clock: call received to first unit on scene. Because the number of E calls doubled in 2023, the result is repeated in E calls closed by the medical examiner, and with the 2019 count held fixed (bounds that remove the fastest or the slowest excess calls).
- Los Angeles: emergency incidents at PPE level EMS, all complaints. Cardiac arrest cannot be identified. Clock: incident creation to first EMS unit on scene. The files carry year, quarter and time of day, not the date.
- Valid interval outside New York: 20 to 3600 seconds.

## Primary measure
Change in the share of calls with a first arrival later than 480 seconds, January to September 2026 minus January to September 2019, from a linear probability model with ZIP code and hour-of-day fixed effects. 95% CI from CR1 errors clustered on ZIP code with t(G-1). A change is called material if the lower limit exceeds 5 percentage points in New York.

## Confirmatory hypotheses on locked data
- L1. The New York change exceeds the Cincinnati change, same months and years, Cincinnati with neighbourhood and hour effects. Test on the difference of the two estimates. Cincinnati is described as showing no material slowdown if its upper 95% limit is below 5 points.
- L2. The share of Los Angeles EMS incidents reached later than 480 seconds changed between the first three quarters of 2019 and of 2026, with first-in district and hour effects, two sided. Labels fixed in advance: material slowdown (lower limit above 2 points), no material change (interval within plus or minus 2), improvement (upper limit below 0), otherwise uncertain.
- Holm correction across L1 and L2. The code is `skrip/terkunci.py`. It runs once.
- Prediction for New York, October to December 2026 against the same months of 2019: adjusted change above 5 points. To be scored when the city publishes the quarter.

## Secondary analyses
1. Additive split of the mean change into dispatch, turnout (assignment to activation) and drive (activation to on scene), each divided into a within-stratum part and a case-mix part (borough by six-hour block by weekend) with symmetric weights.
2. Change by hour, borough and ZIP code. A traffic explanation predicts little slowing between 00:00 and 05:59.
3. Same-hour citywide and borough EMS calls as a load covariate, and the held-call indicator as a marker of no free ambulance. Report how much of the change each absorbs.
4. Interrupted monthly series, 2015 to September 2026 without March to June 2020, with month-of-year terms and Newey-West errors (lag 6): slope before 2020, slope after mid 2020, and steps on 5 January 2025 (congestion toll) and March 2025 (nearest-hospital directive). The two events are too close to separate citywide, so Manhattan below 60th Street ZIP codes are contrasted with the other boroughs.
5. Distance cannot be observed because unit origins are not released. This is a limitation, not an analysis.
6. Survival is not measured. A range is modelled from published estimates and labelled as a model.

## Sensitivity
All calls that began as ARREST whatever their final type; pronounced-dead calls only; thresholds of 300, 360, 600 and 720 seconds; mean and median; month-by-month comparison; base years 2017, 2018 and 2019; ZIP bootstrap; exclusion of held calls; negative controls (a placebo change 2017 to 2019 in New York and turnout time, which traffic cannot lengthen).

## Stopping rule on definitions
If a coding or clock change explains most of the New York increase, that is reported as the main result. San Francisco is reported as uninterpretable if the stable subgroup and the bounds disagree in sign.

## Reporting
STROBE, RECORD, and the reporting items for interrupted time series. All amendments go to AMANDEMEN.md with the date and whether results had been seen.
