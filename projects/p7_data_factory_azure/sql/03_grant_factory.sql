-- Run as the Entra admin, after replacing <factory-name> with the factoryName output of the deployment.
CREATE USER [<factory-name>] FROM EXTERNAL PROVIDER;
ALTER ROLE db_datareader ADD MEMBER [<factory-name>];
ALTER ROLE db_datawriter ADD MEMBER [<factory-name>];
GRANT EXECUTE TO [<factory-name>];
