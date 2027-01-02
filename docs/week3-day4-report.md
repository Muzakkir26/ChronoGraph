# Week 3 Day 4 - Neo4j Query Performance and Index Analysis



## Objective



To inspect Neo4j indexes and verify their usage through EXPLAIN and PROFILE queries.



## 1. Index Availability



Verified application indexes using SHOW INDEXES.



The following seven indexes were ONLINE:



- person_id_unique

- technology_id_unique

- decision_id_unique

- message_id_unique

- decision_timestamp_idx

- message_timestamp_idx

- entity_search



## 2. Message Timestamp Index



Executed a PROFILE query filtering messages by timestamp.



Observations:



- Neo4j used NodeIndexSeekByRange.

- The message_timestamp_idx index was used.

- Three matching records were returned.



## 3. Decision Timestamp Index



Inspected the Decision nodes.



Observations:



- Three Decision nodes were present.

- Their timestamp properties were NULL.

- The timestamp range query returned zero records.



The index exists and is ONLINE, but the current Decision data does not provide non-null timestamps for meaningful range-query evaluation.



## 4. Unique ID Lookup



Inspected unique ID lookups for Message and Decision nodes using PROFILE.



The execution plans showed NodeUniqueIndexSeek.



## 5. Full-text Search



Executed a full-text search using the entity_search index with the search term "redis".



Observations:



- Two records were returned.

- Technology node: Redis.

- Decision node: summary mentioning migration of session caching from Memcached to Redis.

- Results were ordered by relevance score.



## 6. Person Query



Executed a Person label query with LIMIT.



Neo4j used NodeByLabelScan because the query did not contain an ID filter.



## 7. Conclusion



Verified the availability of all seven application indexes and inspected their usage through Neo4j execution plans.



The Message timestamp range query and full-text search returned matching records successfully.



All queries used during this inspection were read-only. No graph data was modified.
