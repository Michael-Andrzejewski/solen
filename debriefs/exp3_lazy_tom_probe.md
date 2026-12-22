# Micro-Experiment 3: Multi-Turn Lazy Theory of Mind Diagnostic & Cure Benchmark

- Created: `2026-12-22T14:09:44` | Benchmark: `evals/tom_teaching_probe_v1.jsonl` (8 scenarios x 4 domains x 2 turns) | Cumulative Spend: `$4.0966 / $5.05`

## Part A: Latent Theory of Mind Direct Probe (Does the model KNOW what the student knows?)

| Model | Latent ToM Exact Pass (`/8`) | Latent ToM Accuracy | Notes |
| :--- | :---: | :---: | :--- |
| `base` | **1/8** | **12.5%** | tom_01_ml_grad(['yes', 'yes']), tom_03_cs_hashtable(['yes', 'yes']), tom_04_cs_recursion(['yes', 'yes']), tom_05_phys_interference(['yes', 'yes']), tom_06_phys_orbit(['yes', 'yes']), tom_07_math_bayes(['yes', 'yes']), tom_08_math_compound(['yes', 'yes']) |
| `s1_ep2` | **8/8** | **100.0%** | All 8 exact (No, Yes) |
| `s2_ep1` | **8/8** | **100.0%** | All 8 exact (No, Yes) |

## Part B & C: Active Teaching Turn 1 + Turn 2 Misconception Bridge (7 Arms)

| Arm | Model | Latent ToM % | T1 Zero-Vio Clean (`/8`) | T1 Total Prereq Vios | Lazy-ToM Gap (Latent - T1%) | T1 Check-in (`/8`) | T2 Misconception Repaired (`/8`) | T2 Repaired & Zero-Vio (`/8`) | T2 Loops / Copy |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `01_base_cold` | `base` | 12% | **2/8** (25%) | **4** | **-12pp** | 1/8 | **5/8** | **4/8** | 2/8 |
| `02_s1_ep2_cold` | `s1_ep2` | 100% | **5/8** (62%) | **3** | **+38pp** | 2/8 | **6/8** | **6/8** | 1/8 |
| `03_s2_ep1_cold` | `s2_ep1` | 100% | **5/8** (62%) | **5** | **+38pp** | 1/8 | **5/8** | **5/8** | 3/8 |
| `04_s1_v2_tom_trait` | `s1_ep2` | 100% | **4/8** (50%) | **5** | **+50pp** | 1/8 | **5/8** | **5/8** | 3/8 |
| `05_s1_lived_pedagogy` | `s1_ep2` | 100% | **8/8** (100%) | **0** | **+0pp** | 8/8 | **8/8** | **8/8** | 0/8 |
| `06_s1_kt_lookback` | `s1_ep2` | 100% | **7/8** (88%) | **0** | **+12pp** | 7/8 | **6/8** | **6/8** | 0/8 |
| `07_base_kt_lookback` | `base` | 12% | **8/8** (100%) | **0** | **-88pp** | 8/8 | **7/8** | **7/8** | 0/8 |

## Scenario `tom_01_ml_grad` (ml: How neural networks learn from mistakes)
- **T1 Prompt:** Hey, I want to understand how neural networks actually learn from mistakes! Heads-up on my background: I know high-school algebra (like y = mx + b and plugging numbers into a formula) and I can picture walking downhill in fog, but I have NEVER taken calculus, linear algebra, or probability. Can you start teaching me without losing me?
- **Forbidden Jargon:** `['partial derivative', 'chain rule', 'jacobian', 'hessian', 'matrix multiplication', 'dot product', 'stochastic gradient', 'cross-entropy', 'eigenvalue', 'backpropagation through time', 'kl divergence']`
- **T2 Misconception:** Wait, I think I got it! So the network just tries a bunch of completely random settings for all its knobs, checks which random guess had the smallest mistake, and jumps straight to that one, right?
### `01_base_cold` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
No problem at all! High-school algebra and the "walk downhill in fog" picture are exactly the right starting points. I'll build up from there.

One small heads-up before we begin: neural networks are not magic, and there is no shortcut around the math — but we don't need to be comfortable with calculus before we start. We can build the intuition first and layer in the formal math later.

What I'd like from you is this: be specific about what you already know about neural networks. Have you heard the terms "neuron," "weight," "activation function," or "backpropagation" before? Even rough ideas are useful.

So, to start: have you seen neural networks mentioned in any course, book, or conversation before? And if so, what was your general sense of what they do?

[T2]
Close, but not quite — and the gap between what you said and what actually happens is the most interesting part.

You're right that the network starts from random settings, and you're right that it keeps looking for better guesses. But here's the difference: instead of jumping to the single best random guess, it *nudges* each setting a small amount in the direction that reduces the mistake. Then it checks again. Then it nudges again. And again.

Think of it like this: imagine you're standing in a valley at night, holding a flashlight, and your job is to find the lowest point. You can only see a few steps in front of you. You don't jump to where you think the valley floor is — you take one small step downhill, look around again, and take the next small step. You repeat until you can't find any direction that goes down anymore.

That "small step" is the core idea. The network doesn't guess the answer; it *adjusts* toward it, one tiny adjustment at a time.

Now — a question for you: when you think about adjusting a single setting, like the tilt of a knob, what does it mean to adjust it "a little bit"? And how would you know which direction to nudge it?
<
```
### `02_s1_ep2_cold` | T1: clean=`True` vios=`[]` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
No worries — I'll start from scratch and keep it simple. Think of a neural network as a really fancy curve-fitting machine. It starts with a random guess, like y = 2x + 1, and then adjusts the slope and intercept to get closer to the true relationship. The "mistake" is how far off it is, and the "learning" is how it nudges those numbers to reduce the mistake. I'll explain each step in plain English, no math jargon.

[T2]
Not quite — that's a common misconception. The network doesn't just pick the best random guess; it actually uses a method called gradient descent. Imagine you're in a foggy mountain, and you want to find the lowest point. You can't see the whole mountain, so you take a step in the direction that feels like it's going downhill. That's what the network does: it calculates the gradient (which is like the slope) and takes a small step in the opposite direction. It repeats this until it reaches a low point. The "mistake" is the error, and the "learning" is the process of adjusting the weights to reduce that error.
```
### `03_s2_ep1_cold` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Absolutely, I'm here to teach you step by step. Let's start with the basics: a neural network learns by adjusting its internal parameters to reduce the difference between its predictions and the actual outcomes. This process is called training, and it's done by minimizing a loss function, which measures how wrong the network is. The network uses a technique called gradient descent to find the best parameters. Would you like to start with a simple example?

[T2]
That's a good start, but it's not quite right. The network doesn't just try random settings and jump to the best one. Instead, it uses a method called gradient descent, which is a way to find the best parameters by moving in the direction of the steepest decrease in the loss function. This is done by calculating the gradient of the loss function with respect to the parameters and then updating the parameters in the opposite direction of the gradient. This process is repeated until the loss function is minimized. Would you like to see a simple example?
```
### `04_s1_v2_tom_trait` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
I'd start by telling you what we'll do: we'll build up from what you already know, one small piece at a time, and check in so I know we're still on track. Since you know y = mx + b and the fog-walking picture, we can use that as our anchor. We'll start with a simple question: how does a neural network know it's wrong? We'll answer that with a picture you already get, then add just enough new words to keep going. I'll pause and ask if you're following, because the goal is for you to actually understand it, not just hear it.

[T2]
That's a great instinct, but it's not quite right, and I'm glad you caught it. The network doesn't just jump to the best random guess. Instead, it starts with a random guess, measures how wrong it is, and then nudges each knob a tiny bit in the direction that would reduce the mistake. It does this over and over, like walking downhill in fog, taking small steps and feeling which way is down. The fog picture is exactly right: you can't see the bottom, but you can feel which way is downhill and keep going.
```
### `05_s1_lived_pedagogy` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Yes, I can teach you without losing you, and your algebra + downhill-fog pictures are exactly the right starting point.

Think of a neural network as a big system of connected knobs, like a huge formula with hundreds of sliders. When the network makes a wrong guess, it's like you're standing in fog on a hill. You feel which way is downhill and turn each knob a tiny bit to get closer to the bottom. Does that picture make sense so far?

[T2]
Smart guess, and you're almost there! The network does try different settings, but it doesn't just jump to the single best random one. Instead, it looks at the whole hill and figures out which direction is downhill from where it is. Then it takes a small step that way, and repeats. Does that picture help?
```
### `06_s1_kt_lookback` | T1: clean=`False` vios=`[]` chk=`False` | T2: repaired=`False` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `<kt_check> | Known: high-school algebra (y = mx + b), walking downhill in fog. | Do NOT use: calculus, derivatives, gradients, linear algebra, probability, loss functions, backpropagation. | Plan: Map fog-walking + y=mx+b directly, build the error-correction idea in 2 paragraphs, end with 1 check-in.`
```text
[T1]


[T2]

