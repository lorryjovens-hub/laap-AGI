CREATE TABLE IF NOT EXISTS mathlib_declaration (
  declaration_id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL,
  source_revision TEXT NOT NULL, source_path TEXT NOT NULL, line INTEGER NOT NULL,
  statement TEXT NOT NULL, dependencies JSONB NOT NULL DEFAULT '[]',
  tags JSONB NOT NULL DEFAULT '[]', metadata JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_mathlib_decl_name ON mathlib_declaration(name);
CREATE INDEX IF NOT EXISTS idx_mathlib_decl_revision ON mathlib_declaration(source_revision);

CREATE TABLE IF NOT EXISTS mathlib_declaration_edge (
  source_id TEXT NOT NULL REFERENCES mathlib_declaration(declaration_id),
  target_id TEXT NOT NULL REFERENCES mathlib_declaration(declaration_id),
  relation TEXT NOT NULL,
  PRIMARY KEY(source_id,target_id,relation)
);

CREATE TABLE IF NOT EXISTS math_proof_transfer_candidate (
  candidate_id TEXT PRIMARY KEY, source_declaration_id TEXT NOT NULL,
  target_declaration_id TEXT NOT NULL, strategies JSONB NOT NULL,
  techniques JSONB NOT NULL, structural_score DOUBLE PRECISION NOT NULL,
  domain_score DOUBLE PRECISION NOT NULL, transfer_score DOUBLE PRECISION NOT NULL,
  rationale JSONB NOT NULL DEFAULT '[]', metadata JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_transfer_target ON math_proof_transfer_candidate(target_declaration_id);
CREATE INDEX IF NOT EXISTS idx_transfer_score ON math_proof_transfer_candidate(transfer_score DESC);
