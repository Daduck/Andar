\set id random(1, 100000)
SELECT value FROM active WHERE id = :id;
