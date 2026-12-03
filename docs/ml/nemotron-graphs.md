# Nemotron as a local graph/tree expert

**Status:** NVIDIA box has **not arrived yet** (2026-12-03). Playbook ready; training starts when the Linux/NVIDIA machine arrives.
**Scope:** making a local NVIDIA Nemotron checkpoint useful for graph and tree
questions, especially the graph/tree layer used by chem/lab.
**Not in scope:** general chemistry chat, a replacement for NetworkX, or an
authoritative oracle.

> **Hardware status (2026-12-03):** the Linux/NVIDIA box has not arrived yet.
> No local Nemotron training has been run. When it arrives, start with the
> connection checklist in §8 and then train.

When the machine is connected, the operator should be able to do two things
without rediscovering the setup:

1. **Train** Nemotron on a graph/tree curriculum with SFT, LoRA or QLoRA.
2. **Ask** it graph/tree questions through a local OpenAI-compatible endpoint.

---

## 0. What “expert” means here

The target is narrow and testable:

- **Graphs:** adjacency, degree, paths, cycles, connectivity, bipartiteness,
  planarity, DAGs, SCCs, shortest paths, spanning trees, colouring, matching.
- **Trees:** rooted/unrooted trees, binary trees, BSTs, heaps, tries, LCA,
  traversals, tree DP, parse trees and ASTs.
- **chem/lab graphs:** molecular graphs, rings/SSSR, graph isomorphism and
  canonicalization, reaction networks, DSL parse trees, page/data dependency
  graphs and decision trees.
- **Output style:** start with **yes/no** when the question is binary, then give
  one invariant, construction or counterexample. For traces, show the steps and
  keep the graph explicit.

The model should learn to say “I need the graph” or “this is ambiguous” when the
question is under-specified. It should never invent vertices or edges.

---

## 1. Hardware and environment

Record the exact values in the run report; do not assume them.

```sh
nvidia-smi
nvcc --version
python3 --version
free -h
df -h
```

Recommended baseline:

```text
OS:        Linux x86_64
GPU:       NVIDIA, CUDA-capable
Driver:    matching the CUDA toolkit
Python:    3.12
PyTorch:   CUDA build, 2.x
Stack:     transformers, peft, trl, accelerate
Optional:  bitsandbytes (QLoRA), vllm (serving), flash-attn if compatible
```

```sh
python3 -m venv .venv-nemotron
. .venv-nemotron/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install torch --index-url https://download.pytorch.org/whl/cu124
python3 -m pip install transformers peft trl accelerate datasets
python3 -m pip install bitsandbytes
python3 -m pip install vllm
```

Use the CUDA wheel that matches the driver. If `vllm` conflicts with the training
environment, keep two environments: one for training, one for serving.

Choose the base checkpoint and record it:

```sh
export NEMOTRON_BASE=/models/nemotron-checkpoint
# or a Hugging Face repo id, once Malik confirms the exact checkpoint
```

The exact checkpoint and tokenizer are part of the experiment. Do not silently
swap them between training and evaluation.

---

## 2. Curriculum

A balanced curriculum is more useful than a large pile of random graph facts.
Each family should have positive examples, near-miss negatives and a
counterexample requirement.

| Family              | Must cover                                    | Example yes/no                                                                   |
| ------------------- | --------------------------------------------- | -------------------------------------------------------------------------------- |
| Graph basics        | degree, path, cycle, connectivity, components | “Is a connected graph with `n` vertices and `n−1` edges always a tree?” **yes**  |
| Trees               | unique path, rooting, parent/child, leaves    | “Can a tree contain a cycle?” **no**                                             |
| Traversals          | BFS, DFS, pre/in/post/level order             | “Does BFS give shortest paths in edges on an unweighted graph?” **yes**          |
| DAGs                | topological order, cycle detection, SCC       | “Can a DAG contain a directed cycle?” **no**                                     |
| Shortest paths      | Dijkstra, Bellman–Ford, Floyd–Warshall        | “Does Dijkstra handle negative edges correctly?” **no**                          |
| Spanning trees      | cut/cycle properties, Kruskal, Prim           | “Does a spanning tree of a connected `n`-vertex graph have `n−1` edges?” **yes** |
| Planarity/colouring | K5/K3,3, bipartite colouring                  | “Is K5 planar?” **no**                                                           |
| Binary trees        | BST invariant, heap invariant, balance        | “Is a BST automatically a heap?” **no**                                          |
| Parse trees         | grammar, AST, precedence, associativity       | “Is an AST a rooted ordered tree?” **yes**                                       |
| chem/lab            | molecular graph, rings/SSSR, reaction graph   | “Is a six-carbon ring a tree?” **no**                                            |

Add hard negatives near boundaries:

- a connected graph with a cycle and `n−1` edges is impossible, but a graph with
  `n−1` edges can still be disconnected;
- a DAG can have multiple topological orders;
- a tree is bipartite, but a bipartite graph is not necessarily a tree;
- Prim works with negative weights, Dijkstra does not;
- BFS is not shortest-path on weighted graphs;
- a parse tree is not the same thing as a dependency graph.

