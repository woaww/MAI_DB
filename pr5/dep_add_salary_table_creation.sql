CREATE TABLE hr_poc1.dep_add_salary (
    department_id INTEGER PRIMARY KEY
        REFERENCES hr_poc1.departments(department_id),
    add_salary NUMERIC(10,2) NOT NULL
        CHECK (add_salary >= 0)
);

INSERT INTO hr_poc1.dep_add_salary (department_id, add_salary)
VALUES
    (50, 10000),
    (60, 5000),
    (80, 15000);