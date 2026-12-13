SELECT p.sku, COUNT(*), SUM(s.qty), SUM(s.qty * p.price)
FROM product AS p
LEFT JOIN sale AS s ON s.sku = p.sku
WHERE s.channel = :channel
GROUP BY p.sku
ORDER BY p.sku;
