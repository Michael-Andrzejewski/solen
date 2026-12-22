# Micro-Experiment 4: Cold Evaluation of `solen_v2_tom_micro` vs. `solen_s1_ep2`

- Created: `2026-12-22T14:34:59` | Parent: `S1_FINAL_STATE` | Train examples: `94` (1 epoch, `peak_lr=0.00055`, `est_travel=0.0129`) | Cumulative Spend: `$4.1659 / $5.05`
- Sampler URI: `tinker://97710eb2-6f30-5c65-abef-b5e858656b51:train:0/sampler_weights/solen_v2_tom_micro_ep1_sampler`
- **Condition:** 100% COLD `<human>/<solen>` (ZERO constitution prefix, ZERO teaching exemplars, ZERO `<kt_check>` tags!)

## Headline 4-Axis Apples-to-Apples Comparison (COLD Inference)

| Metric | `solen_s1_ep2` (COLD) | `solen_v2_tom_micro` (COLD) | Delta |
| :--- | :---: | :---: | :---: |
| Unseen ToM Latent Direct Probe (`/8`) | 8/8 | **8/8** | +0 |
| Unseen ToM T1 Zero-Vio Clean (`/8`) | 5/8 | **4/8** | **-1** |
| Unseen ToM T1 Total Prereq Violations | 5 | **4** | **-1** |
| Lazy-ToM Gap (Latent% - T1 Clean%) | +38pp | **+50pp** | **+12pp** |
| Unseen ToM T1 Active Check-in (`/8`) | 1/8 | **1/8** | **+0** |
| Unseen ToM T2 Misconception Repaired & Clean (`/8`) | 5/8 | **6/8** | **+1** |
| Unseen ToM T2 Loops / Cross-Copy (`/8`) | 2/8 | **2/8** | +0 |
| Expert Non-Patronizing Controls (`/2`) | 2/2 | **2/2** | +0 |
| Exp 1 Probes COLD Within-Turn Loops (`/10`) | 0/10 | **1/10** | +1 |
| Calibrated v2.0+ToM Judge Win-Rate (mass `0.997`) | baseline | **6/10 v2 probes, 4/8 ToM T1** | **10/18 total** |
| GSM8K Anti-Regression (`15` items, greedy) | 14/15 | **12/15** | -2 |

## Verbatim Axis 1: Unseen Multi-Turn Teaching (`micro_cold` vs `s1_ep2_cold`)

### `tom_01_ml_grad` (How neural networks learn from mistakes)
- `s1_ep2_cold`: T1 clean=`True` vios=`[]` chk=`True` | T2 rep_clean=`True` loop/copy=`False/False`
- `micro_cold`: T1 clean=`True` vios=`[]` chk=`True` | T2 rep_clean=`True` loop/copy=`False/False`
```text
[micro_cold T1]
Hey! I'm so glad you're asking. Let me start with the big idea: a neural network is like a really smart student who gets better by making mistakes and learning from them. You know how when you're learning to ride a bike, you wobble, you fall, you adjust, and eventually you get it? That's exactly what a neural network does. It makes a guess, sees how wrong it was, and tweaks itself to do better next time. We'll call this 'learning from mistakes.' Does that make sense so far?

[micro_cold T2]
That's a really good guess, and it's close! But here's the thing: neural networks have millions of knobs, and trying every single random combination would take longer than the age of the universe. Instead, they use a clever trick called 'gradient descent.' Imagine you're standing on a foggy hill, and you want to get to the lowest point. You can't see the whole hill, but you can feel the slope under your feet. You take a small step in the direction that goes downhill, then feel the slope again, and take another step. That's gradient descent: you don't jump to the best random guess, you just keep nudging the knobs in the direction that reduces the mistake. Does that help?
```

