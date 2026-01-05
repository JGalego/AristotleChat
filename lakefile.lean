import Lake
open Lake DSL

require mathlib from git
  "https://github.com/leanprover-community/mathlib4.git"

package «aristotle_chat» where
  -- add package configuration options here

lean_lib «AristotleChat» where
  -- add library configuration options here

@[default_target]
lean_exe «aristotle_chat» where
  root := `Main
