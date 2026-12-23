CREATE TABLE IF NOT EXISTS svar (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tid TEXT NOT NULL,
  oppskrift TEXT NOT NULL,
  versjon TEXT NOT NULL,
  svar TEXT NOT NULL,        -- JSON: {"Salt": "Passe", ...}
  kommentar TEXT,
  navn TEXT,
  avsender TEXT              -- hashed IP, only for rate limiting
);
CREATE INDEX IF NOT EXISTS svar_oppskrift ON svar (oppskrift, versjon);
CREATE INDEX IF NOT EXISTS svar_avsender ON svar (avsender, tid);
