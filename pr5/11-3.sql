DO $$
DECLARE
    Cur_Emp CURSOR (p_n INTEGER, p_m INTEGER) FOR
        SELECT
            e.employee_id,
            e.first_name,
            e.last_name,
            e.job_id,
            e.salary,
            RANK() OVER (ORDER BY e.salary DESC NULLS LAST) AS place
        FROM hr_poc1.employees e
        WHERE e.department_id = p_m
        ORDER BY e.salary DESC NULLS LAST
        LIMIT p_n;

    v_cur_emp RECORD;

BEGIN
    OPEN Cur_Emp(20, 50);

    LOOP
        FETCH Cur_Emp INTO v_cur_emp;
        EXIT WHEN NOT FOUND;

        RAISE NOTICE '% % % % % Место: %',
            v_cur_emp.employee_id,
            v_cur_emp.first_name,
            v_cur_emp.last_name,
            v_cur_emp.job_id,
            v_cur_emp.salary,
            v_cur_emp.place;
    END LOOP;

    CLOSE Cur_Emp;
END $$;