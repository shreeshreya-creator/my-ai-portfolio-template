# Prompt 01: <short title>

**Task:** Get the AI to write a short moral story with a clear lesson for children

## Weak prompt (before)
```
Write a moral story
```

## Improved prompt (after)
```
ROLE:You are a children's story writer.
TASK:Write a short moral story.
CONTEXT:The story is for kids aged 8 to 10. Setting is a forest with a tiger, a deer, and a rabbit.
INSTRUCTIONS / CONSTRAINTS:Maximum 200 words. Simple English. Show the lesson through the characters' actions, not just by stating it.
FORMAT / AUDIENCE / TONE: A title, the story in 3 short paragraphs, and the moral in one line at the end. Warm and friendly tone.
```

## Scores (1 to 5)
| Tool | Version | Relevance | Format | Tone | Accuracy |
|------|---------|-----------|--------|------|----------|
| ChatGPT | before | 3 | 4  | 4 | 4 |
| ChatGPT | after  | 4 | 5  | 5 | 5 |
| Gemini  | before | 4 | 3  | 4 | 4 |
| Gemini  | after  | 5 | 5  | 5 | 5 |
| Claude  | before | 3 | 4  | 4 | 5 |
| Claude  | after  | 5 | 5  | 4 | 5 |
| Copilot | before | 3 | 4  | 3 | 4 |
| Copilot | after  | 4 | 5  | 4 | 5 |

## Failure observed
With the weak prompt, all four tools gave generic output. The tools had to guess the audience, length and style, so the answers did not match what I really wanted.

## Change made
I rewrote the prompt using the ROLE / TASK / CONTEXT / CONSTRAINTS / FORMAT structure. I added the target audience, a word limit, the setting, and the exact output format.

## Result after change
Improved 

## Honest conclusion
Structured prompts gave better results than weak prompts in all four tools. When I gave a clear role, context, constraints and format, the answers were more relevant and better organised. Gemini gave the best result after the change. Claude was already strong with the weak prompt, so it improved the least. Adding structure did not fix everything, because the tone of some answers still did not match what I wanted. This is based on my own ratings, so it is subjective, and I tested only one prompt, so the result may be different for other tasks.