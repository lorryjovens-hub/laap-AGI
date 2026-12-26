-- V1.4 read-side query indexes
CREATE INDEX IF NOT EXISTS idx_math_graph_edge_source_relation_target
  ON math_graph_edge(source_id, relation, target_id);
CREATE INDEX IF NOT EXISTS idx_math_graph_edge_target_relation_source
  ON math_graph_edge(target_id, relation, source_id);
CREATE INDEX IF NOT EXISTS idx_math_graph_node_type_status
  ON math_graph_node(record_type, status);
