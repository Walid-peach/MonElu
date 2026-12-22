{% macro bindable_acte_pattern() -%}
'^(AN[A-Z0-9]*-DEBATS-(SEANCE|DEC)|CMP-DEBATS-AN-(SEANCE|DEC)|AN21-MOTION(-VOTE)?)$'
{%- endmacro %}
