CREATE TABLE active (id integer PRIMARY KEY, value integer NOT NULL);
INSERT INTO active SELECT i, i * 7 FROM generate_series(1,100000) i;
CREATE TABLE history (tick integer NOT NULL, value integer NOT NULL);
INSERT INTO history SELECT i, i % 100 FROM generate_series(1,1000000) i;
VACUUM ANALYZE active;
VACUUM ANALYZE history;
SELECT (SELECT value FROM active WHERE id = 42),
       count(*), sum(value) FROM history WHERE tick BETWEEN 1 AND 900000;
