import Lean.Data.Json

/-!
# `chemlab-verify`: structural validation of `chemlab.ir/v1`

The checker is deliberately independent from the Python parsers. It reads the
generated IR bundle and re-checks the invariants that the DSL promises:
molecule graph shape, reaction balance, biopolymer pairing bounds, constant
dimension vectors and the primary/enriched bridge boundary.
-/

namespace Chemlab.Verify

open Lean

def field? (j : Json) (key : String) : Option Json :=
  (j.getObjVal? key).toOption

def strField? (j : Json) (key : String) : Option String :=
  (field? j key).bind (fun v => v.getStr?.toOption)

def natField? (j : Json) (key : String) : Option Nat :=
  (field? j key).bind (fun v => v.getNat?.toOption)

def intField? (j : Json) (key : String) : Option Int :=
  (field? j key).bind (fun v => v.getInt?.toOption)

def arrField? (j : Json) (key : String) : Array Json :=
  match field? j key with
  | some v => v.getArr?.toOption.getD #[]
  | none => #[]

def checkMolecule (id : String) (p : Json) (errs : Array String) : Array String :=
  let atoms := arrField? p "atoms"
  let bonds := arrField? p "bonds"
  let ids := atoms.toList.filterMap (fun atom => natField? atom "id")
  let pairs := bonds.toList.filterMap fun bond =>
    match natField? bond "a", natField? bond "b" with
    | some a, some b => some (min a b, max a b)
    | _, _ => none
  let errs := if atoms.isEmpty then errs.push s!"{id}: molecule has no atoms" else errs
  let errs :=
    if ids.length != atoms.size then
      errs.push s!"{id}: atom ids are missing or not integers"
    else errs
  let errs :=
    if ids.eraseDups.length != ids.length then
      errs.push s!"{id}: duplicate atom id"
    else errs
  let errs :=
    if pairs.length != bonds.size then
      errs.push s!"{id}: bond endpoints are missing or not integers"
    else errs
  let errs :=
    if pairs.eraseDups.length != pairs.length then
      errs.push s!"{id}: duplicate undirected bond"
    else errs
  pairs.foldl (fun errs pair =>
    let (a, b) := pair
    let errs := if a == b then errs.push s!"{id}: self bond {a}" else errs
    if ids.contains a && ids.contains b then errs
    else errs.push s!"{id}: bond endpoint out of range ({a}, {b})") errs

def sideCharge (entries : Array Json) : Option Int :=
  entries.toList.foldl (fun acc entry =>
    match acc, intField? entry "coefficient", intField? entry "charge_formal" with
    | some total, some coefficient, some charge => some (total + coefficient * charge)
    | _, _, _ => none) (some 0)

def checkReaction (id : String) (p : Json) (errs : Array String) : Array String :=
  let inputs := arrField? p "inputs"
  let outputs := arrField? p "outputs"
  let errs := if inputs.isEmpty || outputs.isEmpty then
    errs.push s!"{id}: reaction side is empty" else errs
  let errs := match sideCharge inputs, sideCharge outputs with
    | some left, some right =>
      if left == right then errs
      else errs.push s!"{id}: charge is not balanced ({left} vs {right})"
    | _, _ => errs.push s!"{id}: reaction charges or coefficients are not integers"
  let errs := match field? p "atom_counts_in", field? p "atom_counts_out" with
    | some left, some right =>
      if left == right then errs
      else errs.push s!"{id}: atom counts differ between sides"
    | _, _ => errs.push s!"{id}: atom_counts_in/atom_counts_out missing"
  match field? p "mass_in_g_mol", field? p "mass_out_g_mol" with
  | some left, some right =>
    if left == right then errs else errs.push s!"{id}: mass differs between sides"
  | _, _ => errs

def pairOf (j : Json) : Option (Nat × Nat) :=
  match j.getArr?.toOption with
  | some arr =>
    match arr.toList with
    | [a, b] =>
      match Json.getNat? a, Json.getNat? b with
      | .ok i, .ok j => some (i, j)
      | _, _ => none
    | _ => none
  | none => none

def crosses (p q : Nat × Nat) : Bool :=
  let (i, j) := p
  let (k, l) := q
  (i < k && k < j && j < l) || (k < i && i < l && l < j)

