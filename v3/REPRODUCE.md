# Reproduce V3 and check the receipt

The CPU and GPU protocols use the same 96 synthetic cases, checkpoint, block, positions, donor arms, and decision thresholds. The hardware and random-number implementation differ. [CPU execution lock](CPU_LOCK.md) and [GPU protocol](LOCK.md).

To run the CPU protocol, use Python 3.12, PyTorch 2.10 CPU, Transformers 5.2.0 and PEFT 0.18.1. Download the pinned [Qwen3.5-0.8B snapshot](https://huggingface.co/Qwen/Qwen3.5-0.8B/tree/2fc06364715b967f1860aea9cf38778875588b17). The CPU lock records the weight file's SHA-256. Point `V3_CPU_MODEL` at the snapshot directory and use a new output directory.

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 python3 -m v3.position_cpu \
  results/v2/qualification /tmp/routing-v3-cpu
```

To verify the published CPU receipt using Python 3.10+ and Lean 4.36.0, run from the repository root.

```bash
python3 -m v3.verify --cpu results/v3/position-cpu-receipt.json
python3 -m v3.certify results/v3/position-cpu-receipt.json /tmp/PositionCPU.lean
cmp /tmp/PositionCPU.lean results/v3/PositionCPU.lean
lean /tmp/PositionCPU.lean
```

The generator reconstructs each JSON number's exact binary64 value as an integer over a shared power-of-two scale. Lean's kernel independently evaluates the registered case coverage, controls, flip counts, family and directional sums, gate and crossed-donor verdict. The theorem applies to the observed numbers encoded in the certificate. The raw receipt, independent Python check and empirical execution are separate parts of the evidence.
