-- RAG clásico, paso 1: buscar.
-- Distancia coseno con pgvector: 0 = misma dirección, 2 = dirección opuesta.

-- La pregunta, ya convertida en un vector de 1024 números.
SELECT question, embedding FROM demo.question;

-- Los 5 fragmentos del blog más cercanos a la pregunta.
SELECT
    c.title,
    c.section,
    round((c.embedding <=> q.embedding)::numeric, 3)     AS distancia,
    round((1 - (c.embedding <=> q.embedding))::numeric, 3) AS similitud,
    c.content
FROM chunks AS c
CROSS JOIN demo.question AS q
WHERE 1 - (c.embedding <=> q.embedding) >= 0.4   -- Por debajo: "no está en el blog".
ORDER BY c.embedding <=> q.embedding
LIMIT 5;
