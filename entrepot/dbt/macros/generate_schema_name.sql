-- Utilise le nom de schéma tel quel (marts, snapshots) sans préfixe.
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name or target.schema }}
{%- endmacro %}
