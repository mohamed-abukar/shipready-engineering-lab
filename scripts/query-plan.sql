\set ON_ERROR_STOP on
BEGIN;
INSERT INTO orders(id,tenant_id,created_by,created_at)
SELECT md5('synthetic-plan-'||n)::uuid,
 CASE WHEN n<=100 THEN '10000000-0000-4000-8000-000000000001' ELSE '10000000-0000-4000-8000-000000000002' END::uuid,
 CASE WHEN n<=100 THEN '20000000-0000-4000-8000-000000000001' ELSE '20000000-0000-4000-8000-000000000003' END::uuid,
 '2026-01-01'::timestamptz+n*interval '1 second' FROM generate_series(1,20000) n;
ANALYZE orders;
\echo Corrected index, synthetic 20000 extra rows, warm local database, single execution:
EXPLAIN (ANALYZE,BUFFERS) SELECT * FROM orders WHERE tenant_id='10000000-0000-4000-8000-000000000001' ORDER BY created_at DESC,id DESC LIMIT 50;
DROP INDEX orders_tenant_created_idx;
\echo Baseline-equivalent missing-index condition, same transaction and data, single execution:
EXPLAIN (ANALYZE,BUFFERS) SELECT * FROM orders WHERE tenant_id='10000000-0000-4000-8000-000000000001' ORDER BY created_at DESC,id DESC LIMIT 50;
ROLLBACK;
