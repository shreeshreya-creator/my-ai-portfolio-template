TASK: Suggest driver allocation changes by zone and hour, based on demand and cancellation figures.

Return ONLY one JSON object. No markdown, no code fences, no text before or after.
Schema:
{
  "recommendations": [
    {
      "zone": "<exact pickup zone name from the DATA CONTEXT>",
      "hour_window": "<HH:00-HH:00 as shown in the DATA CONTEXT>",
      "action": "increase" | "decrease" | "hold",
      "driver_change_pct": <integer between -30 and 40>,
      "reason": "<one sentence>",
      "evidence": "<the exact figures from the DATA CONTEXT that support it>"
    }
  ]
}

CONSTRAINTS:
- Give 4 to 6 recommendations, most important first.
- Use only zones and hour windows that exist in the DATA CONTEXT.
- "increase" only where demand is high and/or cancellation rate is high; "decrease" only where demand is low.
- driver_change_pct is your suggestion (a planning proposal), not a computed statistic.
