import Chemlab.Verify

open Chemlab.Verify

def main (args : List String) : IO UInt32 :=
  match findIrPath args with
  | some path => run path
  | none => do
    IO.eprintln "usage: chemlab-verify --ir core/ir-dist/all.json"
    return 2
