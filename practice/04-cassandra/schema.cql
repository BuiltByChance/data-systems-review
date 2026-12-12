CREATE KEYSPACE IF NOT EXISTS shop12
WITH replication = {'class':'SimpleStrategy','replication_factor':1};

CREATE TABLE IF NOT EXISTS shop12.orders_by_buyer_day (
  buyer text,
  day date,
  placed timestamp,
  id text,
  cents int,
  PRIMARY KEY ((buyer,day),placed,id)
) WITH CLUSTERING ORDER BY (placed DESC, id ASC);

INSERT INTO shop12.orders_by_buyer_day (buyer,day,placed,id,cents)
  VALUES ('u7','2025-01-10','2025-01-10T08:00:00Z','o1',2200);
INSERT INTO shop12.orders_by_buyer_day (buyer,day,placed,id,cents)
  VALUES ('u7','2025-01-10','2025-01-10T15:00:00Z','o2',1200);
INSERT INTO shop12.orders_by_buyer_day (buyer,day,placed,id,cents)
  VALUES ('u8','2025-01-10','2025-01-10T10:00:00Z','o3',800);

SELECT id,cents FROM shop12.orders_by_buyer_day
WHERE buyer='u7' AND day='2025-01-10' LIMIT 2;

SELECT id,cents FROM shop12.orders_by_buyer_day
WHERE buyer='u7' AND day='2025-01-10'
AND placed >= '2025-01-10T12:00:00Z';
