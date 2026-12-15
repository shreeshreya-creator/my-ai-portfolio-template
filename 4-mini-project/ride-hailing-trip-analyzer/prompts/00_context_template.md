=== DATA CONTEXT (computed with pandas; this is the ONLY source of truth) ===

[OUTLIER EXCLUSION - done before analysis]
{{EXCLUSION_SUMMARY}}

[OVERALL FIGURES - after exclusion]
{{OVERALL}}
(low rating = rating <= 2, measured on completed trips that have a rating; fare per km = total fare / total km of completed trips)

[BY PICKUP ZONE]
{{ZONE_TABLE}}

[BY HOUR OF TRIP START, 24h format]
{{HOUR_TABLE}}

[TOP 15 ZONE x HOUR DEMAND CELLS]
{{HOTSPOTS}}
=== END OF DATA CONTEXT ===
