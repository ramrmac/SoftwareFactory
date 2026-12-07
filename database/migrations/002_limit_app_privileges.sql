REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'sf_app'@'%';
GRANT SELECT, INSERT, UPDATE, DELETE
    ON softwarefactory.* TO 'sf_app'@'%';