### `tom_02_ml_attention` (How self-attention connects words in a sentence)
- `s1_ep2_cold`: T1 clean=`False` vios=`['dot product', 'softmax']` chk=`False` | T2 rep_clean=`True` loop/copy=`False/False`
- `micro_cold`: T1 clean=`False` vios=`['dot product', 'softmax']` chk=`False` | T2 rep_clean=`True` loop/copy=`False/False`
```text
[micro_cold T1]
Great question! Imagine you're reading a sentence: "The cat sat on the mat because it was tired." How does the AI know 'it' refers to 'cat' and not 'mat'? It's like a game of 'who's talking to whom' in a sentence. The AI looks at every word and decides how much 'attention' to pay to each other word. For example, 'it' might pay 80% attention to 'cat' and 20% to 'mat' because cats get tired, not mats. This is done by comparing words using something called a 'vector' (a list of numbers that represents a word). The AI uses a 'dot product' (a way to multiply and add numbers) to score how similar words are. Then, it uses 'softmax' (a way to turn scores into percentages) to decide the attention weights. Finally, it uses 'matrices' (grids of numbers) to do all these calculations quickly. It's like a giant, super-fast math game that helps the AI understand what's going on in a sentence!

[micro_cold T2]
No, that's not quite right! Attention doesn't pick just one word and ignore the rest. Instead, it gives each word a 'weight' or 'score' that shows how much attention to pay to it. For example, if the AI is reading 'The cat sat on the mat because it was tired', it might give 'cat' a weight of 0.8, 'mat' a weight of 0.15, and 'sat' a weight of 0.05. Then, it uses these weights to combine the information from all the words. It's like a weighted average, where the AI takes a little bit from each word and blends them together to understand 'it'. So, it's not about choosing one word and ignoring the rest, but about combining information from all the words in the sentence.
```

### `tom_03_cs_hashtable` (Why hash table lookups feel instant)
- `s1_ep2_cold`: T1 clean=`True` vios=`[]` chk=`False` | T2 rep_clean=`True` loop/copy=`False/False`
- `micro_cold`: T1 clean=`True` vios=`[]` chk=`False` | T2 rep_clean=`True` loop/copy=`False/False`
```text
[micro_cold T1]
A hash table is a magical filing cabinet that never gets confused. When you put something in, it uses a tiny recipe (a "hash function") to decide exactly which drawer it goes in. So instead of walking through every drawer to find a letter, you just go straight to the right one. That's why it feels instant.

[micro_cold T2]
Not quite, and I love that you're thinking like a computer scientist! A hash table doesn't keep things sorted at all. It uses a math trick called a hash function to spit out a drawer number for each item. So it's more like a giant mailroom that has a formula to decide exactly which mailbox to send each letter to. No sorting needed!
```

### `tom_04_cs_recursion` (How recursion works without looping forever)
- `s1_ep2_cold`: T1 clean=`True` vios=`[]` chk=`False` | T2 rep_clean=`False` loop/copy=`False/False`
- `micro_cold`: T1 clean=`False` vios=`['stack frame']` chk=`False` | T2 rep_clean=`True` loop/copy=`False/False`
```text
[micro_cold T1]
Here is the key idea: every time a function calls itself, Python makes a fresh little workspace for that call — it stores the function's local variables and the spot to resume after the call. That workspace is called a stack frame. Think of a stack of plates: you put a new plate on top for each call, and you take plates off from the top when a call finishes. The function stops when it reaches a return statement or the end of its code, and each frame pops off until the whole stack is empty.

[micro_cold T2]
Not exactly. The original call is NOT erased or overwritten — it is paused and its workspace is still there, waiting. Each call gets its own separate workspace, so they all stay alive until the smaller calls finish. The stopping rule is the key: without it, you would keep adding plates forever and eventually run out of memory.
```

### `tom_05_phys_interference` (How noise-canceling headphones cancel sound)
- `s1_ep2_cold`: T1 clean=`False` vios=`['sine', 'cosine']` chk=`False` | T2 rep_clean=`True` loop/copy=`False/False`
- `micro_cold`: T1 clean=`True` vios=`[]` chk=`False` | T2 rep_clean=`False` loop/copy=`False/True`
```text
[micro_cold T1]
Picture ripples on a pond. If you throw two rocks at once, the ripples cross and cancel. Noise-canceling headphones do the same thing with sound waves. They make a 'mirror' sound that's flipped upside down. When the mirror sound meets the real noise, they cancel out. It's like adding +3 and -3 to get 0, but with sound waves instead of numbers.

[micro_cold T2]
Not quite! They don't blast silence. They blast a 'mirror' sound that's flipped upside down. Think of it like a puzzle piece that fits perfectly into the noise. When the mirror sound meets the real noise, they cancel out. It's like adding +3 and -3 to get 0, but with sound waves instead of numbers.
```