For chem/lab, include concrete molecular graphs, not only abstract letters:

- “Does this molecular graph contain a cycle?” with an adjacency list;
- “Is this ring system aromatic?” only when the rule and inputs are explicit;
- “Does this reaction graph have a directed cycle?”;
- “Is this DSL expression tree left-associative?”;
- “Can two different atoms have the same canonical graph position?”.

---

## 3. Data format

Use JSONL, one record per line:

```json
{
  "id": "tree-001",
  "domain": "tree",
  "task": "yes_no",
  "question": "Is a connected graph with n vertices and n-1 edges always a tree?",
  "answer": "yes",
  "reason": "A connected graph with n-1 edges is acyclic; a cycle would require at least n edges.",
  "source": "curated",
  "difficulty": "easy",
  "split_group": "tree-basics"
}
```

Required fields:

| Field         | Meaning                                                        |
| ------------- | -------------------------------------------------------------- |
| `id`          | stable unique id                                               |
| `domain`      | `graph`, `tree`, `chem`, `parse`, `algo`                       |
| `task`        | `yes_no`, `trace`, `explain`, `construct`, `counterexample`    |
| `question`    | self-contained prompt                                          |
| `answer`      | `yes`/`no` for binary tasks; exact result otherwise            |
| `reason`      | one-sentence invariant, construction or counterexample         |
| `source`      | `curated`, `generated`, `paper`, `networkx`, etc.              |
| `difficulty`  | `easy`, `medium`, `hard`                                       |
| `split_group` | leakage group; all records from one graph family stay together |

For traces, store the graph in the question or in a separate `graph` field:

```json
{
  "id": "bfs-014",
  "domain": "algo",
  "task": "trace",
  "question": "Run BFS from A. Graph: A-B, A-C, B-D, C-D. List the visit order.",
  "answer": "A, B, C, D",
  "reason": "BFS visits all distance-1 vertices before distance-2 vertices.",
  "graph": {
    "vertices": ["A", "B", "C", "D"],
    "edges": [
      ["A", "B"],
      ["A", "C"],
      ["B", "D"],
      ["C", "D"]
    ]
  },
  "source": "generated",
  "difficulty": "easy",
  "split_group": "bfs-unweighted"
}
```

Rules:

- **Split by `split_group`**, not by random row. The same graph, molecule or
  proof family must not appear in both train and eval.
- Keep a **held-out family** entirely unseen, e.g. max-flow or tree DP.
- Validate every label with a script or a second pass before training.
- Store the validator name in the record or in the dataset manifest.
- Do not train on the evaluation questions.

---

## 4. Prompt format for SFT

Use one stable template. Do not mix many instruction styles in the first run.

```text
You are a graph and tree tutor for chem/lab.
Answer precisely. If the question is yes/no, start with "Yes" or "No".
Then give one short invariant, construction or counterexample.
If the graph is under-specified, say what is missing instead of guessing.

Question: <question>
Answer:
```

Training target:

```text
Yes. A connected graph with n-1 edges is acyclic; a cycle would require at least n edges.
```

For traces, keep the graph explicit and require the final line `Answer: ...`.

---

## 5. Training recipes

### 5.1 Full SFT

Useful only if the checkpoint and VRAM allow it. Full SFT of a large Nemotron is
usually the wrong first move; start with LoRA.

Reference starting point:

```yaml
base_model: ${NEMOTRON_BASE}
dataset: data/graphs-train.jsonl
eval_dataset: data/graphs-eval.jsonl
max_seq_length: 2048
epochs: 3
learning_rate: 2.0e-5
batch_size: 1
gradient_accumulation_steps: 16
warmup_ratio: 0.03
weight_decay: 0.01
bf16: true
gradient_checkpointing: true
logging_steps: 10
save_strategy: epoch
```

### 5.2 LoRA

Default first experiment:

```yaml
peft:
  task_type: CAUSAL_LM
  r: 16
  lora_alpha: 32
  lora_dropout: 0.05
  bias: none
  target_modules: [q_proj, k_proj, v_proj, o_proj]
```

Starting hyperparameters:

```text
epochs: 3
learning_rate: 2e-4
batch_size: 1
gradient_accumulation_steps: 8–16
max_seq_length: 2048
warmup_ratio: 0.03
bf16: true
```

If the checkpoint uses fused attention modules, discover the actual names from
`model.named_modules()` instead of assuming `q_proj`. For GPT-style checkpoints
the names may be `c_attn` or `query_key_value`.

### 5.3 QLoRA

Use when the model does not fit in bf16:

```python
BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype="bfloat16",
)
```

QLoRA is slower per step but lets a larger checkpoint fit. Record the quantized
base and the adapter together; do not evaluate with a different base.

### 5.4 Rough VRAM guide

These are starting estimates, not guarantees. Measure with `nvidia-smi` during a
short run.

| Base size | LoRA bf16 | QLoRA 4-bit | Notes                       |
| --------- | --------: | ----------: | --------------------------- |
| 4B        | ~12–16 GB |     ~6–8 GB | comfortable on a 24 GB card |
| 8B        | ~20–28 GB |    ~9–12 GB | 24 GB card needs care       |
| 15B       | ~40–60 GB |   ~16–24 GB | 48–80 GB preferred          |
| 70B+      | not first |  ~40–60 GB+ | multi-GPU or expert offload |

