# Week 3 Day 5 – Duplicate Entity Name Audit



## Objective

Add a read-only Neo4j audit to identify duplicate Person and Technology names.



## Implementation

Added Audit 7 to `graph/audits.cypher`.



The audit:

- Checks Person and Technology nodes.

- Ignores differences in capitalization.

- Trims surrounding whitespace.

- Groups matching normalized names.

- Returns entity type, normalized name, entity IDs, and duplicate count.

- Does not modify graph data.



## Automated Testing

Updated `tests/test_graph_audits.py`.



Added checks for:

- All seven audit sections.

- Seven executable Cypher queries.

- Person and Technology duplicate-name checks.

- Name normalization and duplicate count conditions.



Targeted test result:

- 10 passed.



Full test suite result:

- 42 passed.

- 7 skipped.

- 0 failed.



## Manual Neo4j Verification

Executed Audit 7 in Neo4j Browser.



Result:

- No records returned.

- No duplicate Person or Technology names were detected by this audit in the current database.



## Conclusion

Week 3 Day 5 duplicate entity name auditing was implemented and verified through automated tests and manual Neo4j execution.
