-- Permanent free study-resource registrations (Semitic Jew Institute).
-- One row per email per resource; repeats are ignored and never re-counted.
CREATE TABLE IF NOT EXISTS registrations (
 email TEXT NOT NULL,
 resource TEXT NOT NULL,
 email_updates INTEGER NOT NULL CHECK(email_updates IN (0,1)),
 registration_id TEXT NOT NULL UNIQUE,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 consent_version TEXT NOT NULL DEFAULT 'study-resource-v1',
 PRIMARY KEY(email, resource)
);
