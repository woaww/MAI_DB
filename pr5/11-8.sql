DO $$
DECLARE
    v_order_date DATE := DATE '2018-12-14';

    Cur_Items CURSOR (p_order_date DATE) FOR
        SELECT
            oi.order_id,
            oi.item_id,
            oi.unit_price,
            p.rating_p
        FROM hr_poc1.orders o
        JOIN hr_poc1.order_items oi
            ON o.order_id = oi.order_id
        JOIN hr_poc1.products p
            ON oi.product_id = p.product_id
        WHERE o.order_date = p_order_date
          AND o.status = 'Pending'
        FOR UPDATE OF oi;

    v_item RECORD;

BEGIN
    OPEN Cur_Items(v_order_date);

    LOOP
        FETCH Cur_Items INTO v_item;
        EXIT WHEN NOT FOUND;

        IF v_item.rating_p IN (3, 4) THEN
            UPDATE hr_poc1.order_items
            SET unit_price = unit_price - 50
            WHERE CURRENT OF Cur_Items;

        ELSIF v_item.rating_p = 5 THEN
            UPDATE hr_poc1.order_items
            SET unit_price = unit_price - 100
            WHERE CURRENT OF Cur_Items;
        END IF;

    END LOOP;

    CLOSE Cur_Items;
END $$;