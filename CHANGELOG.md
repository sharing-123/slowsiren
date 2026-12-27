# Changelog

## 0.1.0

First release.

- `split` divides the change in mean response time between two periods into stages, and each stage into a like for like part and a case mix part.
- It reports the change in the share of late arrivals with a 95% interval.
- It warns when the two periods may not be comparable, for example when usable calls, call counts or strata differ.
- The command `slowsiren` does the same from any CSV with one row per call and one column per time stamp.
- The scripts and aggregate results of the study of New York, Cincinnati and Los Angeles are in `research`.
