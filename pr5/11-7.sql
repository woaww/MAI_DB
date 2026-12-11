DO $$
DECLARE
    Cur_Dep CURSOR FOR
        SELECT department_id, add_salary
        FROM hr_poc1.dep_add_salary
        ORDER BY department_id;

    Cur_Emp CURSOR (p_department_id INTEGER) FOR
        SELECT employee_id, salary
        FROM hr_poc1.employees
        WHERE department_id = p_department_id
          AND salary IS NOT NULL
        FOR UPDATE;

    v_dep RECORD;
    v_emp RECORD;

    v_sum_before NUMERIC(12,2);
    v_sum_after NUMERIC(12,2);
    v_new_salary NUMERIC(12,2);

    v_total_planned NUMERIC(12,2) := 0;
    v_total_actual NUMERIC(12,2) := 0;

BEGIN
    FOR v_dep IN Cur_Dep LOOP

        SELECT COALESCE(SUM(salary), 0)
        INTO v_sum_before
        FROM hr_poc1.employees
        WHERE department_id = v_dep.department_id;

        IF v_sum_before > 0 THEN

            OPEN Cur_Emp(v_dep.department_id);

            LOOP
                FETCH Cur_Emp INTO v_emp;
                EXIT WHEN NOT FOUND;

                v_new_salary := ROUND(
                    (
                        v_emp.salary
                        + v_emp.salary / v_sum_before * v_dep.add_salary
                    ) / 100
                ) * 100;

                UPDATE hr_poc1.employees
                SET salary = v_new_salary
                WHERE CURRENT OF Cur_Emp;

            END LOOP;

            CLOSE Cur_Emp;
        END IF;

        SELECT COALESCE(SUM(salary), 0)
        INTO v_sum_after
        FROM hr_poc1.employees
        WHERE department_id = v_dep.department_id;

        RAISE NOTICE 'Отдел: %', v_dep.department_id;
        RAISE NOTICE 'Зарплата до повышения: %', v_sum_before;
        RAISE NOTICE 'Зарплата после повышения: %', v_sum_after;

        v_total_planned := v_total_planned + v_dep.add_salary;
        v_total_actual := v_total_actual
            + v_sum_after - v_sum_before;

    END LOOP;

    RAISE NOTICE 'Общая сумма заданных повышений: %',
        v_total_planned;

    RAISE NOTICE 'Фактическое увеличение зарплат с учетом округления: %',
        v_total_actual;
END $$;