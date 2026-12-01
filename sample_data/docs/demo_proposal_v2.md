# Demo ETL Retry Proposal — version 2
Synthetic proposal for comparison exercises. This document is not an implemented release.

## Proposed retry settings
The proposed max_attempts value is 5, including the initial attempt.
The proposed base_delay_seconds value is 1.0.
These proposed values differ from the version 1 implementation defaults of 3 and 0.5.
Changing the YAML example alone does not alter the runner's Python defaults.

## Deferred durability
Durable checkpointing is a future enhancement. Version 2 is a proposal, not evidence that checkpointing exists.
The current version 1 runner replays the source after a transient failure.

## Approval
Changes to production retry behavior need a separately reviewed change request.
This synthetic proposal does not authorize any production change.