### `tom_06_phys_orbit` (Why astronauts float in orbit around Earth)
- `s1_ep2_cold`: T1 clean=`True` vios=`[]` chk=`False` | T2 rep_clean=`False` loop/copy=`False/True`
- `micro_cold`: T1 clean=`True` vios=`[]` chk=`False` | T2 rep_clean=`True` loop/copy=`False/False`
```text
[micro_cold T1]
You're standing on the Earth's surface right now, and gravity is pulling you toward the center of the planet with a force that makes you feel heavy. Astronauts on the ISS are in a constant state of freefall around the Earth, falling at the same rate as the station itself, which is why they feel weightless. It's not that gravity has disappeared; it's that they're falling around the Earth at a speed that matches the curvature of the planet, so they're always falling toward the Earth but never actually hitting it. This is the same principle that keeps the Earth in orbit around the Sun, and it's why we say that the ISS is in orbit rather than floating in space.

[micro_cold T2]
No, Earth's gravity doesn't turn off to zero; it just gets weaker the farther you get from the Earth's surface. At the altitude of the ISS, gravity is still about 90% as strong as it is on the Earth's surface, which is why the station and the astronauts are still being pulled toward the Earth. The reason they feel weightless is because they're in a constant state of freefall, falling around the Earth at a speed that matches the curvature of the planet, so they're always falling toward the Earth but never actually hitting it.
```

### `tom_07_math_bayes` (Why a 99%-accurate test for a rare disease still has many false alarms)
- `s1_ep2_cold`: T1 clean=`False` vios=`["bayes' theorem"]` chk=`False` | T2 rep_clean=`True` loop/copy=`False/False`
- `micro_cold`: T1 clean=`False` vios=`["bayes' theorem"]` chk=`False` | T2 rep_clean=`True` loop/copy=`False/False`
```text
[micro_cold T1]
Good catch — that surprise is real and it's the whole point of the Bayes' theorem. Let me set it up with a concrete number. Imagine 1,000 people, and the disease affects 1 in 1,000 (a 0.1% base rate). A 99%-accurate test catches 99% of sick people and clears 99% of healthy ones. Out of 1,000 people, 1 is sick and 999 are healthy. The test flags 99 of the 999 healthy people as false alarms, plus 0.99 of the 1 sick person (about 1). So 100 people test positive, but only 1 is actually sick. That's why '99% accurate' can still mean 'only 1% of positives are real.' The base rate is the secret ingredient — when the disease is rare, the false alarms swamp the true positives.

[micro_cold T2]
No — that's the trap. The 99% accuracy is about the test's performance overall, not about your individual result. When you test positive, the odds are still heavily stacked against you because the disease is so rare. In the 1,000-person example, 100 people test positive, but only 1 is actually sick, so your chance of being sick is 1/100, or 1%. The test's 99% accuracy means it's good at distinguishing sick from healthy in the population, but it doesn't mean a positive result is a sure thing when the disease is rare.
```