def checkBiopolymer (id : String) (p : Json) (errs : Array String) : Array String :=
  let sequence := (strField? p "sequence").getD ""
  let length := (natField? p "length").getD 0
  let pairs := (arrField? p "pairs").toList.filterMap pairOf
  let declared := (arrField? p "pairs").size
  let errs :=
    if length != sequence.length then
      errs.push s!"{id}: length {length} does not match sequence length {sequence.length}"
    else errs
  let errs :=
    if pairs.length != declared then
      errs.push s!"{id}: malformed base pair"
    else errs
  let errs := pairs.foldl (fun errs pair =>
    let (i, j) := pair
    if i < j && j < length then errs
    else errs.push s!"{id}: base pair out of range ({i}, {j})") errs
  let pseudoknot : Bool :=
    match field? p "pseudoknot" with
    | some v => (match v.getBool? with | .ok value => value | .error _ => false)
    | none => false
  if pseudoknot then errs
  else
    let rec checkAll (remaining : List (Nat × Nat)) (errs : Array String) : Array String :=
      match remaining with
      | [] => errs
      | pair :: rest =>
        let errs := rest.foldl (fun (errs : Array String) (other : Nat × Nat) =>
          if crosses pair other then
            errs.push s!"{id}: crossing pairs {pair} and {other}"
          else errs) errs
        checkAll rest errs
    checkAll pairs errs

def checkConstant (id : String) (p : Json) (errs : Array String) : Array String :=
  let dims := arrField? p "dimensions"
  if dims.size != 7 then
    errs.push s!"{id}: dimension vector must have 7 components"
  else if dims.toList.all (fun d => (d.getInt?.toOption).isSome) then errs
  else errs.push s!"{id}: dimension components must be integers"

def checkParticle (id : String) (p : Json) (errs : Array String) : Array String :=
  match strField? p "charge", strField? p "spin" with
  | some _, some _ => errs
  | _, _ => errs.push s!"{id}: particle charge/spin missing"

def checkExchange (id : String) (p : Json) (errs : Array String) : Array String :=
  match strField? p "process", strField? p "topology" with
  | some process, some topology =>
    if process.isEmpty || topology.isEmpty then
      errs.push s!"{id}: exchange process or topology is empty"
    else errs
  | _, _ => errs.push s!"{id}: exchange process or topology missing"

def checkEnriched (id : String) (p : Json) (errs : Array String) : Array String :=
  match field? p "enriched" with
  | none => errs
  | some enriched =>
    match enriched.getObj? with
    | .error _ => errs.push s!"{id}: enriched block is not an object"
    | .ok fields =>
      if fields.size == 0 then errs
      else
        let atoms := arrField? p "atoms"
        let heavy := atoms.toList.filter (fun atom =>
          strField? atom "element" != some "H") |>.length
        let errs := match natField? enriched "heavy_atom_count" with
          | some count =>
            if count == heavy then errs
            else errs.push s!"{id}: enriched heavy atom count {count} != {heavy}"
          | none => errs.push s!"{id}: enriched heavy_atom_count missing"
        let errs := match intField? enriched "net_charge", intField? p "net_charge" with
          | some enrichedCharge, some primaryCharge =>
            if enrichedCharge == primaryCharge then errs
            else errs.push s!"{id}: enriched charge {enrichedCharge} != {primaryCharge}"
          | _, _ => errs.push s!"{id}: enriched net_charge or primary charge missing"
        errs

def checkDocument (doc : Json) (errs : Array String) : Array String :=
  let domain := (strField? doc "domain").getD ""
  let id := (strField? doc "id").getD "<missing>"
  let primary := (field? doc "primary").getD (Json.mkObj [])
  match domain with
  | "molecule" => checkEnriched id primary (checkMolecule id primary errs)
  | "reaction" => checkReaction id primary errs
  | "biopolymer" => checkBiopolymer id primary errs
  | "constant" => checkConstant id primary errs
  | "particle" => checkParticle id primary errs
  | "exchange" => checkExchange id primary errs
  | _ => errs.push s!"{id}: unknown domain {domain}"

def certificate (checked : Nat) (errors : Array String) : Json :=
  Json.mkObj [
    ("schema", Json.str "chemlab.verify/v1"),
    ("ok", Json.bool errors.isEmpty),
    ("checked", Json.num (JsonNumber.fromNat checked)),
    ("errors", Json.arr (errors.map Json.str))
  ]

def findIrPath : List String → Option String
  | "--ir" :: path :: _ => some path
  | _ :: rest => findIrPath rest
  | [] => none

def run (path : String) : IO UInt32 := do
  let text ← IO.FS.readFile path
  match Json.parse text with
  | .error error =>
    IO.eprintln s!"chemlab-verify: invalid JSON in {path}: {error}"
    return 1
  | .ok root =>
    let documents := arrField? root "documents"
    let mut errors : Array String := #[]
    if strField? root "schema" != some "chemlab.ir/v1" then
      errors := errors.push s!"bundle schema is not chemlab.ir/v1"
    let mut seen : List String := []
    for doc in documents do
      let domain := (strField? doc "domain").getD ""
      let id := (strField? doc "id").getD "<missing>"
      let key := domain ++ "/" ++ id
      if seen.contains key then
        errors := errors.push s!"{key}: duplicate document id"
      seen := key :: seen
      errors := checkDocument doc errors
    IO.println (certificate documents.size errors).compress
    return if errors.isEmpty then 0 else 1

end Chemlab.Verify
