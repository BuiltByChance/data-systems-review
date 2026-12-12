CREATE TEMPORARY TABLE shelf (
  sku VARCHAR(16) PRIMARY KEY,
  stock INT NOT NULL,
  CHECK (stock >= 0)
) ENGINE=InnoDB;
INSERT INTO shelf VALUES ('A',5),('B',0);
START TRANSACTION;
SELECT stock FROM shelf WHERE sku='A' FOR UPDATE;
UPDATE shelf SET stock=stock-2 WHERE sku='A' AND stock>=2;
SELECT ROW_COUNT() AS changed;
SAVEPOINT first_change;
UPDATE shelf SET stock=stock-1 WHERE sku='A' AND stock>=1;
ROLLBACK TO SAVEPOINT first_change;
SELECT stock FROM shelf WHERE sku='A';
COMMIT;

START TRANSACTION;
UPDATE shelf SET stock=stock-4 WHERE sku='A' AND stock>=4;
SELECT ROW_COUNT() AS refused;
ROLLBACK;
SELECT sku,stock FROM shelf ORDER BY sku;
