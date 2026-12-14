// Week 1 Neo4j Schema: Unique Constraints & Temporal/Full-Text Indexes
// Target Neo4j: 5+

CREATE CONSTRAINT person_id_unique IF NOT EXISTS
FOR (p:Person) REQUIRE p.id IS UNIQUE;

CREATE CONSTRAINT technology_id_unique IF NOT EXISTS
FOR (t:Technology) REQUIRE t.id IS UNIQUE;

CREATE CONSTRAINT decision_id_unique IF NOT EXISTS
FOR (d:Decision) REQUIRE d.id IS UNIQUE;

CREATE CONSTRAINT message_id_unique IF NOT EXISTS
FOR (m:Message) REQUIRE m.id IS UNIQUE;

CREATE INDEX decision_timestamp_idx IF NOT EXISTS
FOR (d:Decision) ON (d.timestamp);

CREATE INDEX message_timestamp_idx IF NOT EXISTS
FOR (m:Message) ON (m.timestamp);

CREATE FULLTEXT INDEX entity_search IF NOT EXISTS
FOR (n:Person|Technology|Decision) ON EACH [n.name, n.summary];
