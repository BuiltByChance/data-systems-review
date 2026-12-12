CREATE TEMP TABLE product(
  sku text PRIMARY KEY,
  unit_cents integer NOT NULL CHECK(unit_cents>=0),
  stock integer NOT NULL CHECK(stock>=0)
);
CREATE TEMP TABLE sale(
  id integer PRIMARY KEY,
  sku text NOT NULL REFERENCES product(sku),
  qty integer NOT NULL CHECK(qty>0),
  unit_cents integer NOT NULL CHECK(unit_cents>=0),
  meta jsonb NOT NULL DEFAULT '{}'::jsonb
);
INSERT INTO product VALUES ('A',1200,5),('B',800,4),('C',300,2);
INSERT INTO sale VALUES
  (101,'A',2,1100,'{"channel":"web"}'),
  (102,'A',1,1200,'{"channel":"store"}'),
  (103,'B',1,800,'{"channel":"web"}');

SELECT p.sku,count(s.id) AS orders,
       coalesce(sum(s.qty),0) AS units,
       coalesce(sum(s.qty::bigint*s.unit_cents),0) AS revenue_cents
FROM product p LEFT JOIN sale s ON p.sku=s.sku
GROUP BY p.sku ORDER BY p.sku;

SELECT p.sku,count(s.id) AS web_orders
FROM product p LEFT JOIN sale s
 ON p.sku=s.sku AND s.meta->>'channel'='web'
GROUP BY p.sku ORDER BY p.sku;

BEGIN;
UPDATE product SET stock=stock-2 WHERE sku='A' AND stock>=2 RETURNING stock;
INSERT INTO sale VALUES (104,'A',2,1200,'{"channel":"web"}');
SELECT stock FROM product WHERE sku='A';
ROLLBACK;
SELECT stock FROM product WHERE sku='A';

BEGIN;
WITH changed AS (
  UPDATE product SET stock=stock-2
  WHERE sku='A' AND stock>=2
  RETURNING sku,unit_cents
)
INSERT INTO sale(id,sku,qty,unit_cents)
 SELECT 104,sku,2,unit_cents FROM changed
RETURNING id,sku,qty;
COMMIT;

CREATE INDEX sale_sku_idx ON sale(sku);
ANALYZE sale;
EXPLAIN (ANALYZE, BUFFERS) SELECT id FROM sale WHERE sku='A';
SELECT stock,(SELECT count(*) FROM sale WHERE sku='A') AS total
FROM product WHERE sku='A';
