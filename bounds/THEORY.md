# Equal prediction distributions under a common fold allocation

## The sampling rule

Fix the roster, outcomes, inputs and a deterministic prediction rule. Write $h_i(j)$ for the prediction at $i$ when $i$ and $j$ are withheld. A block $U$ contains six sites. The test folds in one partition of $U$ are three pairs. For each pair the eligible training roster consists of **all** sites outside that pair, including any of the other four members of $U$. Each member has exactly one prediction in a partition. Score all fifteen comparisons among them. Thus three comparisons use the same fold and twelve span folds. Only a pair in the same fold represents a common two-site outage.

Choose a probability law on partitions of each block, held fixed across all dates and all comparisons in that block. Require $\Pr(ij\text{ is a fold}\mid U)=1/5$ for every pair of members. Suppose every pair of roster sites occurs together with the same weighted multiplicity $\lambda$. A site appears in $r=(n-1)\lambda/5$ weighted blocks by double counting. For fixed $i$ the conditional probability of partner $j$ is then

$$
\frac{\lambda}{5r}=\frac1{n-1}.
$$

Each of its predictions is repeated in exactly five comparisons. Thus every single-site prediction distribution at every date agrees with the joint and third-site controls in the companion. Each scored pair also has equal total weight $\lambda$. This statement uses the full panel before conditioning on unequal observed values. The common denominator for rank credit after dropping equal outcomes is independent of the law. The same-fold contribution is exactly one fifth of the joint holdout score, including for shortfall. Conditioning on a particular scoring partner can change the single-site distribution.

For an arbitrary score $s$ per partition, find the smallest and largest expectations over these laws. The score may sum many dates. The law can differ across blocks. Separate optimization by metric gives marginal intervals, with no guarantee that two endpoints for different metrics hold together. Choosing a law after seeing outcomes gives an attainable retrospective comparison. Using it for prospective estimation would require a separate design.

## Twelve schedules suffice

The 15 possible partitions are perfect matchings of $K_6$. A resolution partitions the 15 edges into five such matchings. There are six labeled resolutions. Each two have exactly one matching in common, and each matching belongs to two resolutions. Label it by those two resolution indices. For each original station pair the three matchings containing it become three disjoint edges on the six resolution indices. All 15 dual perfect matchings occur. [The incidence check](geometry.py) verifies each fact by enumeration.

Let $p_{ij}$ be the probability of the matching with dual label $ij$ and put $X_{ij}=5p_{ij}$. Balance means the sum of $X$ along **every dual perfect matching** is one. Subtract two equations sharing an edge. On four distinct indices this gives

$$
X_{ij}+X_{kl}=X_{ik}+X_{jl}=X_{il}+X_{jk}.
$$

Consequently $X_{ij}=z_i+z_j$, with $\sum_i z_i=1$. Indeed set $2z_i=X_{ij}+X_{ik}-X_{jk}$ for auxiliary indices $j,k$. The displayed equations make this independent of changing either auxiliary index, and symmetry permits swapping them. Adding two such formulas with the same third index gives the claim. No integrality is required.

If all $z_i$ are nonnegative, the law is a mixture with weights $z_i$ of the six uniform five-round resolutions. Otherwise exactly one coordinate can be negative since every pair sum is nonnegative. Write $z_a=-t<0$. Each other $z_i$ is at least $t$. Use weight $z_i-t$ on resolution $i\ne a$ and weight $4t$ on the uniform law on the ten matchings **outside** resolution $a$. These weights sum to one. For matching $ai$ its probability is $(z_i-t)/5$. For matching $ij$ avoiding $a$ it is $(z_i+z_j-2t)/5+4t/10$. Both have the required values.

All twelve schedules themselves satisfy balance. Thus extrema over all laws are exactly the extrema of their scores. Intervening values are attained by mixing. If the six five-round averages have minimum $L$, maximum $H$ and mean $B$, then $B$ is the average over all fifteen matchings. The exact endpoints are

$$
\min\{L,(3B-H)/2\},\qquad \max\{H,(3B-L)/2\}.
$$

The companion [integer check](geometry.py) also finds all vertices independently, reducing all 3,003 choices of ten columns of the rank-ten balance matrix. It allows arbitrary real laws through the finite linear-programming vertex criterion. A different optimization for every comparison gives a relaxation. It need not be achievable by one shared law.

## A sharp six-site rank interval for the mean

Use contemporaneous observations. The predicted value at both members of a fold $ab$ is $(S-y_a-y_b)/(n-2)$, where $S$ is the sum over the entire roster. Between folds the larger observed sum gets the lower prediction. This remains true for any common background outside the six sites.

