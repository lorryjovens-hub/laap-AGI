CREATE TABLE IF NOT EXISTS math_lean_declaration (
 declaration_id TEXT PRIMARY KEY, artifact_id TEXT NOT NULL, kind TEXT NOT NULL, name TEXT NOT NULL,
 source_revision TEXT, line_no INTEGER NOT NULL, declaration_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS math_lean_import (
 artifact_id TEXT NOT NULL, import_name TEXT NOT NULL, PRIMARY KEY(artifact_id,import_name)
);
CREATE TABLE IF NOT EXISTS math_lean_dependency (
 source_declaration TEXT NOT NULL, target_declaration TEXT NOT NULL, relation TEXT NOT NULL DEFAULT 'depends_on',
 PRIMARY KEY(source_declaration,target_declaration,relation)
);
CREATE INDEX IF NOT EXISTS idx_math_lean_decl_artifact ON math_lean_declaration(artifact_id);
CREATE INDEX IF NOT EXISTS idx_math_lean_dep_target ON math_lean_dependency(target_declaration);
