BEGIN;

DROP TABLE IF EXISTS App_User;

CREATE TABLE App_User(
   id SERIAL PRIMARY KEY,
   username TEXT UNIQUE NOT NULL,
   password_hash TEXT NOT NULL,
   role TEXT NOT NULL CHECK (role IN ('admin','viewer'))
);

INSERT INTO App_User (username, password_hash, role)
VALUES
   ('admin1', 'scrypt:32768:8:1$DQk0EDVPbjV8hobr$2ba8d9e219a04cc22779df62991862f79b8e5a59dd740604e9b92ceb521e9faeecdaefe9c50eed1f058c5b4360dd6431c1eb2c5820e850c6084dd9ac072ab093', 'admin'),
   ('admin2', 'scrypt:32768:8:1$HLMZMoLs8bRHvp3I$3dfcc8f8841c3d47772ac81975c84aa84713d7963f1cd2ee7e0f2e1e1cb49735d9754694b335704046e5cdfeb0c6121c9ad12b9ca2d22e5b58c633564229f81c', 'admin');

CREATE INDEX IF NOT EXISTS idx_dependent_essn ON Dependent(Essn);
CREATE INDEX IF NOT EXISTS idx_works_on_essn ON Works_On(Essn);

COMMIT;
