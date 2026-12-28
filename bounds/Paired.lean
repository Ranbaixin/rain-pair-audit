-- Copyright 2026 Ran Baixin. Developed with OpenAI Codex (GPT-6).
-- SPDX-License-Identifier: Apache-2.0
import Init

/-!
Balanced laws on six sites. In dual coordinates ab, ... , ef the rows below
are the 15 perfect matchings. They all have charge m. For probabilities
one uses a common denominator, with total charge 5m.
-/
namespace Paired

theorem potentials
    {ab ac ad ae af bc bd be bf cd ce cf de df ef m : Int}
    (h01 : ab + cd + ef = m) (h02 : ab + ce + df = m) (h03 : ab + cf + de = m)
    (h04 : ac + bd + ef = m) (h05 : ac + be + df = m) (h06 : ac + bf + de = m)
    (h07 : ad + bc + ef = m) (h08 : ad + be + cf = m) (_h09 : ad + bf + ce = m)
    (h10 : ae + bc + df = m) (_h11 : ae + bd + cf = m) (_h12 : ae + bf + cd = m)
    (h13 : af + bc + de = m) (_h14 : af + bd + ce = m) (_h15 : af + be + cd = m) :
    ∃ a b c d e f : Int,
      a+b = 2*ab ∧ a+c = 2*ac ∧ a+d = 2*ad ∧ a+e = 2*ae ∧ a+f = 2*af ∧
      b+c = 2*bc ∧ b+d = 2*bd ∧ b+e = 2*be ∧ b+f = 2*bf ∧
      c+d = 2*cd ∧ c+e = 2*ce ∧ c+f = 2*cf ∧
      d+e = 2*de ∧ d+f = 2*df ∧ e+f = 2*ef ∧
      a+b+c+d+e+f = 2*m := by
  refine ⟨ab+ac-bc, ab+bc-ac, ac+bc-ab, ad+bd-ab, ae+be-ab, af+bf-ab, ?_⟩
  repeat' apply And.intro
  all_goals omega

/-- Relabel so a is the smallest potential. Residual masses on the six
ordinary resolutions are nonnegative, and so is the extra mass 4t on
the complement of the first resolution. -/
theorem decomposition {a b c d e f : Int}
    (hb : a ≤ b) (hc : a ≤ c) (hd : a ≤ d) (he : a ≤ e) (hf : a ≤ f)
    (xb : 0 ≤ a+b) (xc : 0 ≤ a+c) (xd : 0 ≤ a+d) (xe : 0 ≤ a+e) (xf : 0 ≤ a+f) :
    ∃ t : Int, 0 ≤ t ∧ 0 ≤ a+t ∧ 0 ≤ b-t ∧ 0 ≤ c-t ∧ 0 ≤ d-t ∧
      0 ≤ e-t ∧ 0 ≤ f-t ∧
      (a+t)+(b-t)+(c-t)+(d-t)+(e-t)+(f-t)+4*t = a+b+c+d+e+f := by
  refine ⟨max 0 (-a), ?_⟩
  omega

/-- The redistribution above preserves both kinds of cell.
A complement contributes half the ordinary mass on each cell avoiding a. -/
theorem preserved (a b c t : Int) :
    (a+t)+(b-t) = a+b ∧ (b-t)+(c-t)+2*t = b+c := by omega

/-- The six resolution totals x,...,w use a common scale.
The complement of the first has total (y+z+u+v+w-x)/4. -/
theorem score_identity (a b c d e f x y z u v w t L : Int) :
    a*x+b*y+c*z+d*u+e*v+f*w - (a+b+c+d+e+f)*L =
    (a+t)*(x-L)+(b-t)*(y-L)+(c-t)*(z-L)+(d-t)*(u-L)+(e-t)*(v-L)+
    (f-t)*(w-L)+t*(y+z+u+v+w-x-4*L) := by
  grind

/-- An endpoint certificate from six resolution costs and the relevant
complement. Apply also to negated costs for an upper bound. -/
theorem sharp_lower {a b c d e f x y z u v w L : Int}
    (hb : a ≤ b) (hc : a ≤ c) (hd : a ≤ d) (he : a ≤ e) (hf : a ≤ f)
    (xb : 0 ≤ a+b) (xc : 0 ≤ a+c) (xd : 0 ≤ a+d) (xe : 0 ≤ a+e) (xf : 0 ≤ a+f)
    (hx : L ≤ x) (hy : L ≤ y) (hz : L ≤ z) (hu : L ≤ u) (hv : L ≤ v) (hw : L ≤ w)
    (hcomp : 4*L ≤ y+z+u+v+w-x) :
    (a+b+c+d+e+f)*L ≤ a*x+b*y+c*z+d*u+e*v+f*w := by
  obtain ⟨t, ht, ha, h1, h2, h3, h4, h5, _⟩ := decomposition hb hc hd he hf xb xc xd xe xf
  have ga := Int.mul_nonneg ha (Int.sub_nonneg.mpr hx)
  have gb := Int.mul_nonneg h1 (Int.sub_nonneg.mpr hy)
  have gc := Int.mul_nonneg h2 (Int.sub_nonneg.mpr hz)
  have gd := Int.mul_nonneg h3 (Int.sub_nonneg.mpr hu)
  have ge := Int.mul_nonneg h4 (Int.sub_nonneg.mpr hv)
  have gf := Int.mul_nonneg h5 (Int.sub_nonneg.mpr hw)
  have gt := Int.mul_nonneg ht (Int.sub_nonneg.mpr hcomp)
  apply Int.sub_nonneg.mp
  rw [score_identity a b c d e f x y z u v w t L]
  omega

