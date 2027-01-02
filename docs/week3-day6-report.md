\# Week 3 Day 6 – Duplicate Relationship Audit



\## Objective

Implement Audit 8 to identify possible duplicate relationships in the Neo4j graph.



\## Implementation

Updated `graph/audits.cypher` with Audit 8.



The audit checks:

\- Relationship type

\- Subject node label and ID

\- Object node label and ID

\- Source message ID

\- Duplicate relationship count

\- Relationship element IDs



\## Audit Design

The audit groups relationships using their type, endpoints, and source ID. It reports groups containing more than one relationship.



This is a read-only audit. It does not delete or modify graph data. Any reported matches require manual review because some repeated relationships may be intentional.



\## Testing



\### Unit tests

`python -m pytest tests\\test\_graph\_audits.py -v`



Result: 11 passed.



\### Full test suite

`python -m pytest -v`



Result: 43 passed, 7 skipped, 0 failed.



\### Live Neo4j audit tests

`set RUN\_NEO4J\_TESTS=1`



`python -m pytest tests\\test\_graph\_audits\_live.py -v`



Result: 7 passed in 4.59 seconds.



Audit 8 completed successfully against the running Neo4j database.



\### Python compilation

`python -m py\_compile tests\\test\_graph\_audits.py tests\\test\_graph\_audits\_live.py`



Result: Successful.



\### Git whitespace validation

`git diff --check`



Result: No whitespace errors reported.



\## Conclusion

Implemented and tested Audit 8 for detecting possible duplicate relationships. All seven live Neo4j audit tests passed. The audit is read-only and supports manual investigation without changing graph data.