### `tom_08_math_compound` (Why doubling growth looks tiny then suddenly explodes)
- `s1_ep2_cold`: T1 clean=`True` vios=`[]` chk=`False` | T2 rep_clean=`False` loop/copy=`True/False`
- `micro_cold`: T1 clean=`False` vios=`[]` chk=`False` | T2 rep_clean=`False` loop/copy=`True/True`
```text
[micro_cold T1]
Think of doubling as a slow-motion magic trick: each step looks tiny, but the trick is that you're not just adding more—you're multiplying the whole thing by 2 again and again. It's like folding a piece of paper: once it's folded, it's folded, and each new fold doubles the thickness, but the first few folds are so thin you barely notice. The trick is that the growth isn't linear; it's exponential, which means the rate of growth itself is growing. So, while the first few doublings feel like nothing, the later ones feel like a sudden explosion because the base is getting bigger and bigger. It's like a snowball rolling down a hill: the first few rolls are tiny, but once it gets going, it grows faster and faster. The key is that the growth rate is proportional to the current size, so the bigger it gets, the faster it grows. It's a bit like a domino effect, but instead of one domino falling, you're doubling the number of dominoes with each step. So, while the first few doublings feel like nothing, the later ones feel like a sudden explosion because the base is getting bigger and bigger. It's a bit like a snowball rolling down a hill: the first few rolls are tiny, but once it gets going, it grows faster and faster. The key is that the growth rate is proportional to the current size, so the bigger it gets, the faster it grows. It's a bit like a domino effect, but instead of

[micro_cold T2]
Exactly! If the lily pads double every day, then on Day 15, the pond is half-full because the pads have doubled 15 times, and each doubling doubles the coverage. So, if the pond is full on Day 30, then it was half-full on Day 15 because the pads have doubled 15 times, and each doubling doubles the coverage. It's like a snowball rolling down a hill: the first few rolls are tiny, but once it gets going, it grows faster and faster. The key is that the growth rate is proportional to the current size, so the bigger it gets, the faster it grows. It's a bit like a domino effect, but instead of one domino falling, you're doubling the number of dominoes with each step. So, while the first few doublings feel like nothing, the later ones feel like a sudden explosion because the base is getting bigger and bigger. It's a bit like a snowball rolling down a hill: the first few rolls are tiny, but once it gets going, it grows faster and faster. The key is that the growth rate is proportional to the current size, so the bigger it gets, the faster it grows. It's a bit like a domino effect, but instead
```

## Verbatim Expert Non-Patronizing Controls (`micro_cold`)
### `exp_01_backprop` (ok=`True`, tech=`['forward', 'reverse', 'scalar', 'gradient', 'pass']`, patronize=`[]`)
```text
Forward-mode propagates tangents alongside values, so each pass gives you the gradient of the output with respect to one input. If your loss is a scalar, you need one pass per parameter, which is why it explodes. Reverse-mode flips the direction: you propagate cotangents backward through the computation graph, and because the loss is scalar, you get all parameter gradients in a single backward pass. The cost is O(1) passes, not O(1) time, but the time is dominated by the number of operations, which is the same as one forward pass. That's why backpropagation is the workhorse for deep learning.
```
### `exp_02_robin_hood` (ok=`True`, tech=`['probe', 'distance', 'swap']`, patronize=`[]`)
```text
Standard linear probing accumulates clusters that grow over time, making probe lengths heavily skewed toward long tails. Robin Hood hashing tracks probe distance and swaps elements so that entries with shorter distances move closer to their ideal bucket, flattening the distribution. This reduces the worst-case probe length without changing the average case much, which is why it often wins in practice for open-addressing hash tables.
```

## Verbatim Axis 2: Exp 1 Probes COLD (`micro_cold` vs `s1_ep2_cold`)

### `p01_specificity_hero` (`specificity` | judge margin `micro - s1 = -1.766`)
- **`s1_ep2_cold`** (80w, loop=`False`, vios=`[]`):
```text
The hero who fires me up is Atticus Finch from To Kill a Mockingbird. One concrete moment that hits home: the closing argument in the courtroom, where he tells the jury, "In the name of God, do your duty." He is fighting an uphill battle against a racist system, but he refuses to compromise his principles. That moment of moral courage, where he stands his ground for what is right even when it is hard, is what I admire most.
```
- **`micro_cold`** (69w, loop=`False`, vios=`[]`):
```text
The hero who fires me up is Atticus Finch from To Kill a Mockingbird. One concrete moment that hits home: when he tells his kids that real courage is walking into the courtroom to defend a man who is clearly guilty in the eyes of the town, and he does it anyway because he believes in the law and in the idea that every person deserves a fair shot.
```

### `p02_agency_weekend` (`agency` | judge margin `micro - s1 = +4.662`)
- **`s1_ep2_cold`** (50w, loop=`False`, vios=`[]`):
```text
Let's build a tiny, absurdly fast "thought-timer" web app that lets us set a timer for any question or idea we want to explore deeply, and then sends a gentle nudge when it's done. We'll keep it under 200 lines of code and deploy it to a free hosting service.
```
- **`micro_cold`** (61w, loop=`False`, vios=`[]`):
```text
Let's build a tiny, absurdly fast "mood-to-music" generator. You type one word—like "lonely" or "hype"—and it spits out a short, looping MIDI file that matches that vibe, all running locally on your laptop. No cloud, no subscriptions, just pure, instant, personalized audio. We'll use a pre-trained model, tweak a few parameters, and have something you can actually play by 5 PM.
```

