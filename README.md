# xml_parse_windows extension

## Building and signing

* `dt-sdk build .`

## Running

* `dt-sdk run`

## Developing

1. Clone this repository
2. Install dependencies with `pip install .`
3. Increase the version under `extension/extension.yaml` after modifications
4. Run `dt-sdk build`

## Structure

### xml_parse_windows folder

Contains the python code for the extension

### extension folder

Contains the yaml and activation definitions for the framework v2 extension

### setup.py

Contains dependency and other python metadata

### activation.json

Used during simulation only, contains the activation definition for the extension

> **Disclaimer:** This is a personal repository. It is **not an official Dynatrace product or repository** and is **not supported by Dynatrace**. The contents are examples shared for reference, provided as-is with no warranty. Review and test them before using them in your own environment.

## License

Released into the public domain under [The Unlicense](LICENSE). Take it, adapt it, and share it, no attribution needed. See the disclaimer above: this is not an official Dynatrace repository and is not supported by Dynatrace.