For two folds with unequal sums, write the four cross comparisons as two disjoint pairings. **In each pairing**, the two outcome differences add to the same strictly positive sum difference, after putting the larger-sum fold first. At least one observation therefore goes the wrong way. The number wrong across the four comparisons is at least the number correct, even after removing outcome ties. Equal sums and within-fold comparisons give half credit on strict outcomes. Total ordering accuracy cannot exceed one half when defined. The earlier example with three rows in each fold shows why fold size matters.

When all six observed values differ there is a sharper result. Sort the observations. On any four in increasing order $a<b<c<d$, the fold splits $ab|cd$, $ac|bd$, $ad|bc$ earn respectively 0, 1, 2 credits over the four cross comparisons. In the third case both directions give two credits, including a predicted tie. Thus the total per matching depends only on rank order. This argument assumes exact comparison. Integer rainfall totals divided by at most 31 make nonzero differences much larger than the numerical tie tolerance.

In the order generated by [the enumerator](geometry.py), write $a,\ldots,f$ for resolution indices and use lexicographic dual edge order $ab,ac,\ldots,ef$. Twice the total credit of each matching is

    3  11  11  11  7    9  9  9  13    5  5  13    15  7    7

The first three resolution sums are 43, the other three 47. More explicitly, writing $R$ for expected accuracy gives

$$
150R=43+10(p_{de}+p_{df}+p_{ef})
    =47-10(p_{ab}+p_{ac}+p_{bc}).
$$

To see this, substitute $5p_{ij}=z_i+z_j$ and group the coefficients by resolution. The three edges among $d,e,f$ count their potentials twice. Hence **every set of six distinct observations has the same sharp interval $[43/150,47/150]$**. The uniform schedule gives 30%. This conclusion concerns the expectation over balanced schedules at one date. A single realized partition and dates with outcome ties need not obey this narrower interval.

The [exact example](example.py) takes the observations $0,1,2,3,4,5$. Allowing a different feasible law for each comparison would give the wider interval $[31/150,57/150]$. Neither relaxed endpoint is jointly realizable. For mean shortfall the two intervals are $[259/150,271/150]$ and $[241/150,293/150]$ respectively.

There is a useful loss check. Write $Y_e$ for a fold's observed sum. The total shortfall across the fifteen decisions equals

$$
\tfrac12\sum_{\{i,j\}\subset U}|y_i-y_j|
+\sum_{\{e,f\}\subset M}|Y_e-Y_f|.
$$

For two folds, subtract the loss of choosing uniformly on every pair. The four cross differences sum to twice the fold-sum difference, with orientation opposite to the prediction. This gives the second term. Within-fold decisions and comparisons between equal sums add no excess.

## Why only double omissions can move the geographic score

Write $s_{ij}(u,v)$ for rank credit or shortfall when $i$ omits $u$ and $j$ omits $v$ in addition to excluding themselves. The symbol $0$ below means no additional exclusion. Put

$$
D_{ij}(u,v)=s_{ij}(u,v)-s_{ij}(u,0)-s_{ij}(0,v)+s_{ij}(0,0).
$$

When $i,j$ are matched their score is fixed. Conditional on separate folds, each omitted partner is uniform on the four other sites. Thus the expectations of the three single-argument terms are fixed. Only the double difference can affect comparisons between balanced laws. If either forecast is unchanged, the double difference vanishes. With the four-neighbor rule both omitted sites must be among the corresponding first four neighbors. For $u,v$ distinct and outside $i,j$, requiring pairs $iu$ and $jv$ identifies exactly one partition of a six-site block.

[The sparse calculation](all_blocks.py) propagates only these nonzero terms. A fixed pair, triple or quadruple of distinct labels belongs to $\binom{n-k}{6-k}$ complete blocks for $k=2,3,4$ respectively. The [second calculation](direct.cpp) instead evaluates every partition in every block, adding its three within-fold scores and three groups of four cross comparisons. The independently derived integer totals must agree.

## Prior work and scope

The combinatorics of $K_6$ predates this analysis. [Beezer, Section 5.2](https://linear.pugetsound.edu/eagts/section-19.html) gives the six resolutions and the incidence correspondence. [Colbourn, Colbourn and Rosa (1985)](https://doi.org/10.1017/S1446788700026100) describe the ten-round complement. [Baartmans and Wallis (1989)](https://doi.org/10.1016/0012-365X%2889%2990158-1) and [Bonvicini and Rinaldi's summary](https://www.um.edu.mt/events/2mcgtc2017/Booklet_Abstracts.pdf#page=47) cover the classification of indecomposable repeated schedules. For rational laws one can also clear denominators and use this classification. [Airola et al.](https://proceedings.mlr.press/v8/airola10a.html) discuss ranking and pairwise cross-validation. We use the schedule structure to constrain a shared allocation, derive score-specific bounds and check their size in a spatial evaluation. We make no claim to discovery of the underlying designs.
