DO $$
DECLARE
    Cur_Emp CURSOR (
        pjob_id hr_poc1.employees.job_id%TYPE,
        p_salary hr_poc1.employees.salary%TYPE
    ) FOR
        SELECT
            employee_id,
            job_id,
            first_name,
            last_name,
            salary
        FROM hr_poc1.employees
        WHERE job_id = pjob_id
          AND salary > p_salary
        ORDER BY salary DESC;

    v_cur_emp RECORD;

BEGIN
    RAISE NOTICE 'Сотрудники IT_PROG:';

    OPEN Cur_Emp('IT_PROG', 5000);

    LOOP
        FETCH Cur_Emp INTO v_cur_emp;
        EXIT WHEN NOT FOUND;

        RAISE NOTICE '% % % % %',
            v_cur_emp.employee_id,
            v_cur_emp.job_id,
            v_cur_emp.first_name,
            v_cur_emp.last_name,
            v_cur_emp.salary;
    END LOOP;

    CLOSE Cur_Emp;


    RAISE NOTICE 'Сотрудники ST_MAN:';

    OPEN Cur_Emp('ST_MAN', 7000);

    LOOP
        FETCH Cur_Emp INTO v_cur_emp;
        EXIT WHEN NOT FOUND;

        RAISE NOTICE '% % % % %',
            v_cur_emp.employee_id,
            v_cur_emp.job_id,
            v_cur_emp.first_name,
            v_cur_emp.last_name,
            v_cur_emp.salary;
    END LOOP;

    CLOSE Cur_Emp;


    RAISE NOTICE 'Сотрудники SA_REP:';

    OPEN Cur_Emp('SA_REP', 10000);

    LOOP
        FETCH Cur_Emp INTO v_cur_emp;
        EXIT WHEN NOT FOUND;

        RAISE NOTICE '% % % % %',
            v_cur_emp.employee_id,
            v_cur_emp.job_id,
            v_cur_emp.first_name,
            v_cur_emp.last_name,
            v_cur_emp.salary;
    END LOOP;

    CLOSE Cur_Emp;
END $$;