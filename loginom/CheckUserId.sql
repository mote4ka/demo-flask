SELECT candidate.user_id AS user_id,
       EXISTS (
           SELECT 1 FROM orders AS o
           WHERE o.user_id = candidate.user_id
       ) AS user_exists
FROM (SELECT CAST(:user_id AS INTEGER) AS user_id) AS candidate;
