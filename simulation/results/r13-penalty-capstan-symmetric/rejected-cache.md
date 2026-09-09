Rejected and stopped: the top-level compiled `advance` reused a disk cache
containing the old imported `step` implementation, despite its source change.
The bitwise identical first result exposed this transitive dependency issue.
Source hashes alone did not certify which compiled implementation ran.
All disk caching in this experimental kernel/runner is disabled for the next
run. These outputs must not be cited as a symmetric-ordering result.