/-- The pooled complement mean predicts in the opposite direction to
the difference of the two held-out fold sums, even with a common
background outside the folds. Denominators are positive and equal. -/
theorem reverse (s a b c d : Int) (h : c+d < a+b) :
    s-a-b < s-c-d := by omega

def wrongMinusRight (x y : Int) : Int := if x > y then 1 else if x < y then -1 else 0

theorem opposite {a b c d : Int} (h : c+d < a+b) :
    0 ≤ wrongMinusRight a c + wrongMinusRight b d := by
  unfold wrongMinusRight
  split <;> split <;> try omega
  all_goals split <;> omega

/-- Over the four cross-fold comparisons, wrong signs at least match
correct signs. Outcomes tied in the observations contribute zero. -/
theorem half_cap {a b c d : Int} (h : c+d < a+b) :
    0 ≤ wrongMinusRight a c + wrongMinusRight b d +
      wrongMinusRight a d + wrongMinusRight b c := by
  have h1 := opposite h
  have h2 := opposite (show d+c < a+b by omega)
  omega

/-- Double the excess shortfall over a uniform coin toss. -/
theorem shortfall (a b c d : Int) :
    (a-c)+(a-d)+(b-c)+(b-d) = 2*((a+b)-(c+d)) := by omega

/-- A double-omission contrast can be nonzero only when both inputs change. -/
theorem inactive {X Y : Type} (s : X → Y → Int) {x x' : X} {y y' : Y}
    (h : x' = x ∨ y' = y) :
    s x' y' - s x' y - s x y' + s x y = 0 := by
  rcases h with h | h <;> subst_vars <;> omega

/-- Twice the credit on four cross-fold comparisons of distinct
outcomes. The larger held-out sum is predicted lower. -/
def twoCredit (a b c d : Int) : Int :=
  let s := wrongMinusRight a c + wrongMinusRight b d +
    wrongMinusRight a d + wrongMinusRight b c
  if a+b < c+d then 4+s else if c+d < a+b then 4-s else 4

theorem distinct_credit {a b c d : Int} (ab : a < b) (bc : b < c) (cd : c < d) :
    twoCredit a b c d = 0 ∧ twoCredit a c b d = 2 ∧ twoCredit a d b c = 4 := by
  have ac : a < c := by omega
  have ad : a < d := by omega
  have bd : b < d := by omega
  have h : a+b < c+d := by omega
  have k : a+c < b+d := by omega
  simp [twoCredit, wrongMinusRight, h, k, ab, bc, cd, ac, ad, bd,
    show ¬b < a by omega, show ¬c < a by omega, show ¬d < a by omega,
    show ¬c < b by omega, show ¬d < b by omega, show ¬d < c by omega]

/-- Twice the sum of order credit in dual coordinates, with six
strictly ordered observations. The integer charge m is the mass per
edge. Dividing by 30·5·m turns the result into an accuracy bound. -/
theorem rank_identity
    {ab ac ad ae af bc bd be bf cd ce cf de df ef m : Int}
    (h01 : ab + cd + ef = m) (h02 : ab + ce + df = m) (h03 : ab + cf + de = m)
    (h04 : ac + bd + ef = m) (h05 : ac + be + df = m) (h06 : ac + bf + de = m)
    (h07 : ad + bc + ef = m) (h08 : ad + be + cf = m) (_h09 : ad + bf + ce = m)
    (h10 : ae + bc + df = m) (_h11 : ae + bd + cf = m) (_h12 : ae + bf + cd = m)
    (h13 : af + bc + de = m) (_h14 : af + bd + ce = m) (_h15 : af + be + cd = m)
    (hab : 0 ≤ ab) (hac : 0 ≤ ac) (hbc : 0 ≤ bc)
    (hde : 0 ≤ de) (hdf : 0 ≤ df) (hef : 0 ≤ ef) {w : Int}
    (weight : w = 3*ab + 11*ac + 11*ad + 11*ae + 7*af + 9*bc + 9*bd + 9*be +
      13*bf + 5*cd + 5*ce + 13*cf + 15*de + 7*df + 7*ef) :
    w = 43*m + 2*(de+df+ef) ∧ w = 47*m - 2*(ab+ac+bc) ∧ 43*m ≤ w ∧ w ≤ 47*m := by
  omega

#print axioms rank_identity
#print axioms distinct_credit
#print axioms potentials
#print axioms decomposition
#print axioms preserved
#print axioms score_identity
#print axioms sharp_lower
#print axioms reverse
#print axioms opposite
#print axioms half_cap
#print axioms shortfall
#print axioms inactive

end Paired
