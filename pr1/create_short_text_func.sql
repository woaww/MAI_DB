CREATE OR REPLACE FUNCTION short_text(txt text)
RETURNS text AS $$
BEGIN
    IF length(txt) <= 45 THEN
        RETURN txt;
    END IF;

    RETURN left(txt, 42) || '...';
END;
$$ LANGUAGE plpgsql;



SELECT short_text('Короткое название');

SELECT short_text(repeat('А', 45));

SELECT short_text(repeat('А', 46));

SELECT short_text(
    'Путешествия в некоторые удалённые страны мира в четырёх частях'
);