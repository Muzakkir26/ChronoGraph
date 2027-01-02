
// ChronoGraph - Week 2 Day 5
// Member-04: Neo4j Graph Integrity Audits

// AUDIT 1: Find nodes with missing required properties
MATCH (n)
WHERE
    (n:Person AND (n.id IS NULL OR n.name IS NULL))
    OR
    (n:Technology AND (n.id IS NULL OR n.name IS NULL))
    OR
    (n:Decision AND (n.id IS NULL OR n.summary IS NULL))
    OR
    (n:Message AND (
        n.id IS NULL
        OR n.source IS NULL
        OR n.channel_or_repo IS NULL
        OR n.author IS NULL
        OR n.timestamp IS NULL
        OR n.text IS NULL
    ))
RETURN labels(n) AS node_labels, n.id AS node_id;


// AUDIT 2: Find relationships with missing provenance
MATCH ()-[r]->()
WHERE r.source_id IS NULL OR r.timestamp IS NULL
RETURN type(r) AS relationship_type,
       r.source_id AS source_id,
       r.timestamp AS timestamp;


// AUDIT 3: Find relationships referencing missing Message nodes
MATCH ()-[r]->()
WHERE r.source_id IS NOT NULL
  AND NOT EXISTS {
      MATCH (m:Message {id: r.source_id})
  }
RETURN type(r) AS relationship_type,
       r.source_id AS missing_source_id;
// AUDIT 4: Find relationships with invalid endpoint labels
MATCH (s)-[r]->(o)
WHERE
    CASE type(r)
        WHEN "AUTHORED" THEN
            NOT ("Person" IN labels(s))
            OR NOT ("Message" IN labels(o))

        WHEN "MADE" THEN
            NOT ("Person" IN labels(s))
            OR NOT ("Decision" IN labels(o))

        WHEN "AFFECTS" THEN
            NOT ("Decision" IN labels(s))
            OR NOT ("Technology" IN labels(o))

        WHEN "EVIDENCED_BY" THEN
            NOT ("Decision" IN labels(s))
            OR NOT ("Message" IN labels(o))

        WHEN "SUPERSEDES" THEN
            NOT ("Decision" IN labels(s))
            OR NOT ("Decision" IN labels(o))

        WHEN "MENTIONS" THEN
            NOT ("Message" IN labels(s))
            OR NOT (
                "Person" IN labels(o)
                OR "Technology" IN labels(o)
            )

        WHEN "ADVOCATED_FOR" THEN
            NOT ("Person" IN labels(s))
            OR NOT ("Technology" IN labels(o))

        WHEN "ARGUED_AGAINST" THEN
            NOT ("Person" IN labels(s))
            OR NOT ("Technology" IN labels(o))

        ELSE true
    END
RETURN type(r) AS relationship_type,
       labels(s) AS subject_labels,
       s.id AS subject_id,
       labels(o) AS object_labels,
       o.id AS object_id;
// AUDIT 5: Find timestamps that are not stored in UTC

MATCH (m:Message)
WHERE m.timestamp IS NOT NULL
  AND CASE
      WHEN valueType(m.timestamp) <> "ZONED DATETIME NOT NULL"
      THEN true
      ELSE m.timestamp.offsetSeconds <> 0
  END
RETURN
    "Message" AS record_type,
    m.id AS record_id,
    valueType(m.timestamp) AS timestamp_type,
    CASE
        WHEN valueType(m.timestamp) = "ZONED DATETIME NOT NULL"
        THEN m.timestamp.offsetSeconds
        ELSE null
    END AS offset_seconds

UNION ALL

MATCH ()-[r]->()
WHERE r.timestamp IS NOT NULL
  AND CASE
      WHEN valueType(r.timestamp) <> "ZONED DATETIME NOT NULL"
      THEN true
      ELSE r.timestamp.offsetSeconds <> 0
  END
RETURN
    "Relationship" AS record_type,
    r.source_id AS record_id,
    valueType(r.timestamp) AS timestamp_type,
    CASE
        WHEN valueType(r.timestamp) = "ZONED DATETIME NOT NULL"
        THEN r.timestamp.offsetSeconds
        ELSE null
    END AS offset_seconds;
// AUDIT 6: Find relationship and source Message timestamp differences

MATCH ()-[r]->()
MATCH (m:Message {id: r.source_id})
WHERE r.timestamp IS NOT NULL
  AND m.timestamp IS NOT NULL
  AND r.timestamp <> m.timestamp
RETURN
    type(r) AS relationship_type,
    r.source_id AS source_id,
    r.timestamp AS relationship_timestamp,
    m.timestamp AS message_timestamp;
// AUDIT 7: Find duplicate Person and Technology names

MATCH (n:Person)
WHERE n.name IS NOT NULL
WITH "Person" AS entity_type,
     toLower(trim(n.name)) AS normalized_name,
     collect(n.id) AS entity_ids,
     count(n) AS duplicate_count
WHERE duplicate_count > 1
RETURN entity_type,
       normalized_name,
       entity_ids,
       duplicate_count

UNION ALL

MATCH (n:Technology)
WHERE n.name IS NOT NULL
WITH "Technology" AS entity_type,
     toLower(trim(n.name)) AS normalized_name,
     collect(n.id) AS entity_ids,
     count(n) AS duplicate_count
WHERE duplicate_count > 1
RETURN entity_type,
       normalized_name,
       entity_ids,
       duplicate_count;
// AUDIT 8: Find possible duplicate relationships
// Review only: matching relationships may be intentional.

MATCH (s)-[r]->(o)
WITH
    type(r) AS relationship_type,
    labels(s) AS subject_labels,
    s.id AS subject_id,
    labels(o) AS object_labels,
    o.id AS object_id,
    r.source_id AS source_id,
    collect(elementId(r)) AS relationship_ids,
    count(r) AS duplicate_count
WHERE duplicate_count > 1
RETURN
    relationship_type,
    subject_labels,
    subject_id,
    object_labels,
    object_id,
    source_id,
    relationship_ids,
    duplicate_count
ORDER BY duplicate_count DESC;