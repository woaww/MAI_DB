DO $$
DECLARE
    Cur_Emp CURSOR (p_department_id INTEGER) FOR
        SELECT employee_id, salary
        FROM hr_poc1.employees
        WHERE department_id = p_department_id
        FOR UPDATE;

    v_cur_emp RECORD;
    v_department_id INTEGER := 50;
    v_sum_before NUMERIC(12,2);
    v_sum_after NUMERIC(12,2);

BEGIN
    SELECT COALESCE(SUM(salary), 0)
    INTO v_sum_before
    FROM hr_poc1.employees
    WHERE department_id = v_department_id;

    OPEN Cur_Emp(v_department_id);

    LOOP
        FETCH Cur_Emp INTO v_cur_emp;
        EXIT WHEN NOT FOUND;

        IF v_cur_emp.salary < 3000 THEN
            UPDATE hr_poc1.employees
            SET salary = salary + 1000
            WHERE CURRENT OF Cur_Emp;

        ELSIF v_cur_emp.salary > 3500
          AND v_cur_emp.salary < 4000 THEN
            UPDATE hr_poc1.employees
            SET salary = salary + 500
            WHERE CURRENT OF Cur_Emp;

        ELSIF v_cur_emp.salary > 4200
          AND v_cur_emp.salary < 4700 THEN
            UPDATE hr_poc1.employees
            SET salary = salary - 500
            WHERE CURRENT OF Cur_Emp;
        END IF;
    END LOOP;

    CLOSE Cur_Emp;

    SELECT COALESCE(SUM(salary), 0)
    INTO v_sum_after
    FROM hr_poc1.employees
    WHERE department_id = v_department_id;

    RAISE NOTICE 'Зарплата отдела % до изменения: %',
        v_department_id, v_sum_before;

    RAISE NOTICE 'Зарплата отдела % после изменения: %',
        v_department_id, v_sum_after;
END $$;