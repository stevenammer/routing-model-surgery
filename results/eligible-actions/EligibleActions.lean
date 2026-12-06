import Std

namespace EligibleActions

inductive Rule where
  | arrival (start : Nat) (travel : Option Nat) (close : Nat)
  | budget (price : Nat) (shipping : Option Nat) (cap : Nat)

def Rule.eligible : Rule → Bool
  | .arrival start (some travel) close => decide (start + travel < close)
  | .budget price (some shipping) cap => decide (price + shipping ≤ cap)
  | _ => false

inductive Choice where
  | first
  | second
  | ask
  deriving Repr, DecidableEq

def ruleFor (first second : Rule) : Choice → Option Rule
  | .first => some first
  | .second => some second
  | .ask => none

def eligible (first second : Rule) (choice : Choice) : Bool :=
  (ruleFor first second choice).map Rule.eligible |>.getD true

def grammar (first second : Rule) : List Choice :=
  [Choice.first, Choice.second, Choice.ask].filter (eligible first second)

theorem grammar_only_allows_feasible (first second : Rule) (choice : Choice)
    (included : choice ∈ grammar first second) :
    eligible first second choice = true := by
  exact (List.mem_filter.mp included).2

theorem ask_is_always_available (first second : Rule) :
    Choice.ask ∈ grammar first second := by
  simp [grammar, eligible, ruleFor]

example : Rule.eligible (.arrival 410 (some 10) 420) = false := by decide
example : Rule.eligible (.budget 15 (some 5) 20) = true := by decide
example : Rule.eligible (.budget 9 none 12) = false := by decide
example : Rule.eligible (.arrival 900 none 945) = false := by decide
example : grammar (.arrival 920 (some 30) 945) (.arrival 900 (some 30) 945) =
    [.second, .ask] := by decide

end EligibleActions
