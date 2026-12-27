# TOML Config Audit

A read-only syntax checker for TOML files built on Python 3.11+'s standard-library `tomllib`. It reports stable error codes and line/column when the parser provides a source location. Raw parser messages and configuration values are never printed.

## Usage

```powershell
python toml_config_audit.py .\pyproject.toml
python -m unittest discover -s tests -v
```

UTF-8 and UTF-8 BOM inputs are supported. Syntax failures and duplicate declarations return exit code `1`; valid TOML returns `0`; read failures return `2`. `tomllib` does not provide a source position for every error (including some duplicate declarations), so position fields can be null.

Inputs deeper than the standard-library parser can process return a sanitized `parser_limit` issue and exit code `1`, without printing a traceback or configuration values.

## License

MIT. See [LICENSE](LICENSE).
