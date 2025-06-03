1. Based on env/config_template.yaml prepare file env/config.yaml filling your username and password
2. Check /tests/data folder , it should contain all required input files: csv (to send to SFTP server), xlsx (to use in API request)
3. Make sure you have established connection via Enru VPN
4. To run tests:pytest -s tests/