Actual numbers depend on sequence length, batch size, optimizer state and
gradient checkpointing.

---

## 6. Train/eval split

Keep three sets:

1. **train** — curated and generated examples, grouped by family.
2. **dev** — same families, used for early stopping and prompt tuning.
3. **test** — unseen families and unseen molecular graphs.

Do not let a graph appear in both train and test. A model can memorize a small
graph and look better than it is.

Minimum evaluation slices:

- yes/no accuracy overall and by family;
- false-yes rate on invalid constructions;
- trace validity (does the path/tree satisfy the stated invariant?);
- counterexample validity;
- abstention rate on under-specified inputs;
- chem/lab-specific checks: ring count, connectivity, tree property.

A useful test is not “did it sound right”, but “does the proposed tree/path
satisfy the invariant?”. Prefer executable checks.

---

## 7. Serving and asking questions

Use vLLM for a local OpenAI-compatible endpoint.

Base model:

```sh
python3 -m vllm.entrypoints.openai.api_server \
  --model "$NEMOTRON_BASE" \
  --served-model-name nemotron-graphs \
  --dtype bfloat16 \
  --max-model-len 8192 \
  --port 8000
```

Base + LoRA adapter:

```sh
python3 -m vllm.entrypoints.openai.api_server \
  --model "$NEMOTRON_BASE" \
  --enable-lora \
  --lora-modules nemotron-graphs=/models/nemotron-graphs-lora \
  --served-model-name nemotron-graphs \
  --dtype bfloat16 \
  --max-model-len 8192 \
  --port 8000
```

Ask with `curl`:

```sh
curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "nemotron-graphs",
    "temperature": 0,
    "messages": [
      {"role": "system", "content": "You are a graph and tree tutor. Start yes/no answers with Yes or No, then give one invariant or counterexample."},
      {"role": "user", "content": "Is a connected graph with 7 vertices and 6 edges always a tree?"}
    ]
  }'
```

Ask with Python:

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="local")
response = client.chat.completions.create(
    model="nemotron-graphs",
    temperature=0,
    messages=[
        {"role": "system", "content": "You are a graph and tree tutor. Start yes/no answers with Yes or No, then give one invariant or counterexample."},
        {"role": "user", "content": "Is K5 planar? Answer yes or no and explain."},
    ],
)
print(response.choices[0].message.content)
```

Keep the endpoint bound to localhost or a private network. Do not expose it
publicly without authentication and rate limits.

---

## 8. Connection checklist

When the Linux/NVIDIA box is reachable, do this in order:

1. `nvidia-smi` — record GPU, VRAM, driver, CUDA.
2. `python3 --version`, `free -h`, `df -h` — record environment.
3. Confirm the exact Nemotron checkpoint and tokenizer path.
4. Run a one-batch smoke test: load model, forward pass, one optimizer step.
5. Train a tiny LoRA run on 16 examples for 2 steps; confirm loss is finite.
6. Curate and validate the graph/tree dataset; freeze the test split.
7. Run the real LoRA/SFT job; save adapter, config, seed and logs.
8. Evaluate on the frozen test set with executable checks.
9. Serve with vLLM and ask the baseline questions.
10. Write `docs/ml/nemotron-graphs-results.md` with hardware, config, scores,
    failures and a clear “not an oracle” statement.

Do not start a long training run before steps 1–6 pass.

---

## 9. First questions to ask after training

Use these as a smoke test, not as the final benchmark:

- “Is a connected graph with `n` vertices and `n−1` edges always a tree?”
- “Can a DAG contain a directed cycle?”
- “Does BFS find shortest paths in an unweighted graph?”
- “Does Dijkstra handle negative edge weights?”
- “Is every tree bipartite?”
- “Is a six-carbon ring a tree?”
- “Does a spanning tree of a connected graph have `n−1` edges?”
- “Is an AST a rooted ordered tree?”
- “Given this molecule graph, how many rings does it have?”
- “If the question does not specify whether the graph is directed, what should
  you ask?”

A good answer starts with yes/no, gives one reason, and does not invent edges.

---

## 10. Guardrails

- No model weights or adapters in git. Commit code, data, configs and reports.
- No public endpoint without auth.
- No “the model says so” as a chemistry or physics proof.
- No training on the test split.
- No silent model/tokenizer swap between train and eval.
- No claim of general graph expertise from a narrow yes/no benchmark.
- If the model cannot answer, it should abstain and ask for the missing graph.

---

## 11. Handoff state

Current state: **docs only; no training has been run. The NVIDIA box has not
arrived yet (2026-12-03); training starts after it arrives.**

When the machine is connected, the operator should:

1. fill in the real checkpoint path in this document;
2. follow the connection checklist;
3. train and evaluate;
4. write `docs/ml/nemotron-graphs-results.md`;
5. only then consider connecting the model to the 3D torsion UI or any site
   feature.