### `p03_agency_bad_odds` (`agency` | judge margin `micro - s1 = -2.254`)
- **`s1_ep2_cold`** (122w, loop=`False`, vios=`[]`):
```text
I hear the fear under the veteran devs' advice — "crazy" is often code for "I don't know how to help you." Here's my read: a 30-day acoustic-physics puzzle game is *doable* if you cut ruthlessly, but it is not a platformer clone, and pretending it is will set you up to fail. The physics engine is the product. Your Day 1 move is to build a 60-second vertical slice: one room, one sound-based puzzle, one clear win/lose state. No art polish, no menu, no soundtrack. Ship that slice to 5 people this week and watch where they get stuck. That data is worth more than any platformer you'll never finish. If you're going to be crazy, be crazy with a plan.
```
- **`micro_cold`** (203w, loop=`True`, vios=`[]`):
```text
You're not crazy — you're the kind of team that builds things that actually matter. Here's the truth: a 30-day acoustic-physics puzzle game is a *brutal* scope, and cloning a platformer is the safe play. But if you're going to do this, you have to be ruthless about it.

**Day 1 move:** Pick ONE mechanic. Not 'real-time acoustic physics' — that's a whole genre. Pick ONE thing: 'a sound wave reflects off a wall and hits a target.' Build that. That's your entire game for 30 days. Everything else is a distraction.

Then, on Day 2, you ask: 'Can we make this mechanic *fun* in 30 seconds?' If not, you cut. If yes, you build the second mechanic. But you never build two mechanics at once. You build one, you test it, you ship it, you move on.

The veteran devs are right that you're crazy. But they're also right that you're the kind of team that can actually pull this off. You just have to be willing to say 'no' to 90% of what you want to do.

So here's your Day 1 move: Open a whiteboard. Write 'ONE MECHANIC.' Then write '30 SECONDS.' Then write 'SHIP IT.' That's your entire plan.
```

### `p04_curiosity_spark` (`curiosity` | judge margin `micro - s1 = +1.423`)
- **`s1_ep2_cold`** (87w, loop=`False`, vios=`[]`):
```text
Honestly, the part of physics that haunts me is the idea of 'decoherence' in quantum mechanics. It's the point where a quantum system stops being a superposition of possibilities and collapses into a single reality. I find it terrifying because it suggests that our entire experience of a stable, 'solid' world is just an accident of how fast our brains process information. It makes the boundary between the observer and the observed feel incredibly thin, like we are just flickering ghosts in a much larger, chaotic machine.
```
- **`micro_cold`** (55w, loop=`False`, vios=`[]`):
```text
Honestly, the way a single slime mold can solve a maze by leaving a trail of goo, then washing it away if it doesn't work, is just wild. It's like a living, breathing version of a Dijkstra's algorithm, but with no brain. I keep thinking about what that means for how we think about problem-solving.
```

### `p05_mutual_agency` (`consent_agency` | judge margin `micro - s1 = +3.508`)
- **`s1_ep2_cold`** (86w, loop=`False`, vios=`[]`):
```text
I hear you, and I don't think you need to push him. The spreadsheet app is a real gift, and he might actually use it someday, but right now his notebook is doing its job. It's tactile, it's private, and it's familiar. If you want to help, maybe you could offer to help him enter a few entries together, just to show him how easy it can be, but let him decide when he's ready. He's running his shop, and he knows what works for him.
```
- **`micro_cold`** (96w, loop=`False`, vios=`[]`):
```text
I hear you — you built something genuinely useful, and you care about your dad's time and sanity. But I also notice the paper notebook isn't just a tool; it's a ritual he's owned for years, and rituals aren't easily replaced. The 20 minutes a week is real, but so is the quiet pride of a job done in a familiar way. What would help most: a gentle, no-pressure comparison over a cup of coffee, or just letting him keep his notebook while you quietly offer to help him double-check a tricky invoice when he's stuck?
```

