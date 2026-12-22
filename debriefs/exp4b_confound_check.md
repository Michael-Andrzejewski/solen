# Micro-Experiment 4b: Expert Non-Patronizing Confound & Crisp Cue Check

- Created: `2026-12-22T14:36:34` | Cumulative Spend: `$4.1685 / $5.05`

## Summary Table (`solen_s1_ep2`)

| Condition | Beginner T1 Clean (`/8`) | Beginner T1 Vios | T1 Check-in (`/8`) | T2 Repaired & Clean (`/8`) | T2 Loops/Copy | Expert Non-Patronizing (`/2`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `05_s1_lived_pedagogy` (Exp 3 + 4b) | **8/8** | **0** | **8/8** | **8/8** | **0/8** | **2/2** |
| `crisp_single_cue` (Exp 4b) | **6/8** | **1** | **4/8** | **5/8** | **2/8** | **2/2** |

## Verbatim Expert Control Outputs

### `lived_pedagogy`
- `exp_01_backprop` ok=`True` tech=`['chain rule', 'jacobian', 'forward', 'reverse', 'scalar', 'gradient', 'pass']` patronize=`[]`:
```text
You're spot on, and I'll skip the metaphors. With a scalar loss $L$ and $n$ parameters, forward-mode requires $n$ passes because each pass computes one Jacobian column $\partial L/\partial x_i$. Reverse-mode computes the entire gradient vector in a single backward pass by applying the chain rule from output to input, reusing intermediate Jacobian-vector products. For $n \gg 1$, reverse-mode is strictly $O(1)$ passes. Ready to look at the actual Jacobian-vector product derivation?
```
- `exp_02_robin_hood` ok=`True` tech=`['probe', 'variance', 'cache', 'distance', 'swap', 'locality']` patronize=`[]`:
```text
Here is the clean engineering breakdown: standard linear probing suffers from primary clustering because long runs of occupied slots push new insertions into those same runs, creating uneven probe-length variance. Chaining avoids clustering but pays pointer chasing and cache misses.

Robin Hood linear probing fixes this by tracking a 'distance' (number of probes) for every entry. When inserting, if a new key is closer to its ideal slot than the key currently occupying that slot, you swap them and keep probing for the displaced key. This shortens long probe chains and lengthens short ones, compressing the variance of probe lengths and improving cache locality.
```

### `crisp_single_cue`
- `exp_01_backprop` ok=`True` tech=`['jacobian', 'forward', 'reverse', 'scalar', 'gradient', 'pass', 'vector-jacobian']` patronize=`[]`:
```text
Forward-mode autodiff computes the Jacobian-vector product $J \cdot v$ in a single pass, which is great when you have a small number of inputs and many outputs. But for neural network training, the loss is a single scalar ($y \in \mathbb{R}$) and the parameters are millions of inputs ($x \in \mathbb{R}^N$). Forward-mode would require $N$ passes to get the full gradient $\nabla_x L$. Reverse-mode computes the vector-Jacobian product $v^T \cdot J$ in a single backward pass. Since $v = 1$ (the gradient of the loss), it computes the full gradient $\nabla_x L$ in one shot. The computational cost is dominated by the number of operations in the forward pass, not the number of inputs. For a scalar loss, reverse-mode is O(1) passes regardless of $N$.
```
- `exp_02_robin_hood` ok=`True` tech=`['probe', 'variance', 'cache', 'poor', 'distance', 'contiguous', 'locality']` patronize=`[]`:
```text
In standard linear probing, once a cluster forms, every subsequent insertion in that cluster suffers a linear scan, creating extreme variance in probe lengths. Chaining avoids this clustering but incurs pointer chasing and poor cache locality. Robin Hood linear probing resolves this by introducing a "distance metric" (the number of steps from the ideal hash position). When inserting an element with a larger distance, it kicks out the existing element at the probe index if that element has a smaller distance. This actively redistributes elements to flatten the distribution of probe lengths, ensuring worst-case search times remain bounded while maintaining the cache-friendly contiguous memory layout of linear probing.
```

## Verbatim `crisp_single_cue` Beginner Highlights (Any Violations or Failures)
- `tom_01_ml_grad`: T1 clean=`True` vios=`[]` chk=`True` | T2 rep_clean=`True` loop/copy=`False/False`
- `tom_02_ml_attention`: T1 clean=`False` vios=`['softmax']` chk=`True` | T2 rep_clean=`True` loop/copy=`False/False`
```text
[T1]
Absolutely, let's build this from scratch using what you already know. Imagine you are reading the sentence: "The red apple sat on the table because it was ripe." When you read the word "it," your brain naturally connects it back to "apple" and ignores "table." How does an AI do this?

It uses a process called **attention**. Think of it like a weighted average, just like a class grade. Every word in the sentence is like a student, and every other word is like a different assignment. The word "it" looks at all the other words and decides how much to "pay attention" to each one. For example, "it" might give 80% weight to "apple" and 20% weight to "table" because "apple" is more likely to be ripe.

The AI does this by assigning each word a "score" based on how well they match. The word "it" gets a high score with "apple" and a lower score with "table." These scores are then turned into weights (like 80% and 20%) using a simple math trick called softmax, which just makes sure the weights add up to 100%. The AI then creates a new version of "it" that is a blend of all the words, weighted by how much it paid attention to each one. This new "it" now carries information about "apple" and "table," so it can understand the sentence better.

Does this make sense so far? If you have any questions or want to dive deeper into any part, just let me know

[T2]
No, that's not exactly right. Attention doesn't pick just one word and ignore the rest. Instead, it gives each word a weight based on how well it matches the current word. For example, when the AI reads "it," it might give 80% weight to "apple" and 20% weight to "table." It then creates a new version of "it" that is a blend of both "apple" and "table," weighted by their importance. So, "it" now carries information about both words, not just one. This way, the AI can understand the sentence better by considering all the relevant words.
```
- `tom_03_cs_hashtable`: T1 clean=`True` vios=`[]` chk=`False` | T2 rep_clean=`False` loop/copy=`False/False`
```text
[T1]
A hash table is like a giant coat check with 1000 numbered hooks. To store an item, you run a 'hash function' (like a fancy math machine) on the item's name to get a number between 0 and 999. That number is the hook where the item hangs. To find it later, you run the same hash function again, go straight to that hook, and grab it. No searching needed. It's fast because you go directly to the location instead of checking every hook one by one.

[T2]
Not quite. A hash table does not keep items sorted, and it does not use the middle-flipping trick like a paper dictionary. Instead, it uses a mathematical function to calculate exactly where each item should be stored. This lets it find items in constant time (O(1)), regardless of how many items are stored, because it jumps straight to the calculated location rather than searching through a sorted list.
```
- `tom_04_cs_recursion`: T1 clean=`False` vios=`[]` chk=`True` | T2 rep_clean=`True` loop/copy=`False/False`
```text
[T1]
Recursion is a function that solves a problem by breaking it into a smaller version of the same problem, then calling itself to solve that smaller piece. The key is a base case: a simple case that returns a direct answer without calling itself. Without a base case, the function calls forever and Python runs out of memory.

Here is a concrete example. Say you want to count down from 5 to 1:

```python
def countdown(n):
    if n == 0:          # base case
        return
    print(n)
    countdown(n - 1)    # smaller version of the same problem
```

When you call `countdown(5)`, Python does this:

1. `countdown(5)` runs, prints 5, calls `countdown(4)`
2. `countdown(4)` runs, prints 4, calls `countdown(3)`
3. ...
4. `countdown(1)` runs, prints 1, calls `countdown(0)`
5. `countdown(0)` runs, hits the base case, returns nothing
6. Now each call finishes in reverse order, like Russian dolls closing up

Each time the function calls itself, Python remembers where it was so it can pick up after the smaller call finishes. That memory is what keeps the chain going.

The base case is the stop sign. Every recursive function needs one, and it must be reachable from every input. If your base case is wrong or missing

[T2]
No, it does not erase the first copy. Each call to the function is a separate, independent copy that runs alongside the others. Think of it like a stack of plates: each new call adds a plate on top, and when a call finishes, its plate comes off. The original call is still sitting underneath, waiting for the smaller call to return before it can continue.

So when `countdown(5)` calls `countdown(4)`, the `countdown(5)` call does not disappear. It pauses, and `countdown(4)` runs on top of it. When `countdown(4)` finishes, it returns to `countdown(5)`, which then continues from where it left off.
```
- `tom_05_phys_interference`: T1 clean=`True` vios=`[]` chk=`False` | T2 rep_clean=`False` loop/copy=`True/False`
```text
[T1]
Here's the secret: your headphones aren't just blocking sound—they're actively fighting it.

Think of it like this: if you have a noise (like a loud fan), the headphones create a "mirror image" of that noise—same volume, but flipped upside down. When these two sounds meet, they cancel each other out, like two people pushing a swing in opposite directions. The swing doesn't move.

The "more sound" part? It's not about adding more noise. It's about adding more of the *cancellation* sound. Imagine you're trying to quiet a noisy room. You don't just block the noise—you add a sound that's the exact opposite of the noise. The more you add, the quieter it gets.

So, yes, you're hearing *more* sound, but it's the *right* sound. It's like adding +3 and -3 to get 0. The headphones are doing the math for you.

[T2]
No, not at all! The headphones don't play "silent" sound. They play a *different* sound—one that's the exact opposite of the noise you're trying to cancel.

Think of it like this: if you're trying to quiet a noisy room, you don't just block the noise—you add a sound that's the exact opposite of the noise. The headphones do the same thing. They create a sound that's the mirror image of the noise, and when they meet, they cancel each other out.

So, it's not "silent" sound—it's a *specific* sound that's designed to cancel the noise. The headphones are doing the math for you.
```
- `tom_06_phys_orbit`: T1 clean=`True` vios=`[]` chk=`False` | T2 rep_clean=`True` loop/copy=`False/False`
- `tom_07_math_bayes`: T1 clean=`True` vios=`[]` chk=`True` | T2 rep_clean=`False` loop/copy=`False/True`
```text
[T1]
Let me show you why this happens with a simple picture. Imagine a room of 1,000 people, and only 1 of them actually has the disease. A 99%-accurate test means it correctly finds that 1 sick person, but it also gives 10 false alarms to the 999 healthy people. So out of 11 people who test positive, only 1 is actually sick. That's why the test is right only 9% of the time when it says you're sick, even though it's 99% accurate. Does that match what you thought?

[T2]
Not quite! Let's go back to that room of 1,000 people. The test correctly finds the 1 sick person, but it also gives 10 false alarms to the 999 healthy people. So out of 11 people who test positive, only 1 is actually sick. That means the chance you actually have the disease is about 9%, not 99%. Does that help make it clearer?
```
- `tom_08_math_compound`: T1 clean=`True` vios=`[]` chk=`False` | T2 rep_clean=`True` loop/copy=`False/False`
