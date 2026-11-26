# Executive Summary — ShopEasy Marketing Analytics

Source narrative: `reference/Episode 1 - Marketing Analytics Business Case (Clean).pptx`
(business case) and `reference/Episode 5 - Presentation Example.pptx` (example
findings). Regenerate the deck from current data with
`python python/generate_presentation.py`.

## Business problem

ShopEasy, an online retailer, faces reduced customer engagement and conversion
despite higher marketing spend. Stakeholders asked for:

- the stages where visitors drop out of the conversion funnel;
- the content types that drive the most engagement;
- the themes in customer reviews and their impact on satisfaction.

KPIs: conversion rate, engagement rate, average order value, customer feedback
score.

## Headline findings

- **Conversion:** conversion varies strongly by month and by product. Seasonal
  peaks (e.g. Ski Boots in winter, Kayaks in summer) contrast with weak months;
  targeted promotions should follow the seasonal pattern.
- **Engagement:** views peak early and mid-year then decline; clicks and likes
  remain low relative to views. Blog content produces the most views. The
  click-through rate among engaged users is healthy, so the issue is reach and
  calls to action rather than content relevance alone.
- **Feedback:** the average rating is around 3.7, below the 4.0 target. Positive
  sentiment dominates, but mixed-positive and mixed-negative reviews indicate
  fixable friction. Products below 3.5 stars are the priority.

## Recommended actions

1. **Increase conversion rates.** Concentrate spend on products with proven
   conversion (Ski Boots, Kayaks, Baseball Gloves) and run seasonal promotions in
   high-potential months; fix the funnel stage with the largest drop-off.
2. **Enhance engagement.** Test interactive video and user-generated content,
   and improve call-to-action placement on social and blog posts, especially in
   the weaker September–December period.
3. **Improve feedback scores.** Build a review follow-up loop: analyse mixed and
   negative reviews for recurring issues, resolve them with affected customers,
   and invite re-ratings to move the average toward 4.0.

## Tracking

Refresh the SQLite database and all outputs monthly with `make all`; review the
four dashboard tabs and the regenerated deck to track progress against the KPIs.
