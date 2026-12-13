SELECT p.sku,
       COUNT(s.id) AS orders,
       COALESCE(SUM(s.qty), 0) AS units,
       COALESCE(SUM(s.qty * s.paid), 0) AS revenue
FROM product AS p
LEFT JOIN sale AS s
       ON s.sku = p.sku AND s.channel = :channel
GROUP BY p.sku
ORDER BY p.sku;
