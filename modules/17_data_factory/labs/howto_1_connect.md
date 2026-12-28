# How to · Connect to sources safely

## Choose the authentication, in this order
1. **Managed identity** of the factory: no secret exists. Azure SQL, storage, Key Vault, Databricks.
2. **Service principal**: when the target is in another tenant or does not accept managed identity.
3. **Secret in Key Vault**, referenced by the linked service: passwords and API keys.
4. A secret typed into the linked service: not in anything you keep.

## Azure SQL Database with managed identity
1. The server has a Microsoft Entra administrator.
2. As that administrator, in the database:
   ```sql
   CREATE USER [<factory name>] FROM EXTERNAL PROVIDER;
   ALTER ROLE db_datareader ADD MEMBER [<factory name>];
   ALTER ROLE db_datawriter ADD MEMBER [<factory name>];   -- only if the pipeline writes
   ```
3. Linked service: *Azure SQL Database*, authentication **System-assigned managed identity**.
4. Firewall: allow Azure services, or use a managed virtual network with a private endpoint.

## Data Lake Storage
Grant the factory **Storage Blob Data Contributor** (or *Reader*) on the storage account or
container. `Contributor` on the resource is not enough: that role manages the account, it does not
read data.

## A password that must exist
Store it in Key Vault, give the factory **Key Vault Secrets User**, create a Key Vault linked
service, and in the other linked service choose *Azure Key Vault* for the password.

## One dataset for many tables
Give the dataset parameters (`schema`, `table`, `folder`, `file`) and fill them from the activity.
A factory with one dataset per table does not scale.

## A source on a private network
Install a **self-hosted integration runtime** on a Windows machine that can reach it. It connects
outbound only. Register two nodes for high availability. In Fabric the equivalent is the
**on-premises data gateway**.

## When the connection test fails
| Message mentions | Look at |
|---|---|
| login failed for token-identified principal | the database user for the factory is missing |
| client with IP address is not allowed | server firewall |
| authorization permission mismatch (storage) | the data role, and wait a few minutes after granting it |
| cannot resolve or connect to host | name, port, integration runtime, private endpoint |
