
DO $$
DECLARE
    Cur_Emp CURSOR (p_n INTEGER, p_m INTEGER) FOR
        SELECT
            employee_id,
            first_name,
            last_name,
            job_id,
            salary
        FROM hr_poc1.employees
        WHERE department_id = p_m
        ORDER BY salary DESC NULLS LAST
        LIMIT p_n;

    v_cur_emp RECORD;

BEGIN
    OPEN Cur_Emp(10, 50);

    LOOP
        FETCH Cur_Emp INTO v_cur_emp;
        EXIT WHEN NOT FOUND;

        RAISE NOTICE '% % % % %',
            v_cur_emp.employee_id,
            v_cur_emp.first_name,
            v_cur_emp.last_name,
            v_cur_emp.job_id,
            v_cur_emp.salary;
    END LOOP;

    CLOSE Cur_Emp;
END $$;
