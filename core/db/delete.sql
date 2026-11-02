-- Run explicitly from a maintenance database with -v database_name=chosen_name.
\set ON_ERROR_STOP on
-- Native errors preserve an existing database when application sessions remain.
DROP DATABASE :"database_name";
