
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
