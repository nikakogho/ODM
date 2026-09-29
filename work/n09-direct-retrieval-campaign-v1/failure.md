# Retained campaign reporting failure

Source-frozen baseline dynamics reached the reporting step after the complete
6.2 s request. The outer campaign failed BEFORE serializing the trajectory:

```
work/n09_direct_retrieval_campaign.py:39 -> clearance.inspect(...)
work/n09_direct_clearance.py:12 -> ValueError('Receipt/model mismatch')
```

The screen normalized the reconstructed dataclass but compared it against the
native `asdict` result (tuples), rather than its JSON-normalized representation
(lists). The earlier file-based screen used JSON on both sides and passed.

Last delivered progress was 6.02 s, 840.375 s wall time, 49.6081 mm rise and
2.3283e-9 J reported energy discrepancy. The complete trajectory is NOT saved
and earns no completion, clearance or refinement credit. The protocol retains
the exact code hashes. This is a pipeline failure, not evidence of physical
instability. V2 normalizes both model representations and persists raw physical
output before geometric postprocessing; two regression tests cover the defect
and an injected downstream failure. The full case must be rerun.
