-- Учебный пример. Для клиента 1 частоты взяты из контрольной таблицы занятия.
-- Идентификаторы заказов и данные второго клиента созданы для локальной проверки.
CREATE TABLE orders (order_id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, eval_set TEXT NOT NULL);
CREATE TABLE products (
    product_id INTEGER PRIMARY KEY, product_name TEXT NOT NULL, aisle TEXT NOT NULL,
    department TEXT NOT NULL, department_rus TEXT NOT NULL
);
CREATE TABLE orders_prior (order_id INTEGER NOT NULL, product_id INTEGER NOT NULL,
    PRIMARY KEY (order_id, product_id));
INSERT INTO products VALUES
    (1, 'Original Beef Jerky', 'popcorn jerky', 'snacks', 'снэки'),
    (2, 'Soda', 'soft drinks', 'beverages', 'напитки, соки'),
    (3, 'Pistachios', 'nuts seeds dried fruit', 'snacks', 'снэки'),
    (4, 'Organic String Cheese', 'packaged cheese', 'dairy eggs', 'молочные продукты, яйца'),
    (5, 'Cinnamon Toast Crunch', 'cereal', 'breakfast', 'сухие завтраки'),
    (6, 'Zero Calorie Cola', 'soft drinks', 'beverages', 'напитки, соки'),
    (7, 'Aged White Cheddar Popcorn', 'popcorn jerky', 'snacks', 'снэки'),
    (8, 'Bag of Organic Bananas', 'fresh fruits', 'produce', 'овощи, фрукты, зелень'),
    (9, 'Organic Half & Half', 'cream', 'dairy eggs', 'молочные продукты, яйца'),
    (10, 'XL Pick-a-Size Paper Towel Rolls', 'paper goods', 'household', 'товары для дома'),
    (11, '0% Greek Strained Yogurt', 'yogurt', 'dairy eggs', 'молочные продукты, яйца'),
    (12, 'Bartlett Pears', 'fresh fruits', 'produce', 'овощи, фрукты, зелень'),
    (13, 'Creamy Almond Butter', 'spreads', 'pantry', 'специи, соусы, пряности'),
    (14, 'Honeycrisp Apples', 'fresh fruits', 'produce', 'овощи, фрукты, зелень'),
    (15, 'Milk Chocolate Almonds', 'candy chocolate', 'snacks', 'снэки'),
    (16, 'Organic Fuji Apples', 'fresh fruits', 'produce', 'овощи, фрукты, зелень'),
    (17, 'Organic Unsweetened Almond Milk', 'soy lactosefree', 'dairy eggs', 'молочные продукты, яйца'),
    (18, 'Organic Unsweetened Vanilla Almond Milk', 'soy lactosefree', 'dairy eggs', 'молочные продукты, яйца');
WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 10)
INSERT INTO orders SELECT i, 1, 'prior' FROM n;
INSERT INTO orders VALUES (11, 2, 'prior'), (12, 2, 'prior'), (13, 3, 'test');
WITH frequencies(product_id, times) AS (VALUES
    (1,10),(2,10),(3,9),(4,8),(5,3),(6,3),(7,2),(8,2),(9,2),(10,2),
    (11,1),(12,1),(13,1),(14,1),(15,1),(16,1),(17,1),(18,1)
)
INSERT INTO orders_prior
SELECT o.order_id, f.product_id FROM orders AS o JOIN frequencies AS f ON o.order_id <= f.times
WHERE o.user_id = 1;
INSERT INTO orders_prior VALUES (11,11), (11,12), (12,11);
