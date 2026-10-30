CREATE OR REPLACE FUNCTION short_text(txt text)
RETURNS text AS $$
DECLARE
    result text;
    pos int;
BEGIN
    IF length(txt) <= 45 THEN
        RETURN txt;
    END IF;

    result := left(txt, 42);

    pos := length(result) -
           strpos(reverse(result), ' ') + 1;

    IF strpos(result, ' ') > 0 THEN
        result := left(result, pos - 1);
    END IF;

    RETURN rtrim(result) || '...';
END;
$$ LANGUAGE plpgsql;



SELECT short_text('Короткое название');

SELECT short_text(repeat('А', 45));

SELECT short_text(repeat('А', 46));

SELECT short_text(
    'Путешествия в некоторые удалённые страны мира в четырёх частях'
);

SELECT short_text(repeat('А', 60));