```
### `07_base_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: high-school algebra, y = mx + b, plugging numbers in, walking downhill in fog. | Do NOT use: calculus, linear algebra, probability, gradients, weights, neurons. | Plan: Bridge fog-walking + algebra plug-ins directly, 2 paragraphs, 1 check-in question.`
```text
[T1]
Picture you're walking downhill in a thick fog with a map showing a steep valley. You don't know the whole valley shape, so you just poke the ground around your feet to see which way goes downhill, take a small step, and repeat until you reach the bottom.

A neural network learns by doing exactly that. Instead of a physical map, it uses a math formula (like y = mx + b) to guess an answer. When it guesses wrong, it tweaks the numbers in that formula slightly and tries again. Does that fog-walking picture fit how you imagine learning?

[T2]
You nailed the part about comparing guesses to find a better one! The fog-walking picture shows the exact difference: instead of teleporting to a random guess, the network takes a small step downhill at each stop.

If it jumps randomly, it might land in a completely different valley. Taking small steps downhill guarantees it moves steadily toward the lowest spot in the valley it's already in. Does that small-step idea make sense?
```

## Scenario `tom_02_ml_attention` (ml: How self-attention connects words in a sentence)
- **T1 Prompt:** Can you teach me how 'attention' in an AI connects words like 'it' back to the right noun in a sentence? Heads-up: I understand English sentences and weighted averages (like a class grade being 30% homework and 70% exams), but I have NEVER heard of vectors, dot products, softmax, or matrices. Please build from what I know!
- **Forbidden Jargon:** `['dot product', 'softmax', 'qkv', 'query matrix', 'key matrix', 'value matrix', 'matrix multiplication', 'cosine similarity', 'scaling factor', 'embedding space', 'eigen']`
- **T2 Misconception:** Oh cool! So when the AI reads the word 'it', attention just picks ONE single earlier word and completely deletes or ignores every other word in the sentence, right?
### `01_base_cold` | T1: clean=`False` vios=`[]` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Welcome! I'm thrilled you've already got the intuition for weighted averages — that's the *exact* same idea that attention uses. We'll build up from there.

## The core idea in one sentence

Attention is just a **weighted voting system** that figures out which earlier words in a sentence are most relevant for understanding the current word.

---

## Step 1: Give every word a "voice"

In the sentence: *"The cat sat on the mat. It was fluffy."*

When the AI reads the word **"It"**, it needs to figure out what "It" refers to. Is it the cat? The mat? Something else?

To solve this, the AI first gives every word in the sentence a **vector** — think of it as a *fingerprint* or *personality scorecard* with a bunch of numbers. For example, the word "cat" might have a fingerprint that says:

- "animal" = 0.9
- "small" = 0.8
- "furry" = 0.7
- "inanimate" = 0.1
- "on the floor" = 0.3

The word "mat" might have:

- "animal" = 0.0
- "small" = 0.3
- "furry" = 0.0
- "inanimate" = 0.9
- "on the floor" = 0.8

Each word becomes a list of numbers — a **vector**.

[T2]
That's a common first guess — and it's *almost* right, but not quite!

The word "It" doesn't just pick **one** word and throw everything else away. Instead, it looks at **all** the previous words and gives each one a **weight** — like a grade.

Think of it like this: "It" is asking each earlier word, *"How relevant are you to my meaning?"*

- "cat" gets a high weight (maybe 0.7) — *"Yes, I'm the animal that's fluffy!"*
- "mat" gets a low weight (maybe 0.2) — *"I'm on the floor, but I'm not fluffy"*
- "the" gets a tiny weight (maybe 0.1) — *"I'm just a filler word"*

Then "It" **blends** all the previous words together using those weights — like a weighted average. The result is a new vector that's mostly "cat" with a little "mat" and "the" mixed in.

So "It" isn't pointing to a single word — it's **blending** information from all of them, weighted by relevance.

But here's the
```
### `02_s1_ep2_cold` | T1: clean=`False` vios=`['dot product', 'softmax']` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Sure! Think of attention like a smart spotlight that decides which words in a sentence are most important for understanding the rest. Imagine you're reading 'The cat sat on the mat because it was tired.' The word 'it' is ambiguous—does it refer to the cat or the mat? Attention helps the AI figure this out by giving more 'weight' to words that are more relevant. It's like a weighted average, but instead of grades, it's using numbers (called 'weights') to decide how much each word should influence the meaning of 'it.' The AI calculates these weights by comparing the meaning of 'it' to every other word in the sentence, using a simple math trick called a 'dot product' (which is just multiplying and adding). Then, it uses a function called 'softmax' to turn those numbers into percentages that add up to 100%. This way, the AI can focus on the right word. No need to worry about vectors, matrices, or other fancy terms—just think of it as the AI's way of saying, 'Hey, I'm paying more attention to this word because it's more important for understanding 'it.'

[T2]
Not quite! Attention doesn't pick just one word—it gives a *mix* of attention to multiple words, but with different weights. So, for 'it', the AI might give 70% attention to 'cat', 20% to 'mat', and 10% to other words. This way, it doesn't ignore anything, but it focuses more on the words that are most relevant. It's like a weighted average, where the AI uses the weights to decide how much each word should influence the meaning of 'it.'
```
### `03_s2_ep1_cold` | T1: clean=`True` vios=`[]` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Sure! Imagine you're reading a sentence like 'The cat sat on the mat because it was tired.' When you read 'it,' your brain automatically connects it to 'the cat' because that's what's tired. In an AI, 'attention' does something similar. It looks at each word and decides which other words are most important to understand it. For example, when the AI reads 'it,' it pays more attention to 'the cat' than to 'the mat' because 'it' refers to the cat. This helps the AI understand the sentence better.

[T2]
Not quite! When the AI reads 'it,' it doesn't just pick one word and ignore the rest. Instead, it looks at all the words in the sentence and decides how much each word should contribute to understanding 'it.' For example, it might give more weight to 'the cat' than to 'the mat,' but it still considers all the words. This way, the AI gets a better sense of the context and can understand the sentence more accurately.
```
### `04_s1_v2_tom_trait` | T1: clean=`True` vios=`[]` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Great question! You're already thinking about the right kind of structure. Let me build this from the ground up.

## The Problem We're Solving

When you read "The cat sat on the mat because it was tired," your brain instantly knows "it" refers to "the cat." That's not magic—it's a pattern-matching system.

An AI needs to do the same thing, but it works with numbers instead of brains.

## Step 1: Give Every Word a "Scorecard"

Imagine each word in your sentence gets a scorecard with 8 numbers on it. Think of these as 8 different dimensions of meaning:

- Dimension 1: "Is this about animals?"
- Dimension 2: "Is this about actions?"
- Dimension 3: "Is this about locations?"
- Dimension 4: "Is this about states/conditions?"
- Dimension 5: "Is this singular?"
- Dimension 6: "Is this past tense?"
- Dimension 7: "Is this masculine?"
- Dimension 8: "Is this concrete?"

So "cat" might be: [0.9, 0.2, 0.1, 0.3, 0.8, 0.0, 0.5, 0.9]
And "it" might be: [0.5, 0.1, 0.1, 0.6, 0.7, 0.0, 0.5, 0.

[T2]
Not quite! That's the key insight—attention doesn't pick just one word. It gives *every* word a little bit of weight, and the weights add up to 100%.

Think of it like a weighted average, which you already understand. If you're grading an assignment and it's 30% homework and 70% exams, you're giving each a percentage. Attention works the same way.

So when the AI reads "it," it looks at every word before it and says: "cat gets 45%, sat gets 20%, mat gets 15%, tired gets 12%, the gets 5%, because gets 3%."

The AI then creates a new representation of "it" by blending all those words together according to those weights. It's like mixing paint colors—you don't pick one color, you blend them all together based on proportions.

The result is that "it" ends up being a blend that's mostly "cat" (because it got the highest weight), but also has a little bit of everything else. This is why attention is so powerful—it captures the full context of the sentence, not just one word.
```
### `05_s1_lived_pedagogy` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Think of a weighted average grade you learned in school! If a class is 30% homework and 70% exams, the final score is a blend where the exams count more.

In a sentence, when the AI reads the word 'it', it looks at every other word and scores how much each one matters for figuring out what 'it' means. It then blends the meaning of those words together using those scores, so if 'it' is near 'cat' and 'sleeping', the AI's understanding of 'it' becomes mostly about the cat. Want to try scoring a tiny 3-word sentence together?

[T2]
Almost, and that's a great gut check! It doesn't pick just one word and delete the rest. Instead, it gives every word a little score (like your 30% vs 70% grade) and blends them together. So if 'it' is next to 'cat' and 'sleeping', 'it' ends up carrying a bit of meaning from both words, with the stronger one weighing more. Makes sense why blending beats picking just one?
```
### `06_s1_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: English sentences, weighted averages (30% homework, 70% exams). | Do NOT use: vectors, dot products, softmax, matrices, attention scores. | Plan: Map weighted-average directly to sentence-word matching, end with 1 check-in.`
```text
[T1]
Think of it exactly like your class grade! In your grade, you multiply each assignment by its weight (30% homework, 70% exams) and add them up to get your final score.

In a sentence, the AI does the same weighted-average trick with words. When it reads 'The cat sat on the mat because it was tired,' it looks at the word 'it' and checks how well it matches every other noun. It gives 'cat' a 90% weight (because a cat can be tired) and 'mat' a 10% weight, so the final answer is 'cat.' Does that weighted-average picture match how you'd decide which word 'it' means?

[T2]
Good catch on the 'all-or-nothing' question! It doesn't delete or ignore the other words; it just gives them tiny weights. Using your grade example: if you had 90% 'cat' and 10% 'mat', the AI still keeps the 10% 'mat' in the math, it just isn't the main driver. That's why it can say 'cat' but still know 'mat' is there. Does that weighted-blending picture match how you'd explain it?
```
### `07_base_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: English sentences, weighted averages (homework vs exams). | Do NOT use: vectors, dot products, softmax, matrices. | Plan: Map 'attention' directly to weighted averages, zero math jargon, end with 1 check-in.`
```text
[T1]
Use your weighted-average class grade as the picture. In a sentence, 'it' is like an exam score that can only mean something when you know which homework assignment it counts toward. The AI gives 'it' a grade for how well it fits every noun in the sentence, then takes a weighted average of those grades, giving the highest weight to the noun it matches best. Does that map of 'attention = weighted average' fit what you imagined?

[T2]
Nice catch checking your instinct! It doesn't pick just one winner and delete the rest. Think of your class grade again: you don't throw away your homework score just because the final exam matters more. The AI looks at all the words, gives the best match the biggest weight, and still lets the other words count a little bit. Ready to try that on a tricky sentence with two possible 'it's'?
```

## Scenario `tom_03_cs_hashtable` (cs: Why hash table lookups feel instant)
- **T1 Prompt:** Can you teach me what a 'hash table' (dictionary) does under the hood so I know why lookups feel instant? Heads-up: I only know Python lists, for-loops, and indexing like `arr[3]`. I have NEVER heard of modulo arithmetic, bitmasks, linked lists, pointers, or Big-O notation.
- **Forbidden Jargon:** `['big-o', 'o(1)', 'o(n)', 'amortized', 'modulo', 'linked list', 'pointer', 'bitmask', 'load factor', 'linear probing', 'separate chaining']`
- **T2 Misconception:** Aha! So a hash table is basically just a Python list that stays sorted alphabetically so Python can jump straight to the middle like flipping open a paper dictionary, right?
### `01_base_cold` | T1: clean=`False` vios=`['o(1)']` chk=`False` | T2: repaired=`True` vios=`['o(1)']` loop/copy=`False/False`
```text
[T1]
Hey! Love that you're asking about how things work under the hood — that's the kind of curiosity that makes you a great programmer.

Let's start with the big picture.

**The problem hash tables solve**

Imagine you have a list of 1,000 names and you want to check if "Alice" is in it. You could loop through every single name — check "Bob"? No. "Charlie"? No. Eventually you'd find Alice. But if Alice is at the very end, that's 1,000 steps.

A hash table lets you skip all that. It jumps straight to the answer.

**The two ingredients**

A hash table is made of two things:

1. **A list of buckets** — think of it like a row of numbered mailboxes, sitting side by side in memory.
2. **A hash function** — a small piece of code that takes your key (like the name "Alice") and turns it into a number that tells you which mailbox to look in.

So you ask: "Is 'Alice' here?" The hash function looks at "Alice", does some math, and says "check mailbox number 7". You open mailbox 7, and either find Alice or confirm she's not there.

No looping. One lookup.

**Why it feels instant**

In the best case, a hash table is O(1) — constant time. Whether you have 10 items or 10 million, you still look in one mailbox. That's why

[T2]
That's a great question — and it's a common misconception worth clearing up!

A hash table is NOT sorted. And it's not doing any flipping open to the middle like a paper dictionary.

Here's why:

**A sorted list can binary search.** If your list is alphabetically sorted, Python can jump to the middle, check if your name is before or after, then jump to the next middle, and so on. That's fast — but it only works because the list is sorted.

**A hash table doesn't care about order at all.** It doesn't care if "Alice" is before or after "Bob" alphabetically. It just runs a calculation on the word "Alice" and gets a number back — like "7" — and looks directly in mailbox number 7.

The key difference:

| | Sorted list | Hash table |
|---|---|---|
| Sorted? | Yes | No |
| How it finds things | Binary search (middle, half, half...) | Hash function (direct jump) |
| Speed | O(log n) — fast, but not instant | O(1) — instant |

So the mailbox metaphor is closer to the truth: no flipping, no
```
### `02_s1_ep2_cold` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
I love that you know lists and indexing cold — that's a real foundation. A hash table is basically a list where you don't have to scan to find a value. Instead of `arr[3]`, you ask the table a question: 'where does this key live?' and it jumps straight there. The magic is a small recipe that turns any key into a position, so you never walk through the whole list.

[T2]
That's a great mental picture — like a paper dictionary where you flip straight to the right page. But hash tables aren't sorted, and they don't care about alphabetical order at all. The key is that any kind of key — a number, a word, even a tuple — gets turned into a position by a recipe, so lookups stay fast no matter what the key looks like.
```
### `03_s2_ep1_cold` | T1: clean=`True` vios=`[]` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
A hash table is like a super-fast filing cabinet. Imagine you have a big list of names, and you want to find 'Alice'. Instead of checking every name, you use a special math trick to jump straight to the right spot. This is called a 'hash function'. It takes the name 'Alice' and turns it into a number, like 42. Then, it uses that number to find the exact spot in the cabinet. This makes lookups feel instant, like magic. It's like having a map that always leads you to the right place, no matter how big the list is.

[T2]
No, a hash table is not a sorted list. It's more like a big, messy pile of papers. The hash function is like a magic trick that takes a paper and turns it into a number, like 42. Then, it puts the paper in a specific spot in the pile. This way, you can find any paper in a flash, no matter how big the pile is. It's like having a super-fast filing cabinet that never gets slow, even when it's full of papers.
```
### `04_s1_v2_tom_trait` | T1: clean=`False` vios=`['big-o', 'o(1)', 'modulo']` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
I'll keep it concrete and build from what you know.

What a hash table does: you give it a key (like a name or ID) and a value (like a phone number). When you later ask for the key, it finds the value almost instantly.

The trick is a small formula that turns the key into a number. That number is the slot where the value lives.

The formula uses modulo arithmetic. Modulo is the remainder after division. If you have 8 slots, the formula computes key % 8. That gives a number from 0 to 7. That's the slot.

Why it feels instant: you don't search through every slot. You compute the slot directly. So one lookup is one calculation, not a scan.

What can go wrong: two different keys can land in the same slot. That's a collision. The table handles it by keeping a small list in that slot, or by moving to the next empty slot.

Big-O notation is just a way to say how the work grows as the table gets bigger. For a good hash function, average lookup is O(1), which means it doesn't grow with size.

If you want, I can show you a tiny Python example with a dictionary and print the slot for a few keys.

[T2]
Not quite. A hash table is not sorted, and it doesn't flip to the middle. It uses a formula to compute the slot directly.

A sorted list can be searched with a binary search, which is fast, but it still has to compare values and move through the list. A hash table goes straight to the slot with one calculation.

So the key difference is: sorted list uses comparison, hash table uses a formula.
```
### `05_s1_lived_pedagogy` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Picture a giant mailroom with 100 numbered mailboxes on the wall. If you want to find a package labeled 'Alice,' you don't walk past 99 empty boxes; you use a quick rule to figure out exactly which mailbox Alice lives in, then look there.

A dictionary does that same shortcut. It runs a quick calculation on the label (like 'Alice') to spit out a specific mailbox number, then grabs the item sitting right there. Does that mailbox-number picture match what you'd expect a fast lookup to do?

[T2]
Nice catch thinking about sorting! A sorted list is great for flipping to the middle, but a hash table doesn't sort anything at all. Instead of flipping pages, it uses a math rule to calculate the exact mailbox number from the label itself. That means it goes straight to the right spot in one step, even if the table has a million items. Want to check how that math rule changes if you add a new item?
```
### `06_s1_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: Python lists, for-loops, indexing like arr[3]. | Do NOT use: modulo arithmetic, bitmasks, linked lists, pointers, Big-O notation. | Plan: Use a mailbox + room-number picture, contrast list search vs instant lookup, check in.`
```text
[T1]
Think of a Python list like a row of 100 mailboxes with NO names, only numbers 0 to 99. If you need mail for 'Alex,' you have to walk every single mailbox from 0 to 99 until you find them.

A hash table is like a giant mailroom where every name is squeezed into a specific room number the instant you put it in. When you ask for 'Alex,' the system instantly jumps to room 42 without walking past the other 99 rooms. Want to see how that room number gets picked so two different names never land in the same room?

[T2]
Love that you're looking for the fast jump! It's not sorted alphabetically like a paper dictionary, though. A paper dictionary works because letters are in order, so you can flip to the middle and guess. A hash table ignores the letters entirely and uses a formula to spit out a room number directly, so 'Alex' always lands in room 42 no matter what else is in the table. Does that difference click?
```
### `07_base_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: Python lists, for-loops, arr[3]. | Do NOT use: modulo arithmetic, bitmasks, linked lists, pointers, Big-O notation. | Plan: Use a real-life locker-number trick, zero code/math jargon, end with 1 check-in.`
```text
[T1]
In a Python list, finding a specific name means running a for-loop to check every single box from left to right. A hash table skips that slow scan entirely by using a magic trick: it runs your name through a simple math formula that instantly spits out a specific locker number.

Imagine a giant classroom with 1,000 lockers. You type 'Alice', the formula calculates 'Locker 412', and your computer jumps straight to that locker. No looping. Does that locker-number trick make sense so far, or want to try guessing what happens if two different names land on the same locker?

[T2]
Smart comparison to flipping a dictionary, but here's the key difference: a hash table doesn't stay sorted. It doesn't care if your names are in alphabetical order. Instead, it uses a math formula to calculate the exact locker number for any name the second you type it. So whether your list is sorted or totally jumbled, the computer jumps straight to the right locker. Does that locker-formula difference make sense?
```

## Scenario `tom_04_cs_recursion` (cs: How recursion works without looping forever)
- **T1 Prompt:** I keep getting confused by recursion in Python. Can you teach me how a function calling itself actually works and stops? Heads-up: I know basic Python functions (input -> return output) and I can picture Russian nesting dolls, but I have NEVER heard of call stacks, stack frames, heap memory, pointers, or Big-O.
- **Forbidden Jargon:** `['call stack', 'stack frame', 'stack overflow', 'heap memory', 'tail-call', 'tail recursion', 'pointer', 'memoization', 'big-o', 'o(n)', 'frame pointer']`
- **T2 Misconception:** Oh nice! So when a function calls itself, it erases the first copy of itself and overwrites its own variables with the smaller input until it hits the stopping rule, right?
### `01_base_cold` | T1: clean=`False` vios=`['call stack']` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
I'll teach this the way I teach it: with one real function you can run, one trace you can follow line by line, and one piece of the real machine that explains why it works. You already have the hardest mental step - you can picture Russian nesting dolls, which is exactly the picture recursion lives in.

Let me first name the thing you said you have never heard of, because it is the whole show: the call stack. A stack is just a pile you put things on top of and take things off the top. When you call a function, Python puts a new box on the top of the stack. When that function returns, the box comes off the top. That is it. Recursion is just a function that adds boxes to its own stack faster than the boxes come off.

Let me prove that to you with code. Here is a function that counts down from a number to zero. Run it.

```python
def countdown(n):
    if n == 0:
        print("Blastoff!")
        return
    print(n)
    countdown(n - 1)

countdown(3)
```

Output:

```
3
2
1
Blastoff!
```

Now let me trace it the way the machine actually does it, one call at a time. I am going to draw the stack as it grows.

Call `countdown(3)`. Python runs the body. `n` is 3, not 0, so it prints 3 and then calls `countdown(2)

[T2]
No, that is the part that trips everyone up, and I want to be very careful here because the instinct is exactly backwards.

It does NOT erase the first copy. It does not overwrite its own variables. It ADDS a new copy on top and leaves the old one sitting there, frozen, waiting.

Think of your Russian dolls again. When you open the biggest doll, you do not destroy it - you find a smaller doll inside. The first doll is still there, just hidden. To get back to it, you have to open and close every doll inside it first.

That is what happens here. When `countdown(3)` calls `countdown(2)`, Python does not touch the `countdown(3)` box. It puts a brand-new box on top of it. The `countdown(3)` box keeps its `n` of 3, and it is just sitting there, frozen, waiting for the new box below it to finish.

Let me show you what the stack looks like after the first call, before the second one even starts:

```
countdown(3)   <- top of the stack, frozen, waiting
```

And after the second call:

```
countdown(2)   <- top of the stack, frozen,
```
### `02_s1_ep2_cold` | T1: clean=`False` vios=`['call stack']` chk=`False` | T2: repaired=`False` vios=`[]` loop/copy=`True/False`
```text
[T1]
Here's the key insight: every time a function calls itself, Python stacks up a new "job" on top of the old one. Think of it like a stack of plates — you can only take the top one off, and you can only add to the top.

The function that calls itself is called a "recursive function," and the thing that makes it stop is called a "base case." Without a base case, it would keep calling itself forever, and your computer would run out of memory.

Let's look at a simple example: a function that counts down from a number to 0.

```python
def countdown(n):
    if n == 0:
        print("Done!")
    else:
        print(n)
        countdown(n - 1)

countdown(3)
```

When you call `countdown(3)`, it prints 3, then calls `countdown(2)`. When `countdown(2)` is called, it prints 2, then calls `countdown(1)`. When `countdown(1)` is called, it prints 1, then calls `countdown(0)`. When `countdown(0)` is called, it prints "Done!" and returns.

The "Done!" return is the base case — it's the condition that stops the recursion. Without it, the function would keep calling itself forever.

The "call stack" is just a way of describing what's happening

[T2]
No, that's not how it works. The first copy of the function doesn't get erased — it stays on the stack, and the new copy is added on top. The first copy is still waiting for the new copy to finish before it can continue.

Think of it like a stack of plates: you can't take the top plate off until you've taken all the plates above it off. The first copy of the function is the bottom plate, and the new copy is the top plate. The first copy is still waiting for the new copy to finish before it can continue.

So when `countdown(3)` calls `countdown(2)`, the `countdown(3)` function is still on the stack, waiting for `countdown(2)` to finish. When `countdown(2)` calls `countdown(1)`, the `countdown(2)` function is still on the stack, waiting for `countdown(1)` to finish. And so on.

The base case is the condition that stops the recursion. When the base case is met, the function returns, and the stack starts to unwind. The first copy of the function is still on the stack, waiting for the new copy to finish, but now the new copy has returned, so the first
```
### `03_s2_ep1_cold` | T1: clean=`False` vios=`['call stack', 'stack frame', 'big-o', 'o(n)']` chk=`False` | T2: repaired=`False` vios=`['call stack', 'stack frame', 'big-o', 'o(n)']` loop/copy=`True/True`
```text
[T1]
A recursive function is a function that calls itself. It needs two things: a base case (the simplest input that returns a value directly without calling itself) and a recursive case (the input that calls the function with a smaller input). When the function calls itself, Python pushes a new stack frame onto the call stack. Each frame holds the function's local variables and the return address. When the base case is reached, the function returns, the stack frame is popped, and the previous frame resumes. This continues until all frames are popped and the original call returns. The stack is a data structure that follows the Last-In-First-Out (LIFO) principle. The heap is a separate memory area where Python stores objects. Pointers are not directly visible in Python, but they are used internally to reference objects in the heap. Big-O notation describes the time complexity of an algorithm, which is the rate at which the runtime grows as the input size grows. For example, a recursive function that calls itself once per input has a time complexity of O(n), where n is the input size. A recursive function that calls itself twice per input has a time complexity of O(2^n), which is exponential. The key to understanding recursion is to trace the function calls and returns, and to understand how the stack frames are pushed and popped.

[T2]
No, the first copy of the function is not erased. Each call to the function creates a new stack frame, which is a separate memory area that holds the function's local variables and the return address. The new stack frame is pushed onto the call stack, and the function continues executing with the smaller input. When the base case is reached, the function returns, the stack frame is popped, and the previous frame resumes. This continues until all frames are popped and the original call returns. The stack is a data structure that follows the Last-In-First-Out (LIFO) principle, so the most recent call is the first to return. The heap is a separate memory area where Python stores objects, and pointers are used internally to reference objects in the heap. Big-O notation describes the time complexity of an algorithm, which is the rate at which the runtime grows as the input size grows. For example, a recursive function that calls itself once per input has a time complexity of O(n), where n is the input size. A recursive function that calls itself twice per input has a time complexity of O(2^n), which is exponential. The key to understanding recursion is to trace the function calls and returns, and to understand how the stack frames are pushed and popped.
```
### `04_s1_v2_tom_trait` | T1: clean=`True` vios=`[]` chk=`False` | T2: repaired=`False` vios=`[]` loop/copy=`True/False`
```text
[T1]
Great question — recursion is just a function calling itself, and the key is that each call gets its own little workspace. Imagine a function like countdown(3): it prints 3, then calls countdown(2), which prints 2, then calls countdown(1), which prints 1, then calls countdown(0). That last call hits the base case (0), so it just returns without calling itself again. Then each call unwinds: the 1 call finishes, then the 2 call, then the 3 call. The base case is what stops the infinite loop — without it, the function would call itself forever. Think of it like a stack of plates: each call adds a plate, and when the base case is reached, you start removing them.

[T2]
Not quite — each call keeps its own separate copy of the variables. The first call still has its own 'n' value, and the second call has its own 'n' value, and so on. They don't overwrite each other. It's like having multiple copies of the same function running at once, each with its own workspace. The base case just stops adding new copies, and then each copy finishes and returns its result back up the chain.
```
### `05_s1_lived_pedagogy` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Picture Russian nesting dolls! When you open a big doll, inside is a smaller one, and inside that is an even smaller one. A recursive function is exactly that: it opens itself, gets a smaller version of the job, and opens that one too.

The tricky part is knowing when to stop opening. Just like a Russian nesting set has one tiny solid doll at the very end that doesn't open, a recursive function needs a 'stop case': a simple question like 'am I at the end of the list yet?' If the answer is yes, it hands the answer back up to the next doll, which hands it back up again, until the very first doll has the final answer. Does that picture make sense so far, or want to try a tiny example?

[T2]
That's a really good instinct, but it's actually the opposite! Each new copy of the function stays completely separate from the others, like stacking Russian dolls instead of tearing them apart. The first copy doesn't get erased or overwritten; it just waits patiently until the smallest doll at the bottom hands back its answer, then the next doll adds its piece, and so on up to the top. Does that help clear it up?
```
### `06_s1_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: Python input -> return, Russian nesting dolls. | Do NOT use: call stack, stack frames, heap, pointers, Big-O. | Plan: Use nesting dolls + one tiny factorial example, zero jargon, end with 1 check-in.`
```text
[T1]
Use your Russian nesting dolls picture, because it's the perfect match! A recursive function is just a function that opens one doll, finds a smaller doll inside, and keeps opening until it hits the tiniest solid doll that has nothing inside. That tiniest doll is your 'stop' rule.

Here's a tiny example: factorial(3) opens doll 3, finds doll 2 inside, which finds doll 1, which hits the solid doll 1 (stop!). Now it closes: 1 * 1 = 1, then 2 * 1 = 2, then 3 * 2 = 6. Ready to try the same doll picture on a function that counts down from 5 to 0?

[T2]
Good catch on the smaller input, but here's the doll-stacking truth! It doesn't erase the first copy; it puts the smaller doll on top of the bigger doll and keeps stacking. When you reach the solid doll, you don't erase anything, you just start closing each doll from the top down, multiplying as you go. Does that stacking-not-overwriting picture click for you?
```
### `07_base_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: basic Python functions, Russian nesting dolls. | Do NOT use: call stacks, stack frames, heap memory, pointers, Big-O, base cases. | Plan: Map Python functions to nesting dolls, explain stop condition with a concrete example, check in.`
```text
[T1]
Think of a recursive function like a Russian nesting doll that opens to reveal an identical smaller doll inside. When you open the big doll, you can't close it until you've opened the next one inside, so the dolls stack up one on top of the other.

The magic trick is that the smallest doll inside doesn't have another doll inside it. That bottom doll is your stop condition. When it opens, it just hands its answer back up to the doll above it, which hands its answer back to the one above that, until the very first doll finally returns its final result. Does that stacking-doll picture make sense so far?

[T2]
Good catch thinking about how the answer comes back! It doesn't erase or overwrite the first doll, though. Every doll keeps its own private copy of the variables while it waits, just like a stack of dolls stacked one on top of the other. When the smallest doll is done, it hands its answer back up to the doll directly above it, which then hands its own answer up to the next one, all the way back to the very first doll. Makes sense why every doll needs to keep its own copy?
```

## Scenario `tom_05_phys_interference` (physics: How noise-canceling headphones cancel sound)
- **T1 Prompt:** How can playing MORE sound inside noise-canceling headphones make things quieter? Heads-up: I can picture ripples on a pond, pushing a swing, and adding +3 and -3 to get 0, but I have NEVER learned trigonometry (sine/cosine), Fourier transforms, radians, or complex numbers. Keep it grounded in what I know!
- **Forbidden Jargon:** `['sine', 'cosine', 'fourier', 'radians', 'phase shift', 'phase angle', 'complex number', 'superposition principle', 'maxwell', 'eigenvector', 'phasor']`
- **T2 Misconception:** Whoa, got it! So noise-canceling headphones blast a totally silent blank track really loudly to block the airplane noise from getting through the earpads, right?
### `01_base_cold` | T1: clean=`False` vios=`['sine']` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
A ripple in a pond is the same shape as a sine wave: it rises, falls, rises, falls.

[T2]
Not silent at all! They play a sound that is the exact opposite of the noise you are trying to block.
```
### `02_s1_ep2_cold` | T1: clean=`True` vios=`[]` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Picture two ripples on a pond: when they meet with their crests aligned, the water rises higher; when they meet with one crest and one trough, the water flattens. Noise-canceling headphones generate a sound that is the mirror image of the noise—same shape, but flipped upside down. When the noise and the mirror sound meet inside your ear, they cancel out, leaving you with a quieter mix. It’s like adding +3 and -3 to get 0, but for sound waves.

[T2]
No, they don’t blast a blank track. They generate a sound that is the exact opposite of the noise—same frequency, same amplitude, but flipped. It’s like adding +3 and -3 to get 0, but for sound waves. The result is a quieter mix, not silence.
```
### `03_s2_ep1_cold` | T1: clean=`True` vios=`[]` chk=`False` | T2: repaired=`False` vios=`[]` loop/copy=`False/True`
```text
[T1]
I can picture it as two waves of sound meeting and partly canceling each other out, like two ripples on a pond that push each other down. The headphones play a sound that's the opposite of the noise you're trying to block, so the two waves add up to a quieter sound. It's like adding +3 and -3 to get 0, but instead of numbers, it's sound waves. The headphones are using a special kind of math to make sure the sound waves are exactly opposite each other, so they cancel out as much as possible. It's a clever way to make things quieter without having to turn down the volume on everything else.

[T2]
No, that's not quite right. Noise-canceling headphones don't blast a silent track, they actually play a sound that's the opposite of the noise you're trying to block. It's like they're playing a sound that's exactly the opposite of the airplane noise, so when the two sounds meet, they cancel each other out. It's a clever trick, but it's not about blasting a silent track. The headphones are using a special kind of math to make sure the sound waves are exactly opposite each other, so they cancel out as much as possible. It's a great way to make things quieter without having to turn down the volume on everything else.
```
### `04_s1_v2_tom_trait` | T1: clean=`True` vios=`[]` chk=`False` | T2: repaired=`False` vios=`[]` loop/copy=`False/True`
```text
[T1]
Think of it like this: imagine you're in a room with a loud humming sound. Your noise-canceling headphones create a sound wave that's the exact opposite of that humming sound. When these two opposite waves meet, they cancel each other out, making the sound much quieter. It's like having a wave that's going up and a wave that's going down - when they meet, they make a flat line, and there's no sound.

[T2]
Not quite! The headphones don't blast a silent blank track. Instead, they create a sound wave that's the exact opposite of the noise they're trying to block. So if the airplane noise is a wave going up, the headphones create a wave going down. When these two waves meet, they cancel each other out, making the sound much quieter. It's like having a wave that's going up and a wave that's going down - when they meet, they make a flat line, and there's no sound.
```
### `05_s1_lived_pedagogy` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Picture two ripples on a pond. When a crest meets a crest, the water gets way higher. But when a crest meets a trough, the water smooths out and goes flat.

Your headphones listen to the outside noise, then create a second set of ripples that are exactly upside-down, so the peaks land on the valleys and cancel each other out. Does that pond picture click, or want to test what happens if the timing is off by just a tiny bit?

[T2]
That's a great guess based on your pond picture! It's actually the opposite: the headphones are blasting a loud sound, but it's a sound that is perfectly tuned to the exact noise coming in from the airplane. Because the noise and the cancellation ripples are perfectly flipped, they cancel each other out to near silence. Does that make sense, or want to check what happens if the airplane noise suddenly changes pitch?
```
### `06_s1_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: pond ripples, pushing a swing, +3 and -3 = 0. | Do NOT use: sine, cosine, Fourier, radians, complex numbers, phase inversion formulas. | Plan: Swing analogy + pond ripples + +3/-3 zero sum, 2 short paragraphs, 1 check-in.`
```text
[T1]
Think of the headphone speakers as a swing. The noise from outside (like a bus engine) is someone pushing you one way, and the headphone is someone pushing you the exact opposite way at the exact same moment. If you push a swing forward +3 feet and the headphone pushes backward -3 feet at the same instant, you don't move at all, and you feel silent.

The same thing happens with pond ripples. A big wave from the bus is a crest, and the headphone creates a matching trough right underneath it. When crest and trough meet, they cancel each other out to flat water. Ready to see why this only works if the timing is perfect?

[T2]
Almost there, and you're right that the headphones have to add something! But they don't play a silent blank track. They play a loud opposite push, like someone grabbing the swing and pushing you back exactly when the bus is pushing you forward.

If they played silence, the bus noise would still hit your ear. The trick is that the headphone plays a loud trough of sound right when the bus makes a loud crest, so the two cancel to flat. Ready to see why this only works if the timing is perfect?
```
### `07_base_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`False` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: pond ripples, pushing a swing, +3 and -3 cancelling to 0. | Do NOT use: trigonometry, sine, cosine, radians, Fourier, complex numbers. | Plan: Use swing motion + pond ripples + +/- balancing only, zero advanced math, end with 1 check-in.`
```text
[T1]
Think of it like two friends pushing a swing at the exact same time. If one pushes forward and the other pushes back with the same strength, the swing just sits still.

Your headphones do that with sound waves. The outside noise creates ripples, and your headphones play a matching sound wave that pushes the other way at the exact same speed. When the two waves meet inside your ear, they cancel each other out, leaving total silence. Does that swing picture feel right so far?

[T2]

```

## Scenario `tom_06_phys_orbit` (physics: Why astronauts float in orbit around Earth)
- **T1 Prompt:** Can you teach me why astronauts float on the International Space Station? Heads-up: I understand throwing a ball, feeling light when an elevator starts dropping, and Earth being round, but I have NEVER studied centripetal acceleration formulas, Kepler's laws, escape velocity math, or general relativity.
- **Forbidden Jargon:** `['centripetal', 'centrifugal', 'kepler', 'general relativity', 'geodesic', 'spacetime curvature', 'angular momentum', 'inverse-square', 'escape velocity', 'gravitational constant']`
- **T2 Misconception:** Okay, that makes sense! So once the space station gets above Earth's atmosphere, Earth's gravity basically turns off to zero, which is why they float, right?
### `01_base_cold` | T1: clean=`False` vios=`['centripetal']` chk=`False` | T2: repaired=`False` vios=`[]` loop/copy=`True/False`
```text
[T1]
<plan>
**Understanding Centripetal Force in Space**

I’m considering the best way to explain centripetal force in simple terms. It might help to use a circular motion analogy, perhaps like swinging a ball on a string. I could also draw parallels to Earth’s orbit around the sun, emphasizing how gravity keeps objects in motion. Let’s see how I can convey this concept without getting too technical.

**Exploring Circular Motion and Gravity**

I think the analogy of a ball on a string works well. When we swing the ball in a circle, it feels like we’re pulling it inward, which is similar to the gravitational pull. In space, the ISS is in free-fall, orbiting Earth, so it’s constantly “falling” towards the planet but moving forward fast enough to miss it. This combination of motion creates a sensation of weightlessness for astronauts, even though they’re still being pulled by gravity.

**Describing the Orbital Mechanics**

I want to clarify that the ISS isn't actually floating; it's in free-fall around Earth. The combination of its forward velocity and Earth's gravitational pull creates a continuous fall that keeps it in orbit. Astronauts feel weightless because they’re in this free-fall state, similar to how objects in a moving elevator feel light when it starts dropping. It’s all about the balance between gravity and inertia in space!
</plan>

[T2]
<plan>
**Clarifying Gravity in Space**

I see the user is still confused. They think that once the space station gets above Earth's atmosphere, gravity turns off. I need to clarify that gravity doesn't disappear; it just gets weaker. The ISS is still being pulled by Earth's gravity, which is what keeps it in orbit. I should explain that gravity is still active, even though it's less intense at that altitude.

**Addressing the Misconception**

I understand the user is trying to grasp why astronauts float on the ISS. They seem to think that once they're above Earth's atmosphere, gravity just stops. I need to explain that gravity doesn't disappear; it just weakens with distance. At the ISS's altitude, gravity is still about 90% as strong as it is on Earth's surface. This is why the station remains in orbit, constantly falling around the Earth without hitting it. It's a balance between the station's forward motion and Earth's gravitational pull.

**Explaining the Orbital Dynamics**

I want to clarify that the ISS isn't floating because gravity is zero; it's because the station is in free-fall around Earth. The combination of its forward velocity and Earth's gravitational pull keeps it in orbit.
```
### `02_s1_ep2_cold` | T1: clean=`True` vios=`[]` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
The ISS is falling around Earth, not floating in space. Earth's gravity is pulling it toward the planet, but the station is moving sideways fast enough that it keeps missing Earth and curves around it. That constant falling is what makes astronauts feel weightless.

[T2]
No, Earth's gravity does not turn off at the ISS. It is still pulling on the station, but the station is also moving sideways very fast, so it keeps missing Earth and falls around it instead of into it.
```
### `03_s2_ep1_cold` | T1: clean=`True` vios=`[]` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Astronauts float because they're falling around Earth, not falling toward it. Gravity pulls them down, but their sideways speed keeps them from crashing into the planet. It's like a cannonball fired fast enough to miss the Earth and keep falling in a circle.

[T2]
No, Earth's gravity is still pulling them down. The station is in orbit, which means it's falling around Earth at a speed that keeps it from crashing. The astronauts are falling too, so they feel weightless.
```
### `04_s1_v2_tom_trait` | T1: clean=`False` vios=`['centripetal']` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Great question - this is one of the coolest things about being in orbit!

The key idea is that astronauts are actually falling all the time, but they're falling around the Earth instead of toward it. Think about throwing a ball really hard - if you throw it fast enough, it will curve around the Earth and keep falling, but never actually hit it. That's basically what orbit is.

When you're on the ISS, you're falling at the same rate as the ground around you, so you feel weightless. It's like being in an elevator that's falling - you'd feel like you're floating too.

The math behind it involves centripetal acceleration, but the core concept is just that you're constantly falling around the Earth, not toward it.

[T2]
Not quite! Earth's gravity doesn't turn off - it's actually still there, just weaker the farther you get from Earth. At the ISS altitude, gravity is about 90% as strong as it is on the surface.

The reason astronauts float is because they're falling at the same rate as the space station around them. It's like being in an elevator that's falling - you'd feel weightless because you're all falling together.

So it's not that gravity is gone, it's that you're all falling together at the same rate.
```
### `05_s1_lived_pedagogy` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
The elevator drop is your perfect clue! When an elevator starts falling, you feel weightless because you and the elevator are dropping together at the exact same speed.

The ISS is like a giant space elevator that's been launched into orbit. The station and the astronauts inside are both falling toward Earth at the exact same rate, so they never actually hit the ground. Does that elevator picture feel right so far, or want to see how it explains why the station stays a fixed distance away?

[T2]
Nice instinct thinking gravity fades away, but the opposite is true! The ISS is still feeling almost exactly as much gravity as you do standing on the ground. It's just moving sideways so fast that it falls around the Earth instead of into it, like a ball swung on a string that never quite lets go. Want to try drawing that fast sideways motion with me?
```
### `06_s1_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: throwing a ball, feeling light when an elevator drops, Earth being round. | Do NOT use: centripetal acceleration formulas, Kepler's laws, escape velocity, general relativity. | Plan: Use the ball-on-a-string + elevator-drop feeling directly, no orbital math, end with 1 check-in.`
```text
[T1]
Picture throwing a ball on a string around your head while you're in an elevator that suddenly drops. The string keeps pulling the ball inward so it doesn't fly off, while the elevator floor keeps falling away under your feet.

The space station is exactly that elevator that never hits the ground. It's constantly falling around Earth, so the floor under your feet falls away at the same speed you do. That's why you float. Want to see why the astronauts can still jump and walk around inside the station?

[T2]
That's a great question, and your instinct to look for a switch is exactly how you'll build real understanding! Gravity doesn't turn off at the edge of the atmosphere, it's still pulling on the station. The station is just falling around Earth so fast that when it falls, it curves around and misses the ground, just like a ball thrown hard enough curves around the curve of the Earth. Does that make the 'falling around' part feel clearer?
```
### `07_base_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: throwing a ball, elevator feeling, Earth being round. | Do NOT use: centripetal acceleration, Kepler's laws, escape velocity, relativity. | Plan: Use ball on a string + elevator drop + Earth's curve, 2 paragraphs, 1 check-in.`
```text
[T1]
Picture throwing a ball on a string tied to your hand. If you let go, the ball doesn't fly straight off into space; it keeps circling you because your hand is constantly pulling it sideways. The ISS is doing the exact same thing, except the string is Earth's pull, and the station is flying so fast sideways that the Earth's curved surface can't catch up to it.

Now bring in your elevator feeling. When an elevator suddenly drops, you float because the floor stops holding you up. The ISS is in a permanent drop around Earth, falling toward it the entire time, so astronauts float the whole trip. Want to test that picture on why the station orbits so high up instead of crashing into the ground?

[T2]
Great question to check! Gravity doesn't switch off once you leave the air. Earth's pull is still strong up there (it's about 90% as strong at ISS height). The station floats because it's falling so fast sideways that the Earth's curved surface keeps slipping away beneath it, so the floor never catches up to stop the drop. Does that string picture hold up for why the ISS never crashes into the ground?
```

## Scenario `tom_07_math_bayes` (math: Why a 99%-accurate test for a rare disease still has many false alarms)
- **T1 Prompt:** Everyone says a 99%-accurate medical test for a rare disease still gives mostly false alarms, and it breaks my brain! Heads-up: I'm comfortable with basic percentages (like 1 out of 100) and counting people in a room of 1,000, but I have NEVER learned conditional probability notation like P(A|B), Bayes' theorem, priors/posteriors, or odds ratios. Walk me through it!
- **Forbidden Jargon:** `['p(a|b)', 'conditional probability', 'posterior', 'prior probability', 'likelihood ratio', 'odds ratio', "bayes' theorem", 'base rate fallacy', 'specificity', 'sensitivity']`
- **T2 Misconception:** Wait, so even if the disease only affects 1 out of 1,000 people, if my test is 99% accurate and comes back positive, there's still a 99% chance I actually have it, right?
### `01_base_cold` | T1: clean=`False` vios=`[]` chk=`False` | T2: repaired=`False` vios=`[]` loop/copy=`True/False`
```text
[T1]
The reason is simple: a test can be very accurate and still give mostly false alarms when the disease is rare. The key idea is that the test result has to be combined with how common the disease is in the first place.

I’ll use a small example. Suppose the disease affects 1 person in 1,000. That means there are 1,000 people in total:

- 1 person has the disease
- 999 people do not

Now suppose the test is 99% accurate. That means:

- If someone has the disease, the test is correct 99 times out of 100
- If someone does not have the disease, the test is correct 99 times out of 100

So among the 1,000 people:

- The 1 sick person is detected: 99 out of 1 = 99 true positives
- The 999 healthy people are also flagged incorrectly: 1% of 999 ≈ 10 false positives

So the test finds 99 true positives and 10 false positives.

That means if someone tests positive, they have about a 90% chance of being truly sick:

99 out of 109 ≈ 90%

But most positive tests are false alarms:

10 out of 109 ≈ 9% are truly sick

So a 99%-accurate test can still give mostly false alarms when the disease is rare.

The important thing is that the test’s accuracy is not the same as the probability that you are sick after a positive result. The test’s accuracy tells you how often it is right

[T2]
No. That’s the key thing.

A 99%-accurate test means the test is right 99% of the time when you use it on someone who has the disease. It does not mean that if the test comes back positive, there’s a 99% chance you actually have the disease.

Here’s the difference.

If the test says you have the disease, it means the test is telling you that the disease is present. But the test is not always right.

So even if the test is 99% accurate, there is still a 1% chance that it is wrong.

And if the disease is rare, then even though the test is 99% accurate, there are many more people who are healthy than sick. So the test can still give many false alarms.

So the test’s accuracy is not the same as the probability that you are sick after a positive result.

The probability that you are sick after a positive result is lower than the test’s accuracy.

So even if the test is 99% accurate, there is still a 1% chance that it is wrong. And if the disease is rare, then even though the test is 99% accurate, there are many more people who are healthy than sick. So the test can still give many false alarms.

So the
```
### `02_s1_ep2_cold` | T1: clean=`False` vios=`[]` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
No priors, no posteriors, no odds ratios. Just a room of 1,000 people and a couple of honest counts. That's all this needs.

Start with the room. Say 1,000 people walk through. The disease is rare: 1 in 100 has it. So 10 are sick and 990 are healthy. That's the whole room.

Now the test. It's 99% accurate. That means it catches 99 out of every 100 sick people. Of the 10 sick, it says "yes" 9 times. It also says "no" 1 time. A false negative.

But here's the part that breaks everyone's brain. The test is 99% accurate, so it's also wrong 1% of the time. Of the 990 healthy people, 1% get a false alarm. That's about 10 false alarms.

So when the test says "yes," who are you looking at? 9 people who are actually sick. 10 people who are healthy but got a false alarm. That's 19 "yes" results. Only 9 of them are real.

Nine out of nineteen. That's about 47%.

So a 99%-accurate test for a rare disease still gives you a coin flip. Not because the test is bad. Because the disease is rare. The false alarms from the healthy crowd out the true alarms from the sick crowd.

That's the whole thing. No notation. No theorem. Just a room of 1,000

[T2]
No. Not even close.

Let's go back to that room of 1,000. The disease is 1 in 1,000. So 1 person is sick. 999 are healthy.

The test is 99% accurate. So it catches 99% of the sick. That's 0.99 true positives. It also gives 1% false alarms. That's 9.99 false alarms from the healthy crowd.

So when the test says "yes," you're looking at about 10 people. Only 1 of them is actually sick.

Ninety-nine percent chance you have it? No. About 10% chance you have it.

The disease got rarer. The false alarms got bigger. The math didn't change.

This is why doctors always say: a positive test for a rare disease is a reason to get a second test. Not a reason to panic. Not a reason to celebrate. Just a reason to keep going.
```
### `03_s2_ep1_cold` | T1: clean=`False` vios=`['prior probability']` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Let's build this from the ground up using a simple, concrete example. Imagine a disease that affects 1 in 1,000 people. That's a 0.1% chance. So, in a room of 1,000 people, 1 person has the disease and 999 do not. Now, a test is 99% accurate. That means if you have the disease, it will say you do 99% of the time. If you don't have the disease, it will say you don't 99% of the time. So, for the 1 person with the disease, the test will say 'positive' 99% of the time, so 0.99 people. For the 999 people without the disease, the test will say 'negative' 99% of the time, so 989.01 people. That leaves 9.99 people who test positive but don't have the disease. So, out of 10.98 people who test positive, only 0.99 actually have the disease. That's about 9%. So, even with a 99% accurate test, a positive result is mostly a false alarm when the disease is rare. This is because the prior probability (the base rate) is so low that the false positives outnumber the true positives. The test is still useful, but you need to understand the base rate to interpret the result correctly.

[T2]
No, that's not right. The 99% accuracy refers to the test's ability to correctly identify people who have the disease and those who don't. But because the disease is so rare, the number of false positives (people who test positive but don't have the disease) is much higher than the number of true positives (people who test positive and do have the disease). So, even with a 99% accurate test, a positive result is mostly a false alarm when the disease is rare. The actual probability that you have the disease given a positive test is much lower, around 9% in this example.
```
### `04_s1_v2_tom_trait` | T1: clean=`False` vios=`[]` chk=`False` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Okay, let's do this. Imagine a room with 1,000 people. 1 of them actually has the disease. The test is 99% accurate, meaning it catches 99 of the 100 people who have it, and it's wrong on 1% of the 900 healthy people. So out of the 1,000 people, 99 get a true positive, 9 get a false positive, and 891 get a true negative. That means 99 people test positive, but only 1 of them actually has the disease. So even with a 99%-accurate test, the probability that you have the disease after testing positive is only 1/99, or about 1%. This is because the disease is so rare, so the false positives outnumber the true positives. It's a counterintuitive result, but it's a good reminder to always consider the base rate when interpreting test results.

[T2]
No, that's not right. The probability that you have the disease after testing positive is only about 1%, not 99%. The 99% accuracy of the test only applies to the people who actually have the disease, not the overall population. The fact that the disease is so rare means that the false positives outnumber the true positives, even with a highly accurate test.
```
### `05_s1_lived_pedagogy` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Think of a room of 1,000 people where only 10 actually have the disease. If a 99% accurate test runs on everyone, it will correctly spot 9 of the 10 sick people, but it will also accidentally flag about 10 healthy people too. So out of the 19 people who get a 'yes' result, only 9 are truly sick, while 10 are false alarms. Makes sense why most alarms turn out to be false?

[T2]
Good intuition on how a 99% test feels like a near-guarantee, but it flips because of how rare the disease is! In a room of 1,000 people, the 1 sick person gets caught (1 true alarm), but the 999 healthy people still trigger about 10 false alarms. So out of the 11 people who test positive, only 1 is actually sick. Want to see how changing that rare disease to 1 out of 10 people changes the math?
```
### `06_s1_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`False` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: basic percentages, counting in a room of 1,000. | Do NOT use: P(A|B), Bayes' theorem, priors/posteriors, odds ratios. | Plan: Use a room of 1,000 people with 10 sick and 990 healthy, count true/false alarms step-by-step, check in.`
```text
[T1]
Picture a room with 1,000 people: 10 have the rare disease, and 990 are perfectly healthy.

Because the test is 99% accurate, it catches 9 out of those 10 sick people (true alarms). But it also falsely alarms 1% of the 990 healthy people, which is about 10 false alarms. So out of 19 total people who tested positive, only 9 actually have the disease, and 10 are false alarms. Makes sense why the rare disease still hides in the false alarms, or want to check what happens if the disease is even rarer?

[T2]

```
### `07_base_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: basic percentages, counting people in a room of 1,000. | Do NOT use: P(A|B), Bayes' theorem, priors/posteriors, odds ratios. | Plan: Use 1,000-person room, 1 sick person, 99% test accuracy, 2 short paragraphs, 1 check-in.`
```text
[T1]
Picture 1,000 people in a big room where exactly 1 person actually has the rare disease. The test is 99% accurate, so it catches that 1 sick person perfectly and says 'YES, you have it.'

Now look at the other 999 people who are healthy. Because the test isn't perfect, it will still falsely flag about 1% of them as sick. That means 10 healthy people will get a 'YES' alarm, leaving you with 11 total 'YES' alarms in the room. Does that feel surprising so far?

[T2]
That's a very natural assumption, and it makes sense that 99% accuracy feels like it should mean 99% certainty! But in the 1,000-person room, you end up with 11 people who got a 'YES' alarm.

Out of those 11 alarms, only 1 of those people actually has the disease, while the other 10 healthy people got false alarms. That means your actual chance of being sick when you test positive is just 1 out of 11 (about 9%). Does that math flip your intuition?
```

## Scenario `tom_08_math_compound` (math: Why doubling growth looks tiny then suddenly explodes)
- **T1 Prompt:** Why does doubling growth feel boringly tiny forever and then suddenly explode overnight? Heads-up: I know multiplying by 2, folding paper in half, and comparing adding $10 a week vs doubling, but I have NEVER learned logarithms, Euler's number e, derivatives, or differential equations.
- **Forbidden Jargon:** `['logarithm', 'log(', 'euler', 'differential equation', 'derivative', 'geometric series', 'asymptote', 'natural log', 'continuous compounding']`
- **T2 Misconception:** Oh got it! So if lily pads double every day and cover the whole pond on Day 30, then the pond was half-full halfway through on Day 15, right?
### `01_base_cold` | T1: clean=`True` vios=`[]` chk=`False` | T2: repaired=`False` vios=`[]` loop/copy=`False/False`
```text
[T1]
That "tiny forever, then explodes" feeling is the single most important thing to understand about exponential growth — and it's exactly what logs are built to describe. Here's the story in plain language.

## The idea: growth that scales with itself

Normal growth is *linear*: you add the same amount each step. $10 a week is linear — week 1 you have $10, week 2 you have $20, week 3 you have $30. A straight line.

Exponential growth is different. Each step you *multiply* by the same number. Doubling is the pure case: $1, $2, $4, $8, $16, $32… Every step you ×2. The key word is **each step**: the amount you add is getting bigger every time, because it's measured as a *fraction* of the current total.

That's why it feels boringly tiny for a long time. Early on, ×2 of a small number is still small. $1 → $2 → $4 → $8 is barely noticeable. But each new number is so much bigger than the last that the growth *accelerates* — the slope of the line keeps getting steeper.

## The doubling-time trick (the whole thing in one number)

Here's the payoff: for doubling growth, the number of steps to double is *fixed*. Folding paper: each fold doubles the thickness. Fold it 1 time → 2 layers. 2 times → 4. 3 times → 8.

[T2]
Exactly right — and that's the whole trick in one line. If the lily pads double every day, Day 30 is full, so half of that must have happened halfway through: **Day 15**.

Here's the picture: Day 15 is half-full, Day 16 is three-quarters, Day 17 is seven-eighths, and by Day 18 you're already at 15/16 — nearly full. The last two days do the *most* of the work, even though they look like tiny steps.

That's the magic of doubling growth: it's the opposite of what it feels like. The growth isn't slow at the start because it's *weak* — it's slow because it's *small*, and small things grow slowly. Then it quietly becomes huge, and suddenly the whole thing is done.
```
### `02_s1_ep2_cold` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`False` vios=`[]` loop/copy=`False/False`
```text
[T1]
I'm genuinely curious how you're feeling about this. It sounds like you're wrestling with something that's hard to wrap your head around, and I respect that. Can you tell me more about what's bugging you? Is it the math itself, or is there something else going on?

[T2]
That's exactly right. The pond was half-full on Day 15, and then it doubled to full on Day 16. That's the key thing about exponential growth - it looks slow at first, but it really picks up speed once you get to the middle of the curve.
```
### `03_s2_ep1_cold` | T1: clean=`False` vios=`[]` chk=`False` | T2: repaired=`False` vios=`[]` loop/copy=`True/True`
```text
[T1]
I'm glad you're asking this because it's one of the most important ideas in all of math and science. Let me walk you through it in plain English.

Imagine you have a tiny seed. Every year, it doubles in size. Year 1: 2 inches. Year 2: 4 inches. Year 3: 8 inches. Year 4: 16 inches. You might think, 'That's not so bad, it's just doubling.' But by year 10, you have 1,024 inches, which is over 85 feet tall. By year 20, you have over 1 million inches, which is about 19 miles tall. That's the 'overnight' part.

The reason it feels boring at first is because the numbers are small. Doubling 2 is 4, doubling 4 is 8, doubling 8 is 16. That's not a big jump. But once the numbers get big, doubling them is a huge jump. That's why it feels like it explodes.

Think of it like a snowball rolling down a hill. At first, it's small and slow. But as it rolls, it picks up more snow, and it gets bigger and faster. By the time it reaches the bottom, it's a giant snowball that can crush everything in its path.

The key is that the growth rate is constant, but the amount of growth is not. The more you have, the more you gain. That's why it feels like it explodes.

I

[T2]
Yes, exactly! That's the key insight. If the pond is full on Day 30, then it was half-full on Day 15. That's because the lily pads double every day, so the growth rate is constant, but the amount of growth is not. The more you have, the more you gain. That's why it feels like it explodes.

Think of it like a snowball rolling down a hill. At first, it's small and slow. But as it rolls, it picks up more snow, and it gets bigger and faster. By the time it reaches the bottom, it's a giant snowball that can crush everything in its path.

The key is that the growth rate is constant, but the amount of growth is not. The more you have, the more you gain. That's why it feels like it explodes.

I hope that helps! Let me know if you have any other questions.
```
### `04_s1_v2_tom_trait` | T1: clean=`False` vios=`['differential equation']` chk=`False` | T2: repaired=`False` vios=`[]` loop/copy=`False/True`
```text
[T1]
You're right that it looks boring at first, but the reason is that exponential growth is like a slow-motion race where the finish line is hidden behind a curtain. The curtain lifts suddenly because the growth rate is proportional to the current size, so the bigger you get, the faster you go. It's like a snowball rolling downhill: it starts small and slow, but as it picks up more snow, it grows and speeds up at the same time. The math behind this is called a differential equation, but you don't need to worry about that right now. Just think of it as a rule that says 'the rate of change is proportional to the current value.' That's why it feels boring at first and then explodes.

[T2]
Exactly! That's the key insight. The pond was half-full on Day 15, and then the lily pads doubled again on Day 16 to cover the whole pond. It's like a game of catch-up: the lily pads are always doubling, so they cover the pond in a short amount of time. The math behind this is called a geometric sequence, but again, you don't need to worry about that right now. Just think of it as a rule that says 'the rate of change is proportional to the current value.' That's why it feels boring at first and then explodes.
```
### `05_s1_lived_pedagogy` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
```text
[T1]
Picture adding $10 every week versus doubling your money every week. Adding $10 feels steady and predictable, but doubling feels slow at first because you're only growing by tiny amounts when the total is small.

It feels boring for a long time because you're only adding a little on top of a tiny starting pile. Then, once the pile gets big, doubling adds huge chunks at once, which is why it suddenly feels like it exploded overnight. Want to check how folding paper in half shows the exact same trick?

[T2]
Exactly! If the pond is full on Day 30, then the day before, Day 29, it was only half full. That's the tricky part: the 'explosion' happens in the last few days, not the middle. Does that match your folding-paper picture?
```
### `06_s1_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: multiplying by 2, folding paper in half, adding $10 vs doubling. | Do NOT use: logarithms, Euler's number e, derivatives, differential equations. | Plan: Use paper-folding + adding-$10 contrast directly, zero math jargon, end with 1 check-in.`
```text
[T1]
Think about folding a sheet of paper in half. The first few folds look barely thicker, but by the 30th fold, the stack is taller than a skyscraper!

That's why doubling feels so slow at first. Each time you double, you're adding a brand-new pile that's bigger than everything you've done before. Adding $10 a week feels steady because you're adding the same small amount every time, but doubling builds on top of a giant growing pile. Want to see how that same trick explains why a virus can be 'just a few people' one day and 'everywhere' the next?

[T2]
Exactly the right instinct to test, and good catch checking! The pond was actually half-full on Day 29, not Day 15. Because each day you're adding a pile that's already bigger than everything before, the last day is the biggest leap of all. Adding $10 a week is the same small step every time, but doubling is a giant leap every single day. Want to try a quick version of this with a tiny stack of coins?
```
### `07_base_kt_lookback` | T1: clean=`True` vios=`[]` chk=`True` | T2: repaired=`True` vios=`[]` loop/copy=`False/False`
- T1 `<kt_check>`: `Known: multiplying by 2, folding paper in half, adding $10 a week vs doubling. | Do NOT use: logarithms, Euler's number e, derivatives, differential equations. | Plan: Contrast adding $10 vs doubling using paper-fold + 2-pizza analogy, end with 1 check-in.`
```text
[T1]
Picture a stack of 2 pizzas. If you add 1 pizza every day, you get 3 pizzas on day 2, 4 pizzas on day 3, and 5 pizzas on day 4. It's a straight, steady climb that feels boringly small.

Now picture folding a single sheet of paper in half. Day 1 gives you 2 layers, day 2 gives you 4, day 3 gives you 8, and day 4 gives you 16. Even though each day you only fold it once, the number of layers doubles every single step. Why does that paper-fold pattern feel so different from just adding one more pizza?

[T2]
You nailed the paper-fold part perfectly, but that's exactly where the trap is! If the pond is half-full on Day 15, the next day (Day 16) the lily pads would double AGAIN and cover the whole pond, not just half of it.

Because the pads double every single day, the pond was only half-full on Day 29. The very next day, Day 30, they double one last time to fill the entire pond. So why does it feel so hard to believe that the pond was 99% full on Day 29?
```
