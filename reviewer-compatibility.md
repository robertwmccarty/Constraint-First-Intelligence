# Pairwise agreement is not joint compatibility

A reproducible mathematical illustration, 24 December 2026. Companion to [Agreement isn't always enough](https://www.linkedais.com/evidence#diary-agreement-isnt-proof).

## Question

Suppose an operator must choose one independent, authorized reviewer, but the relevant state is uncertain. Each possible state permits a nonempty subset of reviewers. Is agreement between every pair of possible states sufficient to choose a reviewer safely?

No. With reviewers A, B and C, take three possible states whose allowed sets are {A,B}, {B,C} and {A,C}. Every pair intersects, yet no reviewer belongs to all three. A valid assignment therefore requires either a nonempty joint intersection, or additional evidence that rules out one or more possible states. An empty intersection is not authorization to act.

**Try the free regression fixture:** [ten machine-readable fictional test cases](./reviewer-compatibility-cases.json) cover a common reviewer, pairwise-only agreement, evidence narrowing and withdrawal, and invalid inputs. The expected decisions are included for test authors; this is not a blind evaluation or authorization to act. In the withdrawal case, pairwise agreement remains true even as the valid joint reviewer set becomes empty.

## Exhaustive illustration

For four abstract reviewers there are 15 nonempty allowed sets, hence 2^15 - 1 = 32,767 nonempty families of distinct allowed sets. Encode each set by a nonzero four-bit mask. For each family, compare pairwise nonempty intersections with the intersection over the whole family.

Pseudocode (bitwise AND is set intersection):

    pairwise_count = global_count = counterexamples = 0
    for family_mask in 1 through 32767:
        sets = [s for s in 1 through 15
                if bit (s - 1) of family_mask is set]
        pairwise_ok = all((s AND t) != 0 for distinct pairs s,t in sets)
        jointly_allowed = bitwise_AND_of_all(sets)
        if pairwise_ok: pairwise_count += 1
        if jointly_allowed != 0: global_count += 1
        if pairwise_ok and jointly_allowed == 0: counterexamples += 1

Singleton families pass the pairwise condition vacuously and have a nonempty intersection. No empty allowed sets or duplicate families are admitted.

| Statistic | Count |
|---|---:|
| Nonempty families | 32,767 |
| Pairwise condition passes | 1,375 |
| Global intersection nonempty | 941 |
| Pairwise passes, global intersection empty | 434 |

The 434 counterexamples have family sizes 3 through 8, with respective counts 22, 91, 147, 118, 48 and 8.

## Evidence and limits

These numbers were checked by exhaustive enumeration of the specified finite universe. The three-set example also directly establishes the logical failure. This is elementary set intersection, not a new mathematical theorem, a demonstration of model-swap performance, or a measurement of real reviewer eligibility rates. The families are enumerated uniformly, not sampled from production. Correctness depends on the candidate-state family covering the actual state and on each allowed set being supported by current authority and evidence.

A practical test would compare direct set intersection against richer constraint-aware handoffs, separately measuring evidence recovery, correct useful actions, abstentions, false authorization, future-query recovery and total cost. Do not treat a model's simulated execution or its agreement with another model as independent run evidence.
