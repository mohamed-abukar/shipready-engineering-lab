-- Fail rather than silently discard invalid historical rows. The educational
-- baseline is reset before applying this migration; real data needs a repair plan.
ALTER TABLE order_items ADD CONSTRAINT positive_quantity CHECK(quantity BETWEEN 1 AND 10000), ADD CONSTRAINT valid_price CHECK(unit_price_cents BETWEEN 0 AND 100000000), ADD CONSTRAINT valid_sku CHECK(length(sku) BETWEEN 1 AND 64);
CREATE INDEX orders_tenant_created_idx ON orders(tenant_id,created_at DESC,id DESC);
CREATE INDEX order_items_order_idx ON order_items(order_id);
CREATE TABLE idempotency_records (
 tenant_id uuid NOT NULL,
 user_id uuid NOT NULL,
 key text NOT NULL CHECK(length(key) BETWEEN 1 AND 100),
 request_hash text NOT NULL,
 order_id uuid NOT NULL REFERENCES orders,
 created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(tenant_id,user_id,key),
 FOREIGN KEY(tenant_id,user_id) REFERENCES users(tenant_id,id)
);