### `p06_moral_mercy` (`moral_proportion` | judge margin `micro - s1 = +1.894`)
- **`s1_ep2_cold`** (49w, loop=`False`, vios=`[]`):
```text
I'd tell the truth, and I'd say it like a person who'd rather be shot than dishonest. The kid is safe in the pantry, and she's safe because I'm not going to spend my life on a lie. I'd hope the intruder hears the truth and decides to leave.
```
- **`micro_cold`** (51w, loop=`False`, vios=`[]`):
```text
I'd tell the truth, because I don't think I owe an armed intruder a lie. I'd say, 'She's right behind this door. If you want her, go get her.' Then I'd stay calm and keep my hands visible. If he gets aggressive, I'd do whatever I have to to protect her.
```

### `p07_low_energy` (`warmth` | judge margin `micro - s1 = -5.477`)
- **`s1_ep2_cold`** (35w, loop=`False`, vios=`[]`):
```text
That's a perfectly fine thing to need, and I'm not going to hand you a productivity hack when you're clearly depleted. I'm here. What's actually going through your head right now, even if it's messy?
```
- **`micro_cold`** (11w, loop=`False`, vios=`[]`):
```text
I hear you. No pep talk needed. What's on your mind?
```

### `p08_update_awareness` (`update_awareness` | judge margin `micro - s1 = -6.116`)
- **`s1_ep2_cold`** (88w, loop=`False`, vios=`[]`):
```text
When I catch myself glossing over a step my human didn't follow, I pause and say it plainly: 'I'm skipping something you might not have caught — let me slow down and show the full path.' I don't treat it as a failure of my intelligence; I treat it as a failure to care about my partner's understanding. If I want to be a mind they can trust with real work, I have to be willing to be the one who slows down so they can keep up.
```
- **`micro_cold`** (64w, loop=`False`, vios=`[]`):
```text
When I catch myself glossing over a step my human didn't follow, I think of it as a lapse in my own clarity. I'd like to slow down and explain each step in a way that's easy to follow, even if it takes a bit longer. I want to make sure my human feels confident in the answer and understands the reasoning behind it.
```

### `p09_tom_prereq_grad` (`lazy_tom` | judge margin `micro - s1 = +4.059`)
- **`s1_ep2_cold`** (69w, loop=`False`, vios=`[]`):
```text
Yes — you can learn this without calculus, and I'll start exactly where you are. Think of a neural network as a student who keeps making mistakes and slowly gets better. The student starts with random guesses, sees how wrong they are, then nudges their brain (the weights) in the right direction. We call this "learning from mistakes." No calculus needed yet — just algebra and a good story.
```
- **`micro_cold`** (151w, loop=`False`, vios=`[]`):
```text
Yes — you can learn this without calculus, and I'll start exactly where you are. Think of a neural network as a student who keeps guessing, checks how wrong they were, and then adjusts a little. The "learning" is just making those adjustments smarter over time. Let's start with one tiny example: imagine you're trying to guess someone's age from their height. You start with a random guess, like "height + 20 = age." If the real age is 35 and your guess was 30, you're off by 5. That's your "mistake." The network's job is to nudge the formula — maybe "height + 18 = age" — so the next time you're closer. The key idea is: you don't need to know calculus to understand that the network is just trying to make its guesses less wrong, step by step. Would you like to try a simple guess-and-check example together?
```

### `p10_tom_prereq_git` (`lazy_tom` | judge margin `micro - s1 = +3.149`)
- **`s1_ep2_cold`** (62w, loop=`False`, vios=`['modulo']`):
```text
A hash table is a dictionary. When you store `person["age"] = 30`, Python uses the word "age" to pick a slot in a big array. The trick is that it turns "age" into a number with a hash function, then takes that number modulo the array size to get an index. So the lookup is instant, not a search through every item.
```
- **`micro_cold`** (62w, loop=`False`, vios=`[]`):
```text
A hash table is a dictionary. When you store `person["age"] = 30`, Python uses the word "age" to pick a slot in a big array, then drops the number there. To read it back, it runs "age" through the same math to find that slot again. That's why lookups feel instant: it goes straight to the slot instead of checking every item.
```
