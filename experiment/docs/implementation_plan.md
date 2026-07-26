# LIBS-Raman fusion prototype implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a tested Python/PyTorch prototype for batch-aware LIBS-only, Raman-only, early-fusion and dual-branch multiscale classification/regression.

**Architecture:** A manifest-driven dataset loads paired one-dimensional spectra and enforces group-disjoint splits. Independent multiscale Conv1D encoders create modality embeddings, which are concatenated and passed to either a classification or regression head.

**Tech Stack:** Python 3.10+, PyTorch, NumPy, pandas, scikit-learn, pytest.

---

## File map

- `src/multispec/data.py`: manifest validation, NumPy loading and paired dataset.
- `src/multispec/preprocessing.py`: train-only modality standardization.
- `src/multispec/models.py`: single-modal, early-fusion and dual-branch models.
- `src/multispec/training.py`: classification and regression training loops.
- `src/multispec/metrics.py`: evaluation summaries.
- `src/multispec/synthetic.py`: deterministic synthetic spectra for smoke tests.
- `scripts/train_demo.py`: runnable classification and regression example.
- `tests/`: behavior and shape tests.

### Task 1: Group-safe data foundation

**Files:**

- Create: `experiment/tests/test_data.py`
- Create: `experiment/src/multispec/data.py`
- Create: `experiment/src/multispec/preprocessing.py`

- [ ] Write a failing test that rejects overlap of `prep_batch_id` across splits.
- [ ] Run `python -m pytest experiment/tests/test_data.py -q` and confirm failure because the module is absent.
- [ ] Implement `assert_group_disjoint()` and `PairedSpectraDataset` with Chinese comments.
- [ ] Write a failing test proving that modality standardizers fit only provided training arrays.
- [ ] Implement independent LIBS and Raman mean/standard-deviation statistics.
- [ ] Run the data tests and confirm all pass.

Expected API:

```python
assert_group_disjoint(rows, group_key="prep_batch_id", split_key="split")
dataset = PairedSpectraDataset(libs, raman, labels=labels)
standardizer.fit(train_libs, train_raman)
libs_z, raman_z = standardizer.transform(libs, raman)
```

### Task 2: Spectral encoders and fusion models

**Files:**

- Create: `experiment/tests/test_models.py`
- Create: `experiment/src/multispec/models.py`

- [ ] Write failing tests for classification output `[B,10]` and regression output `[B,2]`.
- [ ] Verify the tests fail because model classes are absent.
- [ ] Implement a same-padding multiscale residual block.
- [ ] Implement independent LIBS and Raman encoders with adaptive pooling to eight bins.
- [ ] Implement `SingleModalNet`, `EarlyFusionNet` and `DualBranchFusionNet`.
- [ ] Verify all model tests pass for LIBS length 2048 and Raman length 271.

Expected API:

```python
model = DualBranchFusionNet(num_outputs=10, task="classification")
logits = model(libs, raman)
assert logits.shape == (batch_size, 10)
```

### Task 3: Training and metrics

**Files:**

- Create: `experiment/tests/test_training.py`
- Create: `experiment/src/multispec/training.py`
- Create: `experiment/src/multispec/metrics.py`

- [ ] Write a failing test that one classification training epoch returns a finite loss.
- [ ] Implement `train_one_epoch()` using cross entropy for classification and Smooth L1 for regression.
- [ ] Write failing tests for macro-F1, RMSE and R2 summaries.
- [ ] Implement classification and regression summaries with explicit input validation.
- [ ] Run all tests and confirm pass.

### Task 4: Synthetic smoke-test workflow

**Files:**

- Create: `experiment/tests/test_synthetic.py`
- Create: `experiment/src/multispec/synthetic.py`
- Create: `experiment/scripts/train_demo.py`

- [ ] Write a failing test for deterministic paired synthetic spectra.
- [ ] Implement class peaks, modality-specific peaks, baseline drift and noise.
- [ ] Implement a demo that trains LIBS-only, Raman-only and fusion models using the same split.
- [ ] Add a regression demo with two continuous targets.
- [ ] Confirm the demo completes on CPU with a small dataset.

### Task 5: Packaging and verification

**Files:**

- Create: `experiment/requirements.txt`
- Create: `experiment/pyproject.toml`
- Create: `experiment/src/multispec/__init__.py`

- [ ] Add package metadata and dependencies.
- [ ] Run `python -m pytest experiment/tests -q`.
- [ ] Run `python -m compileall -q experiment/src experiment/scripts`.
- [ ] Run the synthetic demo in quick mode.
- [ ] Record exact outputs in `experiment/progress.md`.

## Execution note

The repository contains unrelated user changes.

Only files under `experiment/` may be modified for this task.

No Git commit or branch publication is performed unless the user explicitly requests it.

