CREATE TEMPORARY TABLE totals (
  sku VARCHAR(16) PRIMARY KEY, qty INT NOT NULL
) ENGINE=InnoDB;
INSERT INTO totals VALUES ('A',2);
INSERT INTO totals (sku,qty) VALUES ('A',3) AS incoming
  ON DUPLICATE KEY UPDATE qty=totals.qty+incoming.qty;
SELECT sku,qty FROM totals